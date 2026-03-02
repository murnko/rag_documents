"""Step 1: Connect to data sources and fetch new documents."""

import json
import logging
from pathlib import Path
from typing import List

from langchain_core.documents import Document

from config import settings
from data_connector.raindrop_connector import RaindropConnector
from data_connector.ticktick_connector import TickTickConnector
from data_connector.zip_connector import ZipConnector
from data_connector.web_scraper import RaindropWebScraper, WebScraper
from data_ingestion.pipeline_db import PipelineDB

logger = logging.getLogger(__name__)


def load_scraped_documents(source: str, db: PipelineDB) -> List[Document]:
    """
    Load already scraped documents from saved files using database.
    
    Args:
        source: Data source name
        db: Pipeline database instance
        
    Returns:
        List of Document objects from saved files
    """
    documents = []
    
    # Get items that are scraped but not yet chunked
    unprocessed = db.get_unprocessed(source, stage='chunked')
    logger.info(f"Found {len(unprocessed)} scraped items waiting for chunking")
    
    for item in unprocessed:
        try:
            file_path = Path(item.scraped_file_path)
            if not file_path.exists():
                logger.warning(f"File not found: {file_path}")
                continue
            
            # Load markdown content
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Load metadata from json
            metadata_file = file_path.parent / "metadata.json"
            if metadata_file.exists():
                with open(metadata_file, 'r') as f:
                    metadata = json.load(f)
                
                # Add required chunking fields
                metadata['source_doc'] = item.title
                metadata['source_path'] = item.url or str(file_path)
                metadata['doc_hash'] = item.doc_hash
                metadata['source_sanitized'] = file_path.parent.name
                metadata['num_pages'] = 1
                metadata['bookmark_id'] = item.item_id
            else:
                # Minimal metadata if json not found
                metadata = {
                    'source': source,
                    'bookmark_id': item.item_id,
                    'title': item.title,
                    'url': item.url,
                    'source_doc': item.title,
                    'source_path': item.url or str(file_path),
                    'doc_hash': item.doc_hash,
                    'source_sanitized': file_path.parent.name,
                    'num_pages': 1
                }
            
            doc = Document(page_content=content, metadata=metadata)
            documents.append(doc)
            
        except Exception as e:
            logger.error(f"Failed to load {item.item_id}: {e}")
            continue
    
    logger.info(f"Loaded {len(documents)} documents from saved files")
    return documents


def run_connector(
    source: str,
    incremental: bool = True,
    zip_url: str = None,
    use_db: bool = True,
) -> List[Document]:
    """
    Connect to a data source and fetch documents.
    Checks database for already scraped items and loads from files.
    
    This step ONLY connects and verifies what's new. It does NOT:
    - Chunk documents
    - Create embeddings
    - Store in vector database
    
    Args:
        source: Data source name ('ticktick', 'raindrop', or ZIP source name)
        incremental: If True, only fetch new/updated items
        zip_url: URL for ZIP source (only used for ZIP sources)
        use_db: If True, load already scraped items from database
        
    Returns:
        List of Document objects ready for processing
    """
    logger.info(f"Connecting to {source} (incremental={incremental}, use_db={use_db})")
    
    documents = []
    
    # Initialize database if enabled
    saved_docs = []
    if use_db:
        db = PipelineDB()
        
        # First, load any previously scraped but unprocessed documents
        saved_docs = load_scraped_documents(source, db)
        if saved_docs:
            logger.info(f"Loaded {len(saved_docs)} unprocessed documents from database")
            documents.extend(saved_docs)
    else:
        db = None
    
    # Fetch new documents from source
    new_documents = []
    
    if source.lower() == "ticktick":
        connector = TickTickConnector()
        new_documents = connector.sync(incremental=incremental)
        
    elif source.lower() == "raindrop":
        # Check if web scraping is enabled for Raindrop
        raindrop_config = settings.DATA_SOURCES.get("raindrop", {})
        web_scraping_config = raindrop_config.get("web_scraping", {})
        scrape_enabled = web_scraping_config.get("enabled", False)
        
        raindrop_connector = RaindropConnector()
        
        if scrape_enabled:
            logger.info("Web scraping enabled for Raindrop bookmarks")
            
            # Initialize web scraper with config
            scraper = WebScraper(
                method=web_scraping_config.get("method", "beautifulsoup"),
                jina_api_key=settings.JINA_API_KEY,
                rate_limit_delay=web_scraping_config.get("rate_limit_delay", 0.5),
                timeout=web_scraping_config.get("timeout", 30)
            )
            
            # Use combined scraper
            combined_scraper = RaindropWebScraper(
                raindrop_connector=raindrop_connector,
                scraper=scraper,
                scrape_enabled=True
            )
            new_documents = combined_scraper.sync(incremental=incremental)
            
            # Track newly scraped items in database
            if use_db and db and combined_scraper.saved_files:
                for file_path in combined_scraper.saved_files:
                    metadata_file = file_path.parent / "metadata.json"
                    if metadata_file.exists():
                        with open(metadata_file, 'r') as f:
                            metadata = json.load(f)
                            db.mark_scraped(
                                item_id=metadata.get('bookmark_id'),
                                source='raindrop',
                                title=metadata.get('title'),
                                url=metadata.get('url'),
                                doc_hash=str(hash(file_path.read_text())),
                                file_path=str(file_path)
                            )
        else:
            logger.info("Web scraping disabled - using Raindrop metadata only")
            new_documents = raindrop_connector.sync(incremental=incremental)
    else:
        # Assume it's a ZIP source
        if zip_url is None:
            raise ValueError(f"ZIP URL required for source: {source}")
        connector = ZipConnector(source_name=source, zip_url=zip_url)
        new_documents = connector.sync(incremental=incremental)
    
    documents.extend(new_documents)
    logger.info(f"Total {len(documents)} documents ready ({len(saved_docs) if use_db and db else 0} from DB, {len(new_documents)} newly fetched)")
    
    if use_db and db:
        db.close()
    
    return documents
