# Web Scraping Guide for Raindrop URLs

This guide explains how to use the web scraping feature to extract full content from URLs stored in your Raindrop bookmarks.

## Overview

The Raindrop connector now supports two modes:

1. **Metadata Only** (default before) - Just fetches bookmark titles, descriptions, and tags
2. **Web Scraping** (new) - Fetches full page content from each URL for better RAG results

## Quick Start

### 1. Enable Web Scraping

Edit `src/config/config.json`:

```json
"raindrop": {
    "enabled": true,
    "type": "api",
    "sync_interval_hours": 24,
    "api_base_url": "https://api.raindrop.io/rest/v1",
    "web_scraping": {
        "enabled": true,
        "method": "beautifulsoup",
        "rate_limit_delay": 0.5,
        "timeout": 30
    }
}
```

### 2. Install Dependencies

```bash
pip install beautifulsoup4 lxml
```

### 3. Run the Pipeline

```bash
poetry run python src/scripts/run_vectorize_pipeline.py --source raindrop
```

## Configuration Options

### Web Scraping Settings

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `enabled` | boolean | `false` | Enable/disable web scraping |
| `method` | string | `"beautifulsoup"` | Scraping method: `"beautifulsoup"` or `"jina"` |
| `rate_limit_delay` | float | `0.5` | Delay between requests in seconds |
| `timeout` | int | `30` | HTTP request timeout in seconds |

### Scraping Methods

#### Method 1: BeautifulSoup (Recommended)

**Pros:**
- ✅ Free and unlimited
- ✅ Fast local processing
- ✅ No API dependencies
- ✅ Works offline once downloaded

**Cons:**
- ⚠️ Quality depends on site structure
- ⚠️ May struggle with JavaScript-heavy sites
- ⚠️ Requires manual tuning for edge cases

**Configuration:**
```json
"web_scraping": {
    "enabled": true,
    "method": "beautifulsoup",
    "rate_limit_delay": 0.5,
    "timeout": 30
}
```

#### Method 2: Jina AI Reader (Optional)

**Pros:**
- ✅ Cleaner article extraction
- ✅ Better handling of complex sites
- ✅ Returns markdown format
- ✅ No parsing logic needed

**Cons:**
- ⚠️ Requires API access
- ⚠️ Has rate limits
- ⚠️ May have costs for high volume
- ⚠️ Slower due to API latency

**Configuration:**
```json
"web_scraping": {
    "enabled": true,
    "method": "jina",
    "rate_limit_delay": 1.0,
    "timeout": 60
}
```

**Optional: Add Jina API Key** (free tier available)

In `src/config/secrets.env`:
```bash
JINA_API_KEY=your_jina_api_key_here  # Optional
```

Then update the connector initialization to pass it (see Advanced Usage below).

## How It Works

### Without Web Scraping (Metadata Only)

```
Raindrop API → Bookmark metadata → Documents
                 (title, URL, tags)
```

**Example document:**
```
Bookmark: How to Build RAG Systems
URL: https://example.com/article
Description: A guide to building RAG
Collection: AI Research
Tags: AI, RAG, Tutorial
```

### With Web Scraping Enabled

```
Raindrop API → URLs → Web Scraper → Full content → Documents
```

**Example document:**
```
# How to Build RAG Systems

Source URL: https://example.com/article
Collection: AI Research
Tags: AI, RAG, Tutorial

## Content

[Full article text extracted from the webpage...]

Introduction to RAG systems...
Step 1: Data ingestion...
Step 2: Vector embeddings...
[etc...]
```

## Usage Examples

### Example 1: Sync with BeautifulSoup

```python
from data_connector.raindrop_connector import RaindropConnector
from data_connector.web_scraper import RaindropWebScraper, WebScraper

# Initialize connectors
raindrop = RaindropConnector()
scraper = WebScraper(
    method="beautifulsoup",
    rate_limit_delay=0.5,
    timeout=30
)

# Combine them
web_scraper = RaindropWebScraper(
    raindrop_connector=raindrop,
    scraper=scraper,
    scrape_enabled=True
)

# Sync and get documents with full content
documents = web_scraper.sync(incremental=True)

print(f"Scraped {len(documents)} URLs")
```

### Example 2: Metadata Only (Disable Scraping)

```python
from data_connector.raindrop_connector import RaindropConnector

# Just use the basic connector
raindrop = RaindropConnector()
documents = raindrop.sync(incremental=True)

# Only gets bookmark metadata, no web scraping
```

### Example 3: Using Jina AI Reader

```python
from data_connector.web_scraper import RaindropWebScraper, WebScraper
from data_connector.raindrop_connector import RaindropConnector

raindrop = RaindropConnector()
scraper = WebScraper(
    method="jina",
    jina_api_key="your_key_here",  # Optional
    rate_limit_delay=1.0,
    timeout=60
)

web_scraper = RaindropWebScraper(
    raindrop_connector=raindrop,
    scraper=scraper,
    scrape_enabled=True
)

documents = web_scraper.sync(incremental=True)
```

## Performance Considerations

### Rate Limiting

To avoid overwhelming target websites:

```json
"rate_limit_delay": 0.5  // Wait 0.5 seconds between requests
```

**Recommended values:**
- Personal sites: `0.5` - `1.0` seconds
- Large sites: `0.2` - `0.5` seconds
- High volume: Use Jina API instead

### Timeout Settings

```json
"timeout": 30  // Wait max 30 seconds per page
```

**Recommended values:**
- Fast sites: `15` - `30` seconds
- Slow/complex sites: `30` - `60` seconds
- If timeout errors occur, increase this value

### Handling Failures

The scraper logs warnings for failed URLs and continues:

```
2026-02-02 15:30:00 - WARNING - Failed to scrape https://example.com/broken: HTTP 404
2026-02-02 15:30:01 - INFO - Scraping URL 5/10: https://example.com/next
```

Failed URLs are skipped automatically.

## Incremental Updates

### First Sync (Full)

```bash
poetry run python src/scripts/run_vectorize_pipeline.py --source raindrop --no-incremental
```

Scrapes **all** bookmarks in Raindrop.

### Subsequent Syncs (Incremental)

```bash
poetry run python src/scripts/run_vectorize_pipeline.py --source raindrop
```

Only scrapes **new or updated** bookmarks since last sync.

## Troubleshooting

### Issue: Scraped content is messy or incomplete

**Solution 1:** Adjust BeautifulSoup extraction
- The scraper looks for `<article>`, `<main>`, or `.content` elements
- Edit `web_scraper.py` to customize selectors for specific sites

**Solution 2:** Switch to Jina
```json
"method": "jina"
```

### Issue: Too slow / timing out

**Solutions:**
- Reduce timeout: `"timeout": 15`
- Increase rate limit: `"rate_limit_delay": 1.0`
- Process bookmarks in batches
- Use Jina API (handles complexity better)

### Issue: Getting blocked by websites

**Solutions:**
- Increase rate limit delay: `"rate_limit_delay": 2.0`
- Use Jina API (they handle this)
- Add more realistic User-Agent (edit `web_scraper.py`)

### Issue: JavaScript-heavy sites return empty content

**Problem:** BeautifulSoup can't execute JavaScript

**Solutions:**
- Use Jina AI Reader (handles JS)
- Or use Selenium/Playwright (requires more setup)

## Best Practices

1. **Start with BeautifulSoup** - Free and works for most sites
2. **Test with small batches** - Try 10-20 bookmarks first
3. **Monitor logs** - Check which URLs fail to scrape
4. **Use incremental sync** - Only scrape new content
5. **Respect rate limits** - Don't overwhelm target sites
6. **Switch to Jina for complex sites** - If BeautifulSoup fails

## Cost Estimation

### BeautifulSoup (Free)
- No API costs
- Only compute costs (minimal)
- **Cost per 1000 URLs:** $0

### Jina AI Reader
- Free tier: Limited requests per month
- Paid tiers: Check [Jina AI pricing](https://jina.ai/)
- **Estimated cost:** Check current Jina.ai pricing

## Advanced Usage

### Custom Scraping Logic

Edit `src/data_connector/web_scraper.py` to customize:

```python
def _scrape_with_beautifulsoup(self, url: str) -> Optional[Dict[str, str]]:
    # Add custom selectors
    for selector in ['article', 'main', '.your-custom-class']:
        main_content = soup.select_one(selector)
        if main_content:
            break
    # ... rest of the code
```

### Filtering URLs

Skip certain domains or URL patterns:

```python
# In RaindropWebScraper.sync()
urls_to_scrape = []
for bookmark in raw_bookmarks:
    url = bookmark.get('link', '')
    # Skip YouTube, Twitter, etc.
    if 'youtube.com' in url or 'twitter.com' in url:
        continue
    urls_to_scrape.append(url)
```

### Passing Jina API Key

Update `src/scripts/steps/connector_step.py`:

```python
from config import settings

scraper = WebScraper(
    method=web_scraping_config.get("method", "beautifulsoup"),
    jina_api_key=settings.JINA_API_KEY,  # Add this
    rate_limit_delay=web_scraping_config.get("rate_limit_delay", 0.5),
    timeout=web_scraping_config.get("timeout", 30)
)
```

## Next Steps

1. ✅ Review the web scraping code
2. ✅ Configure `config.json` with your preferences
3. ✅ Install dependencies: `pip install beautifulsoup4 lxml`
4. ✅ Test with a small batch: `--source raindrop`
5. ✅ Monitor results and adjust settings
6. ✅ Optional: Try Jina for better quality

## Related Files

- `src/data_connector/web_scraper.py` - Main scraping logic
- `src/data_connector/raindrop_connector.py` - Raindrop API connector
- `src/scripts/steps/connector_step.py` - Integration with pipeline
- `src/config/config.json` - Configuration
- `requirements.txt` - Dependencies
