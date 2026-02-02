# ZIP Sources Configuration Guide

## Overview

The RAG system supports ingesting documents from ZIP archives. You can configure multiple ZIP sources, each pointing to a different ZIP file URL containing PDFs or other documents.

## Configuration

### Adding a ZIP Source

Edit `src/config/config.json` and add entries to the `zip_sources` array:

```json
{
  "zip_sources": [
    {
      "name": "salesforce_transcripts",
      "enabled": true,
      "url": "https://example.com/salesforce_transcripts.zip",
      "description": "Salesforce earnings call transcripts"
    },
    {
      "name": "company_docs",
      "enabled": true,
      "url": "https://example.com/company_documents.zip",
      "description": "Internal company documentation"
    },
    {
      "name": "research_papers",
      "enabled": false,
      "url": "https://example.com/research.zip",
      "description": "Academic research papers"
    }
  ]
}
```

### Configuration Fields

- **`name`** (required): Unique identifier for this ZIP source. Use lowercase with underscores (e.g., `my_documents`).
- **`enabled`** (required): Set to `true` to include in syncs, `false` to disable.
- **`url`** (required): Direct URL to download the ZIP file.
- **`description`** (optional): Human-readable description of the source.

## Supported File Types

Currently, the ZIP connector supports:
- **PDF files** (.pdf)

PDFs are automatically:
- Converted to markdown format
- Processed for text extraction
- Have images extracted (if enabled)

## Usage

### List All Sources

```bash
python scripts/run_vectorize_pipeline.py --list-sources
```

Output:
```
Configured data sources:
  - salesforce_transcripts (ZIP): Salesforce earnings call transcripts
  - company_docs (ZIP): Internal company documentation
  - ticktick (API)
  - raindrop (API)
```

### Sync a Specific ZIP Source

```bash
# Sync by source name
python scripts/run_vectorize_pipeline.py --source salesforce_transcripts

# Incremental sync (default - only new/changed files)
python scripts/run_vectorize_pipeline.py --source company_docs

# Full sync (re-process all files)
python scripts/run_vectorize_pipeline.py --source company_docs --full-sync
```

### Sync All Sources

```bash
# Sync all enabled sources (ZIP + API)
python scripts/run_vectorize_pipeline.py --source all
```

## How It Works

### 1. Download & Cache

The ZIP file is downloaded from the configured URL and cached locally in `data/zip_cache/`:

```
data/zip_cache/
  ├── salesforce_transcripts_a1b2c3d4.zip
  └── company_docs_e5f6g7h8.zip
```

The cache file name includes a hash of the URL to avoid conflicts.

### 2. Incremental Processing

The connector tracks processed files using SHA-256 hashes stored in state files:

```
data/connector_state/
  ├── salesforce_transcripts_state.json
  └── company_docs_state.json
```

State file example:
```json
{
  "last_sync_timestamp": "2024-01-15T10:30:00",
  "cached_zip_url": "https://example.com/docs.zip",
  "processed_file_hashes": {
    "document1.pdf": "abc123...",
    "document2.pdf": "def456..."
  }
}
```

### 3. Document Processing

For each file in the ZIP:
1. Extract and compute hash
2. Check if file has changed (incremental mode)
3. Load document using appropriate loader (e.g., EnhancedPDFLoader)
4. Convert to markdown (for PDFs)
5. Add metadata (source, filename, hash, etc.)
6. Chunk and embed the document
7. Store in vector database

### 4. Vector Storage

Each ZIP source creates its own FAISS index:

```
data/
  ├── salesforce_transcripts_faiss.index
  ├── company_docs_faiss.index
  ├── ticktick_faiss.index
  └── raindrop_faiss.index
```

## Document Metadata

Each document extracted from a ZIP includes metadata:

```python
{
  "source": "salesforce_transcripts",          # ZIP source name
  "source_path": "transcripts/Q1_2024.pdf",   # Path within ZIP
  "source_doc": "Q1_2024.pdf",                # Filename
  "source_sanitized": "Q1_2024.pdf",          # Sanitized filename
  "doc_hash": "abc123...",                    # SHA-256 hash
  "file_size": 1234567,                       # File size in bytes
  "num_pages": 45,                            # Number of pages (PDFs)
  "converted_to": "markdown"                  # Conversion format
}
```

## Examples

### Example 1: Company Documentation

```json
{
  "name": "company_policies",
  "enabled": true,
  "url": "https://intranet.company.com/policies.zip",
  "description": "Company policy documents and handbooks"
}
```

Usage:
```bash
python scripts/run_vectorize_pipeline.py --source company_policies
```

### Example 2: Research Papers

```json
{
  "name": "ai_research",
  "enabled": true,
  "url": "https://research.university.edu/ai_papers_2024.zip",
  "description": "AI research papers from 2024"
}
```

Usage:
```bash
python scripts/run_vectorize_pipeline.py --source ai_research
```

### Example 3: Multiple Sources

Process multiple ZIP sources in one command:

```bash
# Add multiple sources to config.json, then:
python scripts/run_vectorize_pipeline.py --source all
```

## Programmatic Usage

You can also use the ZipConnector directly in Python:

```python
from data_connector import ZipConnector
from data_ingestion.docs_loader import DocsLoader
from data_ingestion.document_chunker import DocSplitter
from data_ingestion.vector_handlers import FAISSAdapter

# Create connector
connector = ZipConnector(
    source_name="my_documents",
    zip_url="https://example.com/docs.zip"
)

# Setup processing pipeline
text_splitter = DocSplitter()
vector_store = FAISSAdapter()
docs_loader = DocsLoader(text_splitter=text_splitter, vector_store=vector_store)

# Process documents
docs_loader.load_from_connector(
    connector=connector,
    index_path="data/my_documents_faiss.index",
    incremental=True
)
```

## Best Practices

### 1. Use Descriptive Names
```json
// Good
{"name": "salesforce_earnings_calls", ...}
{"name": "technical_documentation", ...}

// Bad
{"name": "docs", ...}
{"name": "zip1", ...}
```

### 2. Add Descriptions
```json
{
  "name": "legal_contracts",
  "description": "Client contracts and legal agreements (2020-2024)"
}
```

### 3. Regular Incremental Syncs

Schedule regular incremental syncs to keep data fresh:
```bash
# Cron job (daily at 2 AM)
0 2 * * * cd /path/to/project/src && python scripts/run_vectorize_pipeline.py --source all
```

### 4. Periodic Full Syncs

Occasionally run full syncs to ensure consistency:
```bash
# Monthly full sync
python scripts/run_vectorize_pipeline.py --source all --full-sync
```

## Troubleshooting

### Problem: ZIP File Won't Download

**Symptoms**: Download fails or times out

**Solutions**:
1. Check the URL is accessible
2. Verify network connectivity
3. Check if the ZIP file requires authentication
4. Increase timeout in `zip_connector.py` if needed

### Problem: No Files Processed

**Symptoms**: "Found 0 files to process from ZIP"

**Solutions**:
1. Verify ZIP contains supported file types (.pdf)
2. Check ZIP isn't corrupted
3. Ensure files aren't in hidden directories (__MACOSX, .DS_Store)
4. Look for error messages in logs

### Problem: Files Not Updating

**Symptoms**: Changes in ZIP not reflected after sync

**Solutions**:
1. Run with `--full-sync` flag
2. Delete the state file: `rm data/connector_state/<source>_state.json`
3. Delete the cache: `rm data/zip_cache/<source>_*.zip`

### Problem: Duplicate Documents

**Symptoms**: Same document appears multiple times

**Solutions**:
1. Check if multiple ZIP sources have overlapping files
2. Use unique source names for different content
3. Run full sync with `--full-sync` to rebuild index

## Advanced Configuration

### Custom File Types

To add support for more file types, edit `data_connector/zip_connector.py`:

```python
self.extension_loaders = {
    "pdf": (EnhancedPDFLoader, {"convert_to_md": True}),
    "txt": (TextLoader, {}),  # Add text files
    "docx": (DocxLoader, {}),  # Add Word documents
}
```

### Custom Cache Location

Override cache directory when creating connector:

```python
connector = ZipConnector(
    source_name="my_docs",
    zip_url="https://example.com/docs.zip",
    cache_dir="/mnt/large_drive/zip_cache"
)
```

## Migration from Old System

If you were using the old Salesforce-specific approach:

**Old approach:**
```bash
python scripts/run_vectorize_pipeline.py --source salesforce
```

**New approach:**
```bash
python scripts/run_vectorize_pipeline.py --source salesforce_transcripts
```

The functionality is the same, just with a more flexible configuration system.

---

**Questions?** See [CONNECTOR_USAGE.md](CONNECTOR_USAGE.md) for more connector documentation.
