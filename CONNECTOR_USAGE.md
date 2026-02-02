# TickTick and Raindrop Connectors Usage Guide

This guide explains how to use the new TickTick and Raindrop.io connectors to ingest data into your RAG system.

## Setup

### 1. Install Dependencies

Ensure all required dependencies are installed:

```bash
poetry install
# or
pip install -r requirements.txt
```

### 2. Configure API Credentials

Add your API credentials to `src/config/secrets.env`:

```env
OPENAI_API_KEY=your_openai_key_here
TICKTICK_API_KEY=your_ticktick_key_here
RAINDROP_API_KEY=your_raindrop_key_here
```

#### Getting TickTick API Key

1. Visit [TickTick Developer Portal](https://developer.ticktick.com/)
2. Create an application
3. Generate an OAuth token or API key
4. Add it to your `secrets.env` file

#### Getting Raindrop API Key

1. Visit [Raindrop.io Settings > Integrations](https://app.raindrop.io/settings/integrations)
2. Click "Create new app" or use test token
3. Copy the access token
4. Add it to your `secrets.env` file

### 3. Configure Data Sources

Edit `src/config/config.json` to enable/disable data sources:

```json
{
  "data_sources": {
    "salesforce": {
      "enabled": true,
      "type": "zip"
    },
    "ticktick": {
      "enabled": true,
      "type": "api",
      "sync_interval_hours": 24
    },
    "raindrop": {
      "enabled": true,
      "type": "api",
      "sync_interval_hours": 24
    }
  }
}
```

## Usage

### Running the Vectorization Pipeline

#### Sync All Enabled Data Sources

```bash
cd src
python scripts/run_vectorize_pipeline.py --source all
```

#### Sync Specific Data Source

```bash
# Sync only TickTick tasks
python scripts/run_vectorize_pipeline.py --source ticktick

# Sync only Raindrop bookmarks
python scripts/run_vectorize_pipeline.py --source raindrop

# Sync only Salesforce transcripts
python scripts/run_vectorize_pipeline.py --source salesforce
```

#### Full Sync vs Incremental Sync

By default, the pipeline performs **incremental sync** (only fetches new/updated items since last sync):

```bash
# Incremental sync (default)
python scripts/run_vectorize_pipeline.py --source ticktick

# Force full sync (re-fetch everything)
python scripts/run_vectorize_pipeline.py --source ticktick --full-sync
```

### Using Connectors Programmatically

You can also use the connectors directly in your Python code:

#### TickTick Connector Example

```python
from data_connector.ticktick_connector import TickTickConnector
from data_ingestion.docs_loader import DocsLoader
from data_ingestion.document_chunker import DocSplitter
from data_ingestion.vector_handlers import FAISSAdapter

# Initialize components
connector = TickTickConnector()
text_splitter = DocSplitter()
vector_store = FAISSAdapter()
docs_loader = DocsLoader(text_splitter=text_splitter, vector_store=vector_store)

# Load and process TickTick tasks
docs_loader.load_from_connector(
    connector=connector,
    index_path="data/ticktick_faiss.index",
    incremental=True
)
```

#### Raindrop Connector Example

```python
from data_connector.raindrop_connector import RaindropConnector
from data_ingestion.docs_loader import DocsLoader
from data_ingestion.document_chunker import DocSplitter
from data_ingestion.vector_handlers import FAISSAdapter

# Initialize components
connector = RaindropConnector()
text_splitter = DocSplitter()
vector_store = FAISSAdapter()
docs_loader = DocsLoader(text_splitter=text_splitter, vector_store=vector_store)

# Load and process Raindrop bookmarks
docs_loader.load_from_connector(
    connector=connector,
    index_path="data/raindrop_faiss.index",
    incremental=True
)
```

## Data Ingested

### TickTick

The TickTick connector fetches:
- **Tasks**: Title, description/content, status, priority
- **Lists/Projects**: Task list names
- **Metadata**: Created date, modified date, due date, tags

Each task is converted into a document with structured content and metadata for RAG retrieval.

### Raindrop

The Raindrop connector fetches:
- **Bookmarks**: Title, URL
- **Collections**: Collection names
- **Metadata**: Created date, last update date, domain, tags

Each bookmark is converted into a document with the URL, title, and any associated notes.

## Incremental Sync

Both connectors support incremental sync to avoid re-processing unchanged data:

1. **State Files**: Each connector maintains a state file in `data/connector_state/`
   - `ticktick_state.json`
   - `raindrop_state.json`

2. **Last Sync Timestamp**: The timestamp of the last successful sync is stored

3. **Filtering**: On incremental sync, only items modified after the last sync are fetched

4. **Manual Reset**: Delete the state file to force a full re-sync:
   ```bash
   rm data/connector_state/ticktick_state.json
   rm data/connector_state/raindrop_state.json
   ```

## Testing

Run the test suite to verify the connectors:

```bash
# Run all tests
python -m pytest tests/

# Run specific connector tests
python -m pytest tests/test_ticktick_connector.py
python -m pytest tests/test_raindrop_connector.py

# Run integration tests
python -m pytest tests/test_connectors_integration.py
```

Or using unittest:

```bash
python -m unittest tests.test_ticktick_connector
python -m unittest tests.test_raindrop_connector
python -m unittest tests.test_connectors_integration
```

## Troubleshooting

### Authentication Errors

If you see authentication errors:
1. Verify your API keys are correct in `secrets.env`
2. Check that the keys have not expired
3. For TickTick, ensure your OAuth token has the required scopes
4. For Raindrop, regenerate your test token if needed

### No Data Fetched

If no data is returned:
1. Verify you have tasks/bookmarks in your account
2. Check the API rate limits
3. Try a full sync with `--full-sync`
4. Check the logs for any error messages

### State File Issues

If you encounter state-related issues:
1. Delete the state file: `rm data/connector_state/<connector>_state.json`
2. Run a full sync with `--full-sync`

## Architecture

The connector system uses a modular architecture:

```
BaseConnector (Abstract)
├── TickTickConnector
└── RaindropConnector

DocsLoader
├── load_and_embed_zip() - For file-based sources
└── load_from_connector() - For API-based connectors
```

Each connector:
1. Fetches data from the API
2. Transforms data into LangChain Document objects
3. Maintains sync state for incremental updates
4. Provides metadata for enhanced retrieval

## Adding New Connectors

To add a new connector:

1. Create a new class inheriting from `BaseConnector`
2. Implement `fetch_data()` and `transform_to_documents()` methods
3. Add configuration to `config.json`
4. Add API key to `secrets.env`
5. Update `connector_step.py` to include the new connector
6. Add tests

See `base_connector.py` for the interface definition.
