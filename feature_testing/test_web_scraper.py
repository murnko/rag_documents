"""Quick test script for web scraping functionality."""

import logging
import sys
from pathlib import Path

# Add src to path (resolve relative to this file's location)
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root / 'src'))

from data_connector.web_scraper import WebScraper

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def test_beautifulsoup():
    """Test BeautifulSoup scraping."""
    logger.info("=" * 60)
    logger.info("Testing BeautifulSoup Web Scraper")
    logger.info("=" * 60)
    
    scraper = WebScraper(method="beautifulsoup", rate_limit_delay=0.5)
    
    # Test URLs
    test_urls = [
        "https://en.wikipedia.org/wiki/Retrieval-augmented_generation",
        "https://python.langchain.com/docs/tutorials/rag/",
    ]
    
    for url in test_urls:
        logger.info(f"\nScraping: {url}")
        result = scraper.scrape_url(url)
        
        if result:
            logger.info(f"✅ Success!")
            logger.info(f"Title: {result['title']}")
            logger.info(f"Content length: {len(result['content'])} chars")
            logger.info(f"First 200 chars: {result['content'][:200]}...")
        else:
            logger.error(f"❌ Failed to scrape {url}")
    
    logger.info("\n" + "=" * 60)
    logger.info("BeautifulSoup test complete")
    logger.info("=" * 60)


def test_jina():
    """Test Jina AI Reader (optional)."""
    logger.info("\n" + "=" * 60)
    logger.info("Testing Jina AI Reader (optional)")
    logger.info("=" * 60)
    
    scraper = WebScraper(method="jina", rate_limit_delay=1.0)
    
    # Test with a single URL
    test_url = "https://en.wikipedia.org/wiki/Retrieval-augmented_generation"
    
    logger.info(f"\nScraping with Jina: {test_url}")
    result = scraper.scrape_url(test_url)
    
    if result:
        logger.info(f"✅ Success!")
        logger.info(f"Title: {result['title']}")
        logger.info(f"Content length: {len(result['content'])} chars")
        logger.info(f"First 200 chars: {result['content'][:200]}...")
    else:
        logger.warning(f"⚠️  Jina scraping not available or failed")
    
    logger.info("\n" + "=" * 60)
    logger.info("Jina test complete (optional)")
    logger.info("=" * 60)


if __name__ == "__main__":
    print("\n🔬 Web Scraper Test Suite\n")
    
    # Always test BeautifulSoup
    test_beautifulsoup()
    
    # Optional: Test Jina
    print("\n\nWould you like to test Jina AI Reader? (y/n) ", end="")
    response = input().strip().lower()
    
    if response == 'y':
        test_jina()
    else:
        logger.info("Skipping Jina test")
    
    print("\n✅ All tests complete!\n")
