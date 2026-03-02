# Connector File Saving - Quick Reference

The Raindrop connector **automatically downloads and saves markdown files by default**.

## Quick Start

```python
from data_connector.raindrop_connector import RaindropConnector
from data_connector.web_scraper import RaindropWebScraper, WebScraper

# Initialize
raindrop = RaindropConnector()
scraper = WebScraper(use_cache=True)

# Create connector (saves files by default!)
connector = RaindropWebScraper(
    raindrop_connector=raindrop,
    scraper=scraper
)

# Download and save all bookmarks
documents = connector.sync()

# Review saved files
connector.print_saved_files()
```

## What Gets Saved?

### Directory Structure

```
data/raindrop/
├── example.com_article/
│   ├── content.md          # Markdown with inline links
│   └── metadata.json       # Full metadata
├── docs.python.org_tutorial/
│   ├── content.md
│   └── metadata.json
└── ...
```

### Markdown File Format

Each `content.md` file includes:
- ✅ Title and source URL
- ✅ Full content with **inline hyperlinks** preserved
- ✅ Tables in markdown format
- ✅ Proper heading hierarchy
- ✅ Perfect for RAG systems

Example:
```markdown
# Understanding Web Scraping

**Source URL:** https://example.com/article

**Scraped:** 2026-02-02T16:30:00

---

Web scraping is the process of extracting data from [websites](https://example.com).
You can learn more about [Python tools](https://python.org) for scraping.

| Tool | Purpose |
| --- | --- |
| [BeautifulSoup](https://bs4.org) | HTML parsing |
| [Scrapy](https://scrapy.org) | Full framework |
```

## Reviewing Saved Files

### Method 1: Print in Python

```python
# Show files from last sync
connector.print_saved_files()

# Show all saved content
connector.print_all_saved_content()

# Get specific files
files = connector.list_saved_files()
```

### Method 2: Command Line

```bash
# List all directories
ls -la data/raindrop/

# View a markdown file
cat data/raindrop/example.com_article/content.md

# View metadata
cat data/raindrop/example.com_article/metadata.json

# Open in your editor
code data/raindrop/example.com_article/content.md
vim data/raindrop/example.com_article/content.md
```

### Method 3: File Explorer

Simply navigate to:
```
your_project/data/raindrop/
```

Each directory contains:
- 📄 `content.md` - The scraped content (open and review)
- 📋 `metadata.json` - Metadata (tags, collection, timestamps)

## Key Features

### 1. Automatic Saving (Default: ON)

Files are saved automatically every time you run `sync()`:

```python
documents = connector.sync()  # Files saved automatically!
```

### 2. URL Caching (Prevents Re-scraping)

URLs are cached after first download:

```python
# First run - downloads and saves
documents = connector.sync()  # Downloads 50 URLs

# Second run - skips cached URLs
documents = connector.sync()  # Skips 50 cached URLs
```

### 3. Organized Directory Names

URLs are converted to safe, readable directory names:

| URL | Directory Name |
|-----|----------------|
| `https://example.com/article` | `example.com_article` |
| `https://docs.python.org/3/tutorial/` | `docs.python.org_3_tutorial` |
| `https://blog.site.com/2024/post?id=123` | `blog.site.com_2024_post_id_123` |

### 4. Inline Links Preserved

Unlike plain text extraction, links stay in context:

❌ Plain text:
```
Read more about Python at the official documentation.
```

✅ Markdown with inline links:
```markdown
Read more about [Python](https://python.org) at the [official documentation](https://docs.python.org).
```

This is **critical for RAG systems** to understand link context!

## Configuration Options

### Disable File Saving

```python
connector = RaindropWebScraper(
    raindrop_connector=raindrop,
    scraper=scraper,
    save_files=False  # Don't save files to disk
)
```

### Custom Output Directory

```python
connector = RaindropWebScraper(
    raindrop_connector=raindrop,
    scraper=scraper,
    output_dir="my_custom_directory"  # Custom location
)
```

### Disable Scraping (Metadata Only)

```python
connector = RaindropWebScraper(
    raindrop_connector=raindrop,
    scraper=scraper,
    scrape_enabled=False  # Only fetch Raindrop metadata
)
```

### Disable URL Caching

```python
scraper = WebScraper(use_cache=False)  # Allow re-scraping
connector = RaindropWebScraper(
    raindrop_connector=raindrop,
    scraper=scraper
)
```

## Common Use Cases

### 1. Initial Download

Download all your Raindrop bookmarks:

```python
# First time - downloads everything
documents = connector.sync(incremental=False)
connector.print_saved_files()
```

### 2. Incremental Updates

Get only new bookmarks:

```python
# Only new/updated since last sync
documents = connector.sync(incremental=True)
```

### 3. Review Before RAG Ingestion

Review saved files before adding to RAG:

```python
# Download and save
documents = connector.sync()

# Review what was saved
connector.print_all_saved_content(limit=10)

# Manually check files in data/raindrop/

# If satisfied, ingest to RAG
# (documents are already in memory)
```

### 4. Re-process Specific URLs

```python
# Remove from cache to force re-scrape
connector.scraper.cache.remove("https://example.com/article")

# Re-download
documents = connector.sync()
```

## Testing

### Test File Saving

```bash
python feature_testing/test_raindrop_scraper_save.py
```

This will:
1. Sync Raindrop bookmarks
2. Scrape and save markdown files
3. Show where files are saved
4. Display instructions for review

### Example Script

See: `examples/raindrop_download_example.py`

```bash
python examples/raindrop_download_example.py
```

## Benefits

✅ **Automatic** - Files saved by default, no extra code needed
✅ **Organized** - Clean directory structure per URL
✅ **Reviewable** - Easy to inspect before ingesting
✅ **RAG-Ready** - Markdown with inline links preserved
✅ **Cached** - Won't re-download the same URL
✅ **Persistent** - Files stay on disk for future use

## Default Behavior Summary

| Feature | Default | Purpose |
|---------|---------|---------|
| `scrape_enabled` | `True` | Download full content from URLs |
| `save_files` | `True` | Save markdown files to disk |
| `use_cache` | `True` | Prevent re-scraping |
| `extract_links` | `True` | Preserve inline hyperlinks |
| `output_dir` | `data/raindrop` | Where files are saved |

## Support

- Full guide: `SCRAPING_CACHE_GUIDE.md`
- Test scripts: `feature_testing/`
- Example: `examples/raindrop_download_example.py`

**By default, the connector downloads and saves markdown files for easy review!** 📁✨
