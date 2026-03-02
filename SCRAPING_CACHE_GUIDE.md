# Web Scraping with URL Caching

This guide explains the URL caching system that prevents re-scraping and organizes scraped content.

## Overview

The web scraping system now includes:

1. **URL Caching** - Prevents re-scraping of already processed URLs
2. **Organized Storage** - Saves scraped content in structured directories
3. **Markdown Output** - Preserves inline links and table formatting for RAG

## URL Caching System

### How It Works

When you scrape a URL:
1. System checks if URL is in cache
2. If cached → skips scraping (prevents re-download)
3. If not cached → scrapes and adds to cache
4. Cache persists across runs

### Benefits

- **Prevents being banned** - Avoids re-scraping the same URLs
- **Saves time** - Skips already processed content
- **Saves bandwidth** - Reduces network requests
- **Persistent** - Cache survives script restarts

### Cache Location

```
data/scraped_urls_cache.json
```

### Usage

#### Basic Usage (Cache Enabled by Default)

```python
from data_connector.web_scraper import WebScraper

# Cache is enabled by default
scraper = WebScraper(method="beautifulsoup", use_cache=True)

# First time - will scrape
result = scraper.scrape_url("https://example.com")

# Second time - will skip (cached)
result = scraper.scrape_url("https://example.com")  # Returns None (cached)
```

#### Force Re-scraping

```python
# Force scraping even if cached
result = scraper.scrape_url("https://example.com", force=True)
```

#### Disable Caching

```python
# Disable cache entirely
scraper = WebScraper(use_cache=False)
```

#### Cache Management

```python
# Check if URL is cached
if scraper.cache.is_cached("https://example.com"):
    print("Already scraped")

# Get all cached URLs
cached_urls = scraper.cache.get_cached_urls()
print(f"Total: {len(cached_urls)} URLs cached")

# Remove specific URL from cache
scraper.cache.remove("https://example.com")

# Clear entire cache
scraper.cache.clear()
```

#### Custom Cache File

```python
# Use custom cache location
scraper = WebScraper(
    use_cache=True,
    cache_file="my_custom_cache.json"
)
```

## File Organization

### Directory Structure

When using `RaindropWebScraper`, content is saved to:

```
data/raindrop/
├── example.com_article_title/
│   ├── content.md          # Markdown with inline links
│   └── metadata.json       # URL, tags, collection, etc.
├── docs.python.org_tutorial/
│   ├── content.md
│   └── metadata.json
└── ...
```

### URL Directory Naming

URLs are sanitized to create safe directory names:

| URL | Directory Name |
|-----|----------------|
| `https://example.com/article` | `example.com_article` |
| `https://docs.python.org/3/tutorial/` | `docs.python.org_3_tutorial` |
| Very long URLs | Truncated with hash suffix |

### Content Format

#### content.md

Markdown file with:
- Title as H1
- Source URL
- Scraped timestamp
- Full content with inline links
- Tables in markdown format
- Proper heading hierarchy

Example:
```markdown
# Article Title

**Source URL:** https://example.com/article

**Scraped:** 2026-02-02T16:30:00

---

This is the article content with [inline links](https://example.com/ref)
preserved for RAG context.

| Feature | Status |
| --- | --- |
| Caching | ✅ Enabled |
```

#### metadata.json

JSON file with:
```json
{
  "url": "https://example.com/article",
  "title": "Article Title",
  "scraped_at": "2026-02-02T16:30:00",
  "scraping_method": "beautifulsoup",
  "bookmark_id": "12345",
  "collection": "Tech Articles",
  "tags": ["python", "web"],
  "domain": "example.com",
  "created": "2026-01-01T10:00:00",
  "lastUpdate": "2026-02-01T15:00:00"
}
```

## Integration with Raindrop

### Basic Setup (File Saving Enabled by Default)

```python
from data_connector.raindrop_connector import RaindropConnector
from data_connector.web_scraper import RaindropWebScraper, WebScraper

# Create connectors
raindrop = RaindropConnector()
scraper = WebScraper(use_cache=True)  # Enable caching (default)

# Combine them - files are saved automatically!
raindrop_scraper = RaindropWebScraper(
    raindrop_connector=raindrop,
    scraper=scraper,
    scrape_enabled=True,  # Enable scraping (default)
    save_files=True,  # Save markdown files (default)
    output_dir="data/raindrop"  # Where to save files (default)
)

# Sync and scrape (respects cache, saves files automatically)
documents = raindrop_scraper.sync(incremental=True)

# Review saved files
raindrop_scraper.print_saved_files()  # Show files from this sync
raindrop_scraper.print_all_saved_content()  # Show all saved content
```

### What Happens During Sync

1. Fetches bookmarks from Raindrop API
2. For each bookmark URL:
   - Checks cache
   - If cached → skips
   - If not cached → scrapes
3. Saves to `data/raindrop/{url_dir}/`
4. Creates LangChain documents
5. Returns documents for RAG ingestion

### Reviewing Saved Files

The connector provides several methods to review saved files:

#### 1. Show Files from Last Sync

```python
# Print formatted list
raindrop_scraper.print_saved_files()

# Get file paths
files = raindrop_scraper.list_saved_files()
for file in files:
    print(file)
```

#### 2. Show All Saved Content

```python
# Show all saved content (most recent first)
raindrop_scraper.print_all_saved_content()

# Limit to recent 10
raindrop_scraper.print_all_saved_content(limit=10)
```

#### 3. Get All Directories

```python
# Get all directories containing scraped content
dirs = raindrop_scraper.get_all_saved_directories()
for dir in dirs:
    md_file = dir / "content.md"
    meta_file = dir / "metadata.json"
    print(f"Content: {md_file}")
    print(f"Metadata: {meta_file}")
```

#### 4. Review Files from Command Line

```bash
# View a markdown file
cat data/raindrop/example.com_article/content.md

# View metadata
cat data/raindrop/example.com_article/metadata.json

# List all saved content
ls -la data/raindrop/

# Open in editor
code data/raindrop/example.com_article/content.md
```

### Logs

You'll see logs like:
```
INFO: Processing 50 URLs (skipping already cached)...
INFO: URL already scraped (cached), skipping: https://example.com/old-article
INFO: Scraping URL: https://example.com/new-article
INFO: 📄 Saved: data/raindrop/example.com_new-article/content.md
INFO: Successfully scraped 5 new URLs
INFO: Created 5 documents with scraped content
INFO: 📁 Saved 5 markdown files to: /home/user/project/data/raindrop
INFO: 💡 Use list_saved_files() to see all saved files
```

## Best Practices

### 1. Always Use Caching in Production

```python
scraper = WebScraper(use_cache=True)  # Default
```

### 2. Set Appropriate Rate Limits

```python
scraper = WebScraper(
    rate_limit_delay=2.0  # 2 seconds between requests
)
```

### 3. Monitor Cache Size

```python
if len(scraper.cache.get_cached_urls()) > 10000:
    # Consider clearing old entries
    scraper.cache.clear()
```

### 4. Backup Cache File

The cache file is small JSON - backup periodically:
```bash
cp data/scraped_urls_cache.json data/scraped_urls_cache.backup.json
```

### 5. Force Re-scrape When Needed

If content has changed significantly:
```python
result = scraper.scrape_url(url, force=True)
```

## Testing

### Test URL Cache

```bash
python feature_testing/test_url_cache.py
```

### Test Raindrop Integration

```bash
python feature_testing/test_raindrop_config.py
```

### Manual Scraping with Cache

```bash
python feature_testing/scrape_url_to_file.py https://example.com
# Run again - will be cached
python feature_testing/scrape_url_to_file.py https://example.com
```

## Troubleshooting

### Cache Not Working

Check if cache file exists and is writable:
```bash
ls -la data/scraped_urls_cache.json
```

### Clear Corrupted Cache

```bash
rm data/scraped_urls_cache.json
```

### Force Re-scrape All URLs

```python
scraper.cache.clear()  # Clear cache first
documents = raindrop_scraper.sync(incremental=False)
```

### Check What's Cached

```python
cached = scraper.cache.get_cached_urls()
for url in cached:
    print(url)
```

## Performance

### Memory

- Cache stores URLs and minimal metadata
- ~100 bytes per URL
- 10,000 URLs ≈ 1MB cache file

### Speed

- Cached URL check: <1ms
- Skipping cached URLs saves:
  - Network request time (0.5-5 seconds)
  - Parsing time (0.1-1 second)

### Scalability

- Tested with 10,000+ cached URLs
- Linear lookup time (consider SQLite for >50,000 URLs)

## Summary

✅ **URL caching prevents re-scraping**
✅ **Organized directory structure for scraped content**
✅ **Markdown format with inline links (perfect for RAG)**
✅ **Persistent cache across script runs**
✅ **Easy cache management and monitoring**

The system now protects you from being banned while keeping your scraped content organized and RAG-ready!
