"""Web scraper for extracting content from URLs."""

import hashlib
import json
import logging
import re
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Set
from urllib.parse import urlparse, urljoin

import requests
from bs4 import BeautifulSoup, NavigableString, Tag
from langchain_core.documents import Document

logger = logging.getLogger(__name__)


class URLCache:
    """
    Cache system to track scraped URLs and prevent re-scraping.
    """
    
    def __init__(self, cache_file: str = "data/scraped_urls_cache.json"):
        """
        Initialize URL cache.
        
        Args:
            cache_file: Path to JSON file storing scraped URLs
        """
        self.cache_file = Path(cache_file)
        self.cache_file.parent.mkdir(parents=True, exist_ok=True)
        self.cache: Dict[str, Dict] = self._load_cache()
    
    def _load_cache(self) -> Dict[str, Dict]:
        """Load cache from disk."""
        if self.cache_file.exists():
            try:
                with open(self.cache_file, 'r') as f:
                    return json.load(f)
            except Exception as e:
                logger.warning(f"Failed to load URL cache: {e}")
                return {}
        return {}
    
    def _save_cache(self):
        """Save cache to disk."""
        try:
            with open(self.cache_file, 'w') as f:
                json.dump(self.cache, f, indent=2)
        except Exception as e:
            logger.error(f"Failed to save URL cache: {e}")
    
    def is_cached(self, url: str) -> bool:
        """Check if URL has been scraped."""
        return url in self.cache
    
    def add(self, url: str, metadata: Optional[Dict] = None):
        """
        Add URL to cache.
        
        Args:
            url: URL that was scraped
            metadata: Optional metadata about the scrape
        """
        self.cache[url] = {
            'scraped_at': datetime.now().isoformat(),
            'metadata': metadata or {}
        }
        self._save_cache()
        logger.debug(f"Added to cache: {url}")
    
    def remove(self, url: str):
        """Remove URL from cache (force re-scrape)."""
        if url in self.cache:
            del self.cache[url]
            self._save_cache()
            logger.debug(f"Removed from cache: {url}")
    
    def clear(self):
        """Clear entire cache."""
        self.cache = {}
        self._save_cache()
        logger.info("Cache cleared")
    
    def get_cached_urls(self) -> Set[str]:
        """Get set of all cached URLs."""
        return set(self.cache.keys())


class WebScraper:
    """
    Web scraper for extracting clean content from URLs.
    
    Supports multiple extraction methods:
    - BeautifulSoup (default, fast)
    - Jina AI Reader (for clean article extraction)
    """

    def __init__(
        self, 
        method: str = "beautifulsoup",
        jina_api_key: Optional[str] = None,
        rate_limit_delay: float = 0.5,
        timeout: int = 30,
        extract_links: bool = True,
        use_cache: bool = True,
        cache_file: Optional[str] = None
    ):
        """
        Initialize web scraper.
        
        Args:
            method: Scraping method ('beautifulsoup' or 'jina')
            jina_api_key: API key for Jina AI Reader (optional)
            rate_limit_delay: Delay between requests in seconds
            timeout: Request timeout in seconds
            extract_links: Whether to extract and include hyperlinks
            use_cache: Whether to use URL caching to prevent re-scraping
            cache_file: Custom cache file path (optional)
        """
        self.method = method
        self.jina_api_key = jina_api_key
        self.rate_limit_delay = rate_limit_delay
        self.timeout = timeout
        self.extract_links = extract_links
        self.use_cache = use_cache
        
        # Initialize cache
        if use_cache:
            self.cache = URLCache(cache_file) if cache_file else URLCache()
        else:
            self.cache = None
        
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        
        # Track scraping issues
        self.issue_stats = {
            '404': 0,
            '403_blocked': 0,
            '401_auth': 0,
            'timeout': 0,
            'connection_error': 0,
            'paywall': 0,
            'short_content': 0,
            'other_error': 0
        }
    
    @staticmethod
    def _sanitize_url_for_dirname(url: str) -> str:
        """
        Create a safe directory name from a URL.
        
        Args:
            url: URL to sanitize
            
        Returns:
            Safe directory name
        """
        # Parse URL
        parsed = urlparse(url)
        
        # Create a readable but safe name
        domain = parsed.netloc.replace('www.', '')
        path = parsed.path.strip('/').replace('/', '_')
        
        # Limit length and remove special chars
        if path:
            name = f"{domain}_{path}"
        else:
            name = domain
        
        # Keep it readable but safe
        name = re.sub(r'[^\w\-_.]', '_', name)
        name = re.sub(r'_+', '_', name)  # Collapse multiple underscores
        
        # Limit length (add hash if too long)
        if len(name) > 100:
            url_hash = hashlib.md5(url.encode()).hexdigest()[:8]
            name = name[:90] + '_' + url_hash
        
        return name
    
    def _extract_table_cell_text(self, cell, base_url: str) -> str:
        """Extract text from a table cell, preserving links."""
        parts = []
        for child in cell.children:
            if isinstance(child, NavigableString):
                parts.append(str(child).strip())
            elif child.name == 'a' and child.get('href'):
                href = child['href']
                if href.startswith('/'):
                    href = base_url + href
                elif not href.startswith(('http://', 'https://', 'mailto:', '#')):
                    href = urljoin(base_url, href)
                
                if not href.startswith(('#', 'javascript:', 'mailto:')):
                    text = child.get_text(strip=True)
                    if text and href:
                        parts.append(f"[{text}]({href})")
                    else:
                        parts.append(text)
                else:
                    parts.append(child.get_text(strip=True))
            else:
                # Recursively process other elements
                parts.append(self._extract_table_cell_text(child, base_url))
        return ' '.join(parts).strip()
    
    def _convert_table_to_markdown(self, table, base_url: str) -> str:
        """Convert HTML table to markdown table format."""
        rows = []
        
        # Find all rows
        for tr in table.find_all('tr'):
            cells = []
            # Check for header cells
            headers = tr.find_all('th')
            if headers:
                for th in headers:
                    cell_text = self._extract_table_cell_text(th, base_url)
                    cells.append(cell_text)
                rows.append(cells)
                # Add separator row after headers
                rows.append(['---'] * len(cells))
            else:
                # Regular data cells
                data_cells = tr.find_all('td')
                for td in data_cells:
                    cell_text = self._extract_table_cell_text(td, base_url)
                    cells.append(cell_text)
                if cells:
                    rows.append(cells)
        
        if not rows:
            return ""
        
        # Build markdown table
        markdown_lines = []
        for row in rows:
            # Escape pipe characters in cells
            escaped_cells = [cell.replace('|', '\\|') for cell in row]
            markdown_lines.append('| ' + ' | '.join(escaped_cells) + ' |')
        
        return '\n' + '\n'.join(markdown_lines) + '\n\n'
    
    def _html_to_markdown(self, element, base_url: str = "") -> str:
        """
        Convert HTML element to markdown format with inline links.
        
        Args:
            element: BeautifulSoup element to convert
            base_url: Base URL for converting relative links
            
        Returns:
            Markdown formatted text
        """
        if isinstance(element, NavigableString):
            return str(element)
        
        if not isinstance(element, Tag):
            return ""
        
        # Handle different HTML tags
        tag_name = element.name
        
        # Skip these tags entirely
        if tag_name in ['script', 'style', 'nav', 'footer', 'header', 'iframe']:
            return ""
        
        # Handle tables specially
        if tag_name == 'table':
            return self._convert_table_to_markdown(element, base_url)
        
        # Skip table-related tags if we encounter them outside table context
        if tag_name in ['thead', 'tbody', 'tfoot', 'tr', 'th', 'td']:
            return ""
        
        # Process children first
        children_text = []
        for child in element.children:
            child_text = self._html_to_markdown(child, base_url)
            if child_text:
                children_text.append(child_text)
        
        content = ''.join(children_text)
        
        # Handle specific tags
        if tag_name == 'a' and element.get('href'):
            href = element['href']
            # Convert relative URLs to absolute
            if href.startswith('/'):
                href = base_url + href
            elif not href.startswith(('http://', 'https://', 'mailto:', '#')):
                href = urljoin(base_url, href)
            
            # Skip anchor and mailto links
            if href.startswith(('#', 'javascript:')):
                return content
            
            # Return markdown link format
            text = content.strip()
            if text and href:
                return f"[{text}]({href})"
            return content
        
        elif tag_name in ['h1', 'h2', 'h3', 'h4', 'h5', 'h6']:
            level = int(tag_name[1])
            return f"\n\n{'#' * level} {content.strip()}\n\n"
        
        elif tag_name == 'p':
            return f"\n\n{content.strip()}\n\n"
        
        elif tag_name == 'br':
            return "\n"
        
        elif tag_name in ['ul', 'ol']:
            return f"\n{content}\n"
        
        elif tag_name == 'li':
            return f"\n- {content.strip()}"
        
        elif tag_name in ['strong', 'b']:
            return f"**{content}**"
        
        elif tag_name in ['em', 'i']:
            return f"*{content}*"
        
        elif tag_name == 'code':
            return f"`{content}`"
        
        elif tag_name == 'pre':
            return f"\n```\n{content}\n```\n"
        
        elif tag_name in ['div', 'span', 'article', 'section', 'main']:
            return content
        
        else:
            return content

    def scrape_url(self, url: str, force: bool = False) -> Optional[Dict[str, str]]:
        """
        Scrape content from a single URL.
        
        Args:
            url: URL to scrape
            force: Force scraping even if URL is cached
            
        Returns:
            Dictionary with 'title', 'content', 'url' or None if failed
        """
        try:
            # Check cache first
            if self.use_cache and self.cache and not force:
                if self.cache.is_cached(url):
                    logger.info(f"URL already scraped (cached), skipping: {url}")
                    return None
            
            logger.info(f"Scraping URL: {url}")
            
            # Rate limiting
            time.sleep(self.rate_limit_delay)
            
            if self.method == "jina":
                result = self._scrape_with_jina(url)
            else:
                result = self._scrape_with_beautifulsoup(url)
            
            # Add to cache if successful
            if result and self.use_cache and self.cache:
                self.cache.add(url, {
                    'title': result.get('title'),
                    'method': result.get('method')
                })
            
            return result
                
        except Exception as e:
            logger.warning(f"Failed to scrape {url}: {e}")
            return None

    def _scrape_with_beautifulsoup(self, url: str) -> Optional[Dict[str, str]]:
        """
        Scrape content using BeautifulSoup.
        
        Args:
            url: URL to scrape
            
        Returns:
            Dictionary with extracted content
        """
        try:
            response = requests.get(url, headers=self.headers, timeout=self.timeout)
            
            # Check for HTTP errors
            if response.status_code == 404:
                logger.warning(f"❌ 404 Not Found: {url}")
                self.issue_stats['404'] += 1
                return None
            elif response.status_code == 403:
                logger.warning(f"❌ 403 Forbidden (blocked/authentication): {url}")
                self.issue_stats['403_blocked'] += 1
                return None
            elif response.status_code == 401:
                logger.warning(f"❌ 401 Unauthorized (login required): {url}")
                self.issue_stats['401_auth'] += 1
                return None
            elif response.status_code >= 500:
                logger.warning(f"❌ Server error ({response.status_code}): {url}")
                self.issue_stats['other_error'] += 1
                return None
            
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Remove script and style elements
            for script in soup(["script", "style", "nav", "footer", "header"]):
                script.decompose()
            
            # Extract title
            title = ""
            if soup.title:
                title = soup.title.string
            elif soup.find('h1'):
                title = soup.find('h1').get_text()
            
            # Try to find main content area
            main_content = None
            for selector in ['article', 'main', '[role="main"]', '.content', '#content']:
                main_content = soup.select_one(selector)
                if main_content:
                    break
            
            # Fall back to body if no main content found
            if not main_content:
                main_content = soup.body
            
            if not main_content:
                return None
            
            # Convert HTML to markdown with inline links
            base_url = f"{urlparse(url).scheme}://{urlparse(url).netloc}"
            if self.extract_links:
                content = self._html_to_markdown(main_content, base_url)
            else:
                # Just extract plain text without links
                content = main_content.get_text(separator='\n', strip=True)
            
            # Clean up excessive whitespace
            # Replace 3+ newlines with 2 newlines
            content = re.sub(r'\n{3,}', '\n\n', content)
            # Clean up spaces
            content = re.sub(r' +', ' ', content)
            content = content.strip()
            
            # Detect potential issues
            if not content or len(content) < 100:
                logger.warning(f"⚠️  Very short content ({len(content)} chars) - possible paywall/JS content: {url}")
                self.issue_stats['short_content'] += 1
                # Still return it, but with warning
            
            # Detect common paywall indicators
            paywall_keywords = ['subscribe', 'sign in to read', 'members only', 'login to continue']
            content_lower = content.lower()
            if any(keyword in content_lower for keyword in paywall_keywords):
                logger.warning(f"⚠️  Possible paywall detected: {url}")
                self.issue_stats['paywall'] += 1
            
            # Detect if mostly cookie consent/popups
            if len(content) < 500 and any(word in content_lower for word in ['cookie', 'consent', 'privacy policy']):
                logger.warning(f"⚠️  Content may be blocked by cookie consent popup: {url}")
            
            result = {
                'title': title.strip() if title else urlparse(url).netloc,
                'content': content,
                'url': url,
                'method': 'beautifulsoup'
            }
            
            return result
            
        except requests.exceptions.Timeout:
            logger.warning(f"⏱️  Timeout ({self.timeout}s) - site too slow: {url}")
            self.issue_stats['timeout'] += 1
            return None
        except requests.exceptions.ConnectionError:
            logger.warning(f"🔌 Connection error - site unreachable: {url}")
            self.issue_stats['connection_error'] += 1
            return None
        except requests.exceptions.TooManyRedirects:
            logger.warning(f"🔄 Too many redirects - possible broken link: {url}")
            self.issue_stats['other_error'] += 1
            return None
        except Exception as e:
            logger.warning(f"❌ Scraping failed for {url}: {type(e).__name__}: {e}")
            self.issue_stats['other_error'] += 1
            return None

    def _scrape_with_jina(self, url: str) -> Optional[Dict[str, str]]:
        """
        Scrape content using Jina AI Reader.
        
        Args:
            url: URL to scrape
            
        Returns:
            Dictionary with extracted content
        """
        try:
            # Jina Reader API: https://r.jina.ai/{url}
            jina_url = f"https://r.jina.ai/{url}"
            
            headers = self.headers.copy()
            if self.jina_api_key:
                headers['Authorization'] = f'Bearer {self.jina_api_key}'
            
            response = requests.get(jina_url, headers=headers, timeout=self.timeout)
            
            if response.status_code == 404:
                logger.warning(f"❌ 404 Not Found: {url}")
                self.issue_stats['404'] += 1
                return None
            elif response.status_code == 403:
                logger.warning(f"❌ 403 Forbidden (blocked by Jina): {url}")
                self.issue_stats['403_blocked'] += 1
                return None
            
            response.raise_for_status()
            
            content = response.text
            
            if not content or len(content) < 100:
                logger.warning(f"⚠️  Very short content from Jina ({len(content)} chars): {url}")
                self.issue_stats['short_content'] += 1
            
            # Jina returns markdown format
            # Extract title from first line if it's a heading
            lines = content.split('\n', 1)
            title = lines[0].strip('#').strip() if lines else urlparse(url).netloc
            
            return {
                'title': title,
                'content': content,
                'url': url,
                'method': 'jina'
            }
            
        except requests.exceptions.Timeout:
            logger.warning(f"⏱️  Timeout ({self.timeout}s) with Jina: {url}")
            self.issue_stats['timeout'] += 1
            return None
        except requests.exceptions.ConnectionError:
            logger.warning(f"🔌 Connection error to Jina: {url}")
            self.issue_stats['connection_error'] += 1
            return None
        except Exception as e:
            logger.warning(f"❌ Jina scraping failed for {url}: {type(e).__name__}: {e}")
            self.issue_stats['other_error'] += 1
            return None

    def scrape_urls(self, urls: List[str]) -> List[Dict[str, str]]:
        """
        Scrape multiple URLs.
        
        Args:
            urls: List of URLs to scrape
            
        Returns:
            List of scraped content dictionaries
        """
        results = []
        total = len(urls)
        
        for idx, url in enumerate(urls, 1):
            logger.info(f"Scraping URL {idx}/{total}: {url}")
            result = self.scrape_url(url)
            if result:
                results.append(result)
        
        logger.info(f"Successfully scraped {len(results)}/{total} URLs")
        
        # Show issue summary if there were problems
        total_issues = sum(self.issue_stats.values())
        if total_issues > 0:
            self.print_issue_summary()
        
        return results
    
    def print_issue_summary(self):
        """Print summary of scraping issues encountered."""
        total_issues = sum(self.issue_stats.values())
        
        if total_issues == 0:
            return
        
        logger.info("\n" + "="*60)
        logger.info("⚠️  SCRAPING ISSUES SUMMARY")
        logger.info("="*60)
        
        issue_labels = {
            '404': '❌ 404 Not Found',
            '403_blocked': '❌ 403 Blocked/Forbidden',
            '401_auth': '❌ 401 Login Required',
            'timeout': '⏱️  Timeouts',
            'connection_error': '🔌 Connection Errors',
            'paywall': '💰 Possible Paywalls',
            'short_content': '📄 Very Short Content (JS/blocked)',
            'other_error': '❌ Other Errors'
        }
        
        for key, count in self.issue_stats.items():
            if count > 0:
                logger.info(f"{issue_labels[key]}: {count}")
        
        logger.info("="*60 + "\n")
    
    def reset_issue_stats(self):
        """Reset issue statistics."""
        for key in self.issue_stats:
            self.issue_stats[key] = 0


class RaindropWebScraper:
    """
    Combines Raindrop connector with web scraping to get full content.
    Saves scraped content to organized directory structure.
    """

    def __init__(
        self, 
        raindrop_connector,
        scraper: Optional[WebScraper] = None,
        scrape_enabled: bool = True,
        output_dir: str = "data/raindrop",
        save_files: bool = True
    ):
        """
        Initialize combined Raindrop + web scraper.
        
        Args:
            raindrop_connector: Instance of RaindropConnector
            scraper: WebScraper instance (creates default if None)
            scrape_enabled: Whether to scrape URLs or just use metadata
            output_dir: Base directory for saving scraped content (default: data/raindrop)
            save_files: Whether to save markdown files to disk (default: True)
        """
        self.raindrop_connector = raindrop_connector
        self.scraper = scraper or WebScraper(use_cache=True)  # Use cache by default
        self.scrape_enabled = scrape_enabled
        self.save_files = save_files
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.saved_files: List[Path] = []  # Track saved files for review
    
    def _save_scraped_content(self, url: str, scraped: Dict, bookmark: Dict) -> Path:
        """
        Save scraped content to file system.
        
        Args:
            url: The URL that was scraped
            scraped: Scraped content dictionary
            bookmark: Raindrop bookmark metadata
            
        Returns:
            Path to the markdown file that was saved
        """
        # Create directory for this URL
        url_dirname = WebScraper._sanitize_url_for_dirname(url)
        url_dir = self.output_dir / url_dirname
        url_dir.mkdir(parents=True, exist_ok=True)
        
        # Save markdown content
        md_file = url_dir / "content.md"
        title = scraped.get('title') or bookmark.get('title', 'Untitled')
        content = scraped.get('content', '')
        
        with open(md_file, 'w', encoding='utf-8') as f:
            f.write(f"# {title}\n\n")
            f.write(f"**Source URL:** {url}\n\n")
            f.write(f"**Scraped:** {datetime.now().isoformat()}\n\n")
            f.write("---\n\n")
            f.write(content)
        
        # Save metadata
        metadata_file = url_dir / "metadata.json"
        metadata = {
            'url': url,
            'title': title,
            'scraped_at': datetime.now().isoformat(),
            'scraping_method': scraped.get('method', 'unknown'),
            'bookmark_id': str(bookmark.get('_id', '')),
            'collection': bookmark.get('collection_name', 'Unsorted'),
            'tags': bookmark.get('tags', []),
            'domain': bookmark.get('domain', urlparse(url).netloc),
            'created': bookmark.get('created'),
            'lastUpdate': bookmark.get('lastUpdate'),
        }
        
        with open(metadata_file, 'w', encoding='utf-8') as f:
            json.dump(metadata, f, indent=2, ensure_ascii=False)
        
        logger.info(f"📄 Saved: {md_file.relative_to(Path.cwd()) if md_file.is_relative_to(Path.cwd()) else md_file}")
        return md_file

    def sync(self, incremental: bool = True) -> List[Document]:
        """
        Sync Raindrop bookmarks and scrape their content.
        By default, saves markdown files to organized directory structure for review.
        
        Args:
            incremental: If True, only fetch new/updated bookmarks
            
        Returns:
            List of Document objects with scraped content
        """
        # Clear saved files list
        self.saved_files = []
        
        # Get bookmarks from Raindrop
        logger.info("Fetching bookmarks from Raindrop...")
        raw_bookmarks = self.raindrop_connector.fetch_data(incremental=incremental)
        
        if not self.scrape_enabled:
            # Just return documents with metadata
            return self.raindrop_connector.transform_to_documents(raw_bookmarks)
        
        # Extract URLs to scrape
        urls_to_scrape = []
        bookmark_map = {}
        
        for bookmark in raw_bookmarks:
            url = bookmark.get('link', '')
            if url and url.startswith('http'):
                urls_to_scrape.append(url)
                bookmark_map[url] = bookmark
        
        logger.info(f"Processing {len(urls_to_scrape)} URLs (skipping already cached)...")
        
        # Scrape all URLs (cache will prevent re-scraping)
        scraped_contents = self.scraper.scrape_urls(urls_to_scrape)
        
        # Filter out None results (cached URLs return None)
        scraped_contents = [s for s in scraped_contents if s is not None]
        
        if scraped_contents:
            logger.info(f"Successfully scraped {len(scraped_contents)} new URLs")
        else:
            logger.info("No new URLs to scrape (all cached)")
        
        # Create documents and save files
        documents = []
        
        for scraped in scraped_contents:
            url = scraped['url']
            bookmark = bookmark_map.get(url, {})
            
            # Save to file system if enabled (default: True)
            if self.save_files:
                try:
                    saved_file = self._save_scraped_content(url, scraped, bookmark)
                    self.saved_files.append(saved_file)
                except Exception as e:
                    logger.error(f"Failed to save scraped content for {url}: {e}")
                    continue
            
            # Build document content with scraped data
            content_parts = []
            
            # Title
            title = scraped.get('title') or bookmark.get('title', 'Untitled')
            content_parts.append(f"# {title}")
            
            # URL
            content_parts.append(f"\nSource URL: {url}")
            
            # Raindrop metadata
            collection_name = bookmark.get('collection_name', 'Unsorted')
            content_parts.append(f"Collection: {collection_name}")
            
            tags = bookmark.get('tags', [])
            if tags:
                content_parts.append(f"Tags: {', '.join(tags)}")
            
            # Scraped content
            content_parts.append(f"\n## Content\n\n{scraped['content']}")
            
            page_content = '\n'.join(content_parts)
            
            # Create metadata with required chunking fields
            bookmark_id = str(bookmark.get('_id', ''))
            url_dirname = WebScraper._sanitize_url_for_dirname(url)
            
            metadata = {
                # Raindrop-specific fields
                'source': 'raindrop_scraped',
                'bookmark_id': bookmark_id,
                'title': title,
                'url': url,
                'collection': collection_name,
                'scraping_method': scraped.get('method', 'unknown'),
                'created': bookmark.get('created'),
                'lastUpdate': bookmark.get('lastUpdate'),
                'domain': bookmark.get('domain', urlparse(url).netloc),
                # Required chunking fields
                'source_doc': title,
                'source_path': url,
                'doc_hash': str(hash(scraped['content'])),
                'source_sanitized': url_dirname,
                'num_pages': 1,
            }
            
            if tags:
                metadata['tags'] = tags
            
            doc = Document(
                page_content=page_content,
                metadata=metadata
            )
            documents.append(doc)
        
        logger.info(f"Created {len(documents)} documents with scraped content")
        
        # Show summary of saved files
        if self.save_files and self.saved_files:
            logger.info(f"\n📁 Saved {len(self.saved_files)} markdown files to: {self.output_dir.absolute()}")
            logger.info("💡 Use list_saved_files() to see all saved files")
        
        # Update sync timestamp
        self.raindrop_connector._update_sync_timestamp()
        
        return documents
    
    def list_saved_files(self, recent: Optional[int] = None) -> List[Path]:
        """
        List saved markdown files from last sync.
        
        Args:
            recent: If specified, return only N most recent files
            
        Returns:
            List of paths to saved markdown files
        """
        if recent:
            return self.saved_files[-recent:]
        return self.saved_files
    
    def print_saved_files(self, recent: Optional[int] = None):
        """
        Print list of saved markdown files for easy review.
        
        Args:
            recent: If specified, show only N most recent files
        """
        files = self.list_saved_files(recent=recent)
        
        if not files:
            print("No files saved in last sync.")
            return
        
        print(f"\n{'='*80}")
        print(f"📁 Saved Markdown Files ({len(files)} total)")
        print(f"   Location: {self.output_dir.absolute()}")
        print(f"{'='*80}\n")
        
        for i, file_path in enumerate(files, 1):
            # Read first line (title) from markdown
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    first_line = f.readline().strip().lstrip('#').strip()
                    title = first_line if first_line else "Untitled"
            except:
                title = "Could not read"
            
            rel_path = file_path.relative_to(Path.cwd()) if file_path.is_relative_to(Path.cwd()) else file_path
            print(f"{i}. {title}")
            print(f"   {rel_path}\n")
        
        print(f"{'='*80}\n")
        print("💡 To review files:")
        print(f"   cat {files[0].relative_to(Path.cwd()) if files and files[0].is_relative_to(Path.cwd()) else 'file'}")
        print(f"   # or open in your editor")
        print()
    
    def get_all_saved_directories(self) -> List[Path]:
        """
        Get all directories containing saved scraped content.
        
        Returns:
            List of directory paths
        """
        if not self.output_dir.exists():
            return []
        
        return [d for d in self.output_dir.iterdir() if d.is_dir()]
    
    def print_all_saved_content(self, limit: Optional[int] = None):
        """
        Print summary of all saved content (not just from last sync).
        
        Args:
            limit: Maximum number of entries to show
        """
        dirs = self.get_all_saved_directories()
        
        if not dirs:
            print(f"No saved content found in {self.output_dir.absolute()}")
            return
        
        # Sort by modification time (most recent first)
        dirs.sort(key=lambda d: d.stat().st_mtime, reverse=True)
        
        if limit:
            dirs = dirs[:limit]
        
        print(f"\n{'='*80}")
        print(f"📚 All Saved Content ({len(dirs)} items)")
        print(f"   Location: {self.output_dir.absolute()}")
        print(f"{'='*80}\n")
        
        for i, dir_path in enumerate(dirs, 1):
            md_file = dir_path / "content.md"
            meta_file = dir_path / "metadata.json"
            
            if md_file.exists():
                # Read title from markdown
                try:
                    with open(md_file, 'r', encoding='utf-8') as f:
                        first_line = f.readline().strip().lstrip('#').strip()
                        title = first_line if first_line else dir_path.name
                except:
                    title = dir_path.name
                
                # Read URL from metadata
                url = "N/A"
                if meta_file.exists():
                    try:
                        with open(meta_file, 'r', encoding='utf-8') as f:
                            metadata = json.load(f)
                            url = metadata.get('url', 'N/A')
                    except:
                        pass
                
                rel_path = md_file.relative_to(Path.cwd()) if md_file.is_relative_to(Path.cwd()) else md_file
                print(f"{i}. {title}")
                print(f"   📄 {rel_path}")
                print(f"   🔗 {url}\n")
        
        print(f"{'='*80}\n")