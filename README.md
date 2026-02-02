# RAG Multi-Source Document Assistant

This is a Retrieval-Augmented Generation (RAG) application built to parse, embed, and query multiple data sources including ZIP archives (PDFs, documents), TickTick tasks, and Raindrop bookmarks using LangChain, FAISS, and Chainlit.

## Project Structure

```
.
└── src/
    ├── config/         # Configuration files and environment variables
    ├── data_connector/ # API-based data source connectors (TickTick, Raindrop)
    ├── data_ingestion/ # Data loading and vectorization modules
    ├── retrieval/      # Retriever implementation and graph processing
    ├── scripts/        # Vectorization and utility pipelines
    └── application/    # Chainlit web application
```

## Prerequisites

- Docker
- Python 3.10+
- Poetry (Python package manager)
- Required API keys (see Configuration section)

## Configuration

1. Create a `secrets.env` file in `src/config/` with the following variables:
   ```env
   OPENAI_API_KEY=
   TICKTICK_API_KEY=
   RAINDROP_API_KEY=
   ```

2. Configure data sources in `src/config/config.json` to enable/disable specific connectors

## Running with Docker

### Using Docker (Recommended)


1. Make the entrypoint script executable:
   ```bash
   chmod +x docker/entrypoint.sh
   ```

2. Build the Docker image:
   ```bash
   docker build -t rag-app .
   ```

3. Run the container:
   ```bash
   docker run --env-file src/config/secrets.env -p 8000:8000 rag-app
   ```

4. Access the application at `http://localhost:8000`

### Troubleshooting Docker

If you encounter a permission error like this:
```bash
ERROR: permission denied while trying to connect to the Docker daemon socket
```

Fix it by either:
1. Adding your user to the docker group:
   ```bash
   sudo usermod -aG docker ${USER}
   newgrp docker
   ```
2. Or running Docker commands with sudo:
   ```bash
   sudo docker build -t rag-app .
   sudo docker run --env-file src/config/secrets.env -p 8000:8000 rag-app
   ```

### Local Development

1. Clone the repository:
   ```bash
   git clone https://github.com/yourusername/rag-salesforce-earnings.git
   cd rag-salesforce-earnings
   ```

2. Install dependencies:
   ```bash
   poetry install
   ```

3. Run the application:
   ```bash
   poetry run chainlit run src/application/app.py
   ```

## Usage

### Data Ingestion

The application supports multiple data sources:
- **ZIP Archives**: Any ZIP file containing PDFs or documents
- **TickTick**: Tasks, notes, and lists
- **Raindrop**: Bookmarks and collections

Run the vectorization pipeline:

```bash
cd src

# List all configured data sources
python scripts/run_vectorize_pipeline.py --list-sources

# Sync all enabled data sources
python scripts/run_vectorize_pipeline.py --source all

# Sync specific sources (use the name from config)
python scripts/run_vectorize_pipeline.py --source ticktick
python scripts/run_vectorize_pipeline.py --source raindrop
python scripts/run_vectorize_pipeline.py --source salesforce_transcripts

# Force full sync (re-fetch everything)
python scripts/run_vectorize_pipeline.py --source all --full-sync
```

#### Adding ZIP Sources

Edit `src/config/config.json` to add new ZIP sources:

```json
"zip_sources": [
  {
    "name": "my_documents",
    "enabled": true,
    "url": "https://example.com/documents.zip",
    "description": "My custom document collection"
  }
]
```

For detailed connector usage, see [CONNECTOR_USAGE.md](CONNECTOR_USAGE.md)

### Query Interface

1. Start the Chainlit application
2. Wait for the processing and vectorization to complete
3. Start querying the data using natural language

## Development Plan

See [DEVELOPMENT_PLAN.txt](DEVELOPMENT_PLAN.txt)
