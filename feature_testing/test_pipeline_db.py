"""Test pipeline database tracking."""

import sys
from pathlib import Path

project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root / 'src'))

from data_ingestion.pipeline_db import PipelineDB

def main():
    print("\nTesting Pipeline Database\n")
    
    # Initialize database
    db = PipelineDB("data/pipeline.db")
    
    # Example: Mark items as processed
    print("1. Marking items as scraped...")
    db.mark_scraped(
        item_id="test_123",
        source="raindrop",
        title="Test Article",
        url="https://example.com",
        doc_hash="abc123",
        file_path="data/raindrop/example.com/content.md"
    )
    print("   ✅ Item test_123 marked as scraped")
    
    # Check status
    print("\n2. Checking status...")
    print(f"   Is scraped: {db.is_scraped('test_123')}")
    print(f"   Is chunked: {db.is_chunked('test_123')}")
    
    # Mark chunked
    print("\n3. Marking as chunked...")
    db.mark_chunked("test_123", chunk_count=5)
    print(f"   Is chunked: {db.is_chunked('test_123')}")
    
    # Mark vectorized
    print("\n4. Marking as vectorized...")
    db.mark_vectorized("test_123", index_path="data/raindrop_faiss.index")
    print(f"   Is vectorized: {db.is_vectorized('test_123')}")
    
    # Get stats
    print("\n5. Statistics:")
    stats = db.get_stats("raindrop")
    for key, value in stats.items():
        print(f"   {key}: {value}")
    
    db.close()
    print("\n✅ Test complete!\n")

if __name__ == "__main__":
    main()
