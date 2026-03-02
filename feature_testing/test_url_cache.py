"""Test URL caching functionality to prevent re-scraping."""

import sys
from pathlib import Path

# Add src to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root / 'src'))

from data_connector.web_scraper import WebScraper

def main():
    print("\n" + "="*80)
    print("URL CACHE TEST - Preventing Re-scraping")
    print("="*80 + "\n")
    
    # Create scraper with caching enabled
    scraper = WebScraper(method="beautifulsoup", use_cache=True)
    
    test_url = "https://en.wikipedia.org/wiki/Web_scraping"
    
    print(f"Testing URL: {test_url}\n")
    
    # First scrape
    print("🔍 First scrape attempt...")
    result1 = scraper.scrape_url(test_url)
    
    if result1:
        print(f"✅ Successfully scraped!")
        print(f"   Title: {result1['title']}")
        print(f"   Content length: {len(result1['content'])} characters")
        print(f"   URL added to cache")
    else:
        print("❌ Failed to scrape")
        return
    
    print("\n" + "-"*80 + "\n")
    
    # Second scrape (should be skipped due to cache)
    print("🔍 Second scrape attempt (should be cached)...")
    result2 = scraper.scrape_url(test_url)
    
    if result2 is None:
        print("✅ URL was cached - scraping skipped (prevented re-scraping)")
    else:
        print("⚠️  URL was scraped again (cache not working)")
    
    print("\n" + "-"*80 + "\n")
    
    # Check cache status
    if scraper.cache:
        cached_urls = scraper.cache.get_cached_urls()
        print(f"📋 Cache status:")
        print(f"   Total cached URLs: {len(cached_urls)}")
        print(f"   Cache file: {scraper.cache.cache_file}")
    
    print("\n" + "="*80)
    print("Cache test complete!")
    print("="*80 + "\n")
    
    print("💡 To force re-scraping of a cached URL, use:")
    print("   scraper.scrape_url(url, force=True)")
    print("\n💡 To clear the cache:")
    print("   scraper.cache.clear()")
    print()

if __name__ == "__main__":
    main()
