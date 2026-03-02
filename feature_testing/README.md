# Feature Testing Scripts

This directory contains R&D and feature testing scripts for manual testing and experimentation.

These scripts are **not** unit tests and are kept separate from the `tests/` directory.

## Available Scripts

### Web Scraping Tests

- **`test_web_scraper.py`** - Test BeautifulSoup and Jina AI web scraping functionality
  ```bash
  python feature_testing/test_web_scraper.py
  ```

- **`scrape_url_to_file.py`** - Scrape any URL and save output to file for inspection
  ```bash
  # Scrape a single URL
  python feature_testing/scrape_url_to_file.py https://example.com
  
  # Use Jina AI Reader
  python feature_testing/scrape_url_to_file.py https://example.com --method jina
  
  # Scrape multiple URLs
  python feature_testing/scrape_url_to_file.py https://site1.com https://site2.com
  
  # Custom output directory
  python feature_testing/scrape_url_to_file.py https://example.com --output my_scrapes/
  
  # Disable inline links (plain text)
  python feature_testing/scrape_url_to_file.py https://example.com --no-links
  ```
  
  Output files are saved to `scraper_output/` by default:
  - `.json` file with full metadata
  - `.md` file with markdown content including:
    - Inline hyperlinks preserved in context
    - Tables converted to markdown format
    - Proper heading structure
    - Perfect for RAG systems

### Raindrop API Tests

- **`test_raindrop_config.py`** - Verify Raindrop API configuration and connectivity
  ```bash
  python feature_testing/test_raindrop_config.py
  ```

- **`test_raindrop_raw.py`** - Test Raindrop API directly without connectors
  ```bash
  python feature_testing/test_raindrop_raw.py
  ```

- **`test_url_cache.py`** - Test URL caching to prevent re-scraping
  ```bash
  python feature_testing/test_url_cache.py
  ```

- **`test_scraper_issues.py`** - Test scraper issue detection (404s, timeouts, etc.)
  ```bash
  python feature_testing/test_scraper_issues.py
  ```

- **`test_raindrop_scraper_save.py`** - Test Raindrop scraper with automatic file saving
  ```bash
  python feature_testing/test_raindrop_scraper_save.py
  ```
  
  This demonstrates:
  - Automatic saving of scraped content to markdown files
  - Organized directory structure (`data/raindrop/`)
  - URL caching to prevent re-scraping
  - Easy review of saved files

## Usage

All scripts can be run from the project root directory:

```bash
cd /path/to/rag_documents
python feature_testing/<script_name>.py
```

Or directly with absolute paths from anywhere:

```bash
python /path/to/rag_documents/feature_testing/<script_name>.py
```

## Purpose

These scripts are useful for:
- Quick feature validation
- API connectivity testing
- Manual experimentation
- Development and debugging

For automated testing, see the `tests/` directory.
