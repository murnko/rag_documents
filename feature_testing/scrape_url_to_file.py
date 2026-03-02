"""Scrape a URL and save output to markdown file with inline hyperlinks (RAG-ready)."""

import argparse
import json
import logging
import sys
from pathlib import Path
from datetime import datetime

# Add src to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root / 'src'))

from data_connector.web_scraper import WebScraper

logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')
logger = logging.getLogger(__name__)


def scrape_and_save(url: str, method: str = "beautifulsoup", output_dir: str = "scraper_output", extract_links: bool = True):
    """
    Scrape a URL and save the results to files.
    
    Args:
        url: The URL to scrape
        method: Scraping method ('beautifulsoup' or 'jina')
        output_dir: Directory to save output files
        extract_links: Whether to extract hyperlinks
    """
    logger.info(f"Scraping URL: {url}")
    logger.info(f"Method: {method}")
    
    # Create output directory
    output_path = Path(output_dir)
    output_path.mkdir(exist_ok=True)
    
    # Initialize scraper
    scraper = WebScraper(method=method, rate_limit_delay=0.5, extract_links=extract_links)
    
    # Scrape URL
    logger.info("Fetching content...")
    result = scraper.scrape_url(url)
    
    if not result:
        logger.error(f"Failed to scrape {url}")
        return False
    
    # Add timestamp
    result['scraped_at'] = datetime.now().isoformat()
    
    # Generate filename based on timestamp
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_title = "".join(c if c.isalnum() or c in (' ', '-', '_') else '_' for c in result.get('title', 'untitled'))
    safe_title = safe_title[:50]  # Limit length
    base_filename = f"{timestamp}_{safe_title}"
    
    # Save JSON with all metadata
    json_file = output_path / f"{base_filename}.json"
    with open(json_file, 'w', encoding='utf-8') as f:
        json.dump(result, f, indent=2, ensure_ascii=False)
    logger.info(f"✅ Saved JSON to: {json_file}")
    
    # Save markdown content with inline links
    md_file = output_path / f"{base_filename}.md"
    with open(md_file, 'w', encoding='utf-8') as f:
        f.write(f"# {result.get('title', 'N/A')}\n\n")
        f.write(f"**Source:** {result.get('url', url)}\n")
        f.write(f"**Scraped:** {result.get('scraped_at', 'N/A')}\n")
        f.write(f"**Method:** {method}\n\n")
        f.write("---\n\n")
        f.write(result.get('content', ''))
    logger.info(f"✅ Saved markdown to: {md_file}")
    
    # Print summary
    content = result.get('content', '')
    # Count markdown links in content
    import re
    link_count = len(re.findall(r'\[([^\]]+)\]\(([^)]+)\)', content))
    
    print("\n" + "="*80)
    print("SCRAPING SUMMARY")
    print("="*80)
    print(f"Title:          {result.get('title', 'N/A')}")
    print(f"URL:            {result.get('url', url)}")
    print(f"Method:         {method}")
    print(f"Content Length: {len(content)} characters")
    print(f"Inline Links:   {link_count} found")
    print(f"Scraped At:     {result.get('scraped_at', 'N/A')}")
    print(f"\nFiles saved to: {output_path.absolute()}")
    print(f"  - {json_file.name}")
    print(f"  - {md_file.name}")
    print("="*80 + "\n")
    
    return True


def main():
    parser = argparse.ArgumentParser(
        description="Scrape URLs and save as markdown with inline hyperlinks (RAG-ready)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Scrape with BeautifulSoup (default) - outputs markdown with inline links
  python %(prog)s https://example.com
  
  # Scrape with Jina AI Reader
  python %(prog)s https://example.com --method jina
  
  # Save to custom directory
  python %(prog)s https://example.com --output my_scrapes/
  
  # Disable inline links (output plain text)
  python %(prog)s https://example.com --no-links
  
  # Multiple URLs
  python %(prog)s https://example.com https://another-site.com

Output:
  - JSON file with metadata
  - Markdown file with inline hyperlinks (perfect for RAG)
        """
    )
    
    parser.add_argument(
        'urls',
        nargs='+',
        help='URL(s) to scrape'
    )
    
    parser.add_argument(
        '-m', '--method',
        choices=['beautifulsoup', 'jina'],
        default='beautifulsoup',
        help='Scraping method to use (default: beautifulsoup)'
    )
    
    parser.add_argument(
        '-o', '--output',
        default='scraper_output',
        help='Output directory for saved files (default: scraper_output/)'
    )
    
    parser.add_argument(
        '--no-links',
        action='store_true',
        help='Disable hyperlink extraction (output plain text instead of markdown)'
    )
    
    args = parser.parse_args()
    
    print(f"\n🔍 URL Scraper - Saving output to files\n")
    
    success_count = 0
    failed_count = 0
    
    for i, url in enumerate(args.urls, 1):
        if len(args.urls) > 1:
            print(f"\n[{i}/{len(args.urls)}] Processing: {url}")
        
        try:
            if scrape_and_save(url, method=args.method, output_dir=args.output, extract_links=not args.no_links):
                success_count += 1
            else:
                failed_count += 1
        except Exception as e:
            logger.error(f"Error scraping {url}: {e}")
            failed_count += 1
    
    # Final summary
    if len(args.urls) > 1:
        print(f"\n{'='*80}")
        print(f"FINAL SUMMARY: {success_count} succeeded, {failed_count} failed")
        print(f"{'='*80}\n")
    
    sys.exit(0 if failed_count == 0 else 1)


if __name__ == "__main__":
    main()
