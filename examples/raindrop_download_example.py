"""
Example: Download and save Raindrop bookmarks as markdown files.

This script shows how the connector automatically downloads and saves
markdown files to organized directories for easy review.
"""

import sys
from pathlib import Path

# Add src to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root / 'src'))

from data_connector.raindrop_connector import RaindropConnector
from data_connector.web_scraper import RaindropWebScraper, WebScraper


def main():
    """Download Raindrop bookmarks and save as markdown files."""
    
    print("\n📥 Downloading Raindrop bookmarks...\n")
    
    # Step 1: Initialize connectors
    raindrop = RaindropConnector()
    scraper = WebScraper(
        use_cache=True,  # Prevent re-scraping (default)
        rate_limit_delay=1.0  # Be nice to servers
    )
    
    # Step 2: Create combined scraper
    # Files are saved automatically by default!
    raindrop_scraper = RaindropWebScraper(
        raindrop_connector=raindrop,
        scraper=scraper,
        scrape_enabled=True,  # Enable scraping (default)
        save_files=True,  # Save markdown files (default)
        output_dir="data/raindrop"  # Where to save (default)
    )
    
    print(f"📁 Files will be saved to: {raindrop_scraper.output_dir.absolute()}\n")
    
    # Step 3: Sync and download
    # This will:
    # - Fetch bookmarks from Raindrop
    # - Scrape each URL (skip if already cached)
    # - Save markdown + metadata to organized directories
    # - Return documents for RAG
    documents = raindrop_scraper.sync(incremental=True)
    
    print(f"\n✅ Downloaded {len(documents)} new documents\n")
    
    # Step 4: Review saved files
    print("=" * 80)
    raindrop_scraper.print_saved_files()
    
    # Step 5: See all saved content
    print("All content saved so far:")
    raindrop_scraper.print_all_saved_content(limit=5)
    
    # Step 6: Access saved files programmatically
    print("\n💡 You can now review the markdown files:")
    for file_path in raindrop_scraper.list_saved_files():
        print(f"   - {file_path}")
    
    print("\n✨ Done! All files are ready for review.\n")


if __name__ == "__main__":
    main()
