# Pipeline with Database Integration

## How It Works

The pipeline now tracks processing state in SQLite database (`data/pipeline.db`).

### Pipeline Flow

1. **Connector Step** (`use_db=True`)
   - Checks DB for scraped but unprocessed items
   - Loads from saved markdown files
   - Fetches new items from API
   - Marks newly scraped items in DB

2. **Chunking Step** (`use_db=True`)
   - Chunks documents
   - Marks each item as chunked in DB with chunk count

3. **Vectorization Step** (`use_db=True`)
   - Creates embeddings
   - Stores in FAISS
   - Marks items as vectorized with index path

### Initialize Database

Populate DB from existing scraped files:
```bash
python3 scripts/init_pipeline_db_from_scraped.py
```

### Run Pipeline

```bash
python3 src/scripts/run_vectorize_pipeline.py --source raindrop
```

### What Happens

**First Run (with existing scraped files in DB):**
- Loads 50 already-scraped docs from DB/files
- Skips scraping (already done)
- Chunks them → marks in DB
- Vectorizes → marks in DB

**Second Run:**
- Finds 0 unprocessed (all complete)
- Fetches new bookmarks from API
- Scrapes new URLs
- Processes through pipeline

### Check Status

```python
from data_ingestion.pipeline_db import PipelineDB

db = PipelineDB()
stats = db.get_stats('raindrop')
print(stats)
# {'total': 50, 'scraped': 50, 'chunked': 50, 'vectorized': 50}
```

### Benefits

✅ Resume from any stage
✅ No re-scraping needed
✅ Track what's processed
✅ Persists across runs
