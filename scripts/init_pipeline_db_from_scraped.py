"""Initialize pipeline database from existing scraped files."""

import json
import sys
from pathlib import Path

project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root / 'src'))

from data_ingestion.pipeline_db import PipelineDB


def main():
    print("\nInitializing Pipeline Database from Scraped Files\n")
    
    # Initialize database
    db = PipelineDB("data/pipeline.db")
    print(f"✅ Database initialized: data/pipeline.db\n")
    
    # Find all scraped directories
    raindrop_dir = Path("data/raindrop")
    if not raindrop_dir.exists():
        print("❌ No scraped data found in data/raindrop/")
        return
    
    scraped_dirs = [d for d in raindrop_dir.iterdir() if d.is_dir()]
    print(f"Found {len(scraped_dirs)} scraped items\n")
    
    # Process each scraped item
    added = 0
    for item_dir in scraped_dirs:
        metadata_file = item_dir / "metadata.json"
        content_file = item_dir / "content.md"
        
        if not metadata_file.exists() or not content_file.exists():
            print(f"⚠️  Skipping {item_dir.name} - missing files")
            continue
        
        # Read metadata
        with open(metadata_file, 'r') as f:
            metadata = json.load(f)
        
        # Extract info
        bookmark_id = metadata.get('bookmark_id', item_dir.name)
        title = metadata.get('title', 'Untitled')
        url = metadata.get('url', '')
        
        # Calculate doc hash from content
        with open(content_file, 'r', encoding='utf-8') as f:
            content = f.read()
            doc_hash = str(hash(content))
        
        # Add to database
        db.mark_scraped(
            item_id=bookmark_id,
            source='raindrop',
            title=title,
            url=url,
            doc_hash=doc_hash,
            file_path=str(content_file)
        )
        
        added += 1
        print(f"✅ Added: {title[:50]}...")
    
    print(f"\n{'='*60}")
    print(f"Added {added} items to database")
    
    # Show stats
    stats = db.get_stats('raindrop')
    print(f"\nStatistics:")
    print(f"  Total: {stats['total']}")
    print(f"  Scraped: {stats['scraped']}")
    print(f"  Chunked: {stats['chunked']}")
    print(f"  Vectorized: {stats['vectorized']}")
    print(f"{'='*60}\n")
    
    db.close()


if __name__ == "__main__":
    main()
