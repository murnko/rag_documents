"""Step 1: Connect to data sources and fetch new documents."""

import logging
from typing import List

from langchain_core.documents import Document

from data_connector.raindrop_connector import RaindropConnector
from data_connector.ticktick_connector import TickTickConnector
from data_connector.zip_connector import ZipConnector

logger = logging.getLogger(__name__)


def run_connector(
    source: str,
    incremental: bool = True,
    zip_url: str = None,
) -> List[Document]:
    """
    Connect to a data source and fetch documents.
    
    This step ONLY connects and verifies what's new. It does NOT:
    - Chunk documents
    - Create embeddings
    - Store in vector database
    
    Args:
        source: Data source name ('ticktick', 'raindrop', or ZIP source name)
        incremental: If True, only fetch new/updated items
        zip_url: URL for ZIP source (only used for ZIP sources)
        
    Returns:
        List of Document objects ready for processing
    """
    logger.info(f"Connecting to {source} (incremental={incremental})")
    
    # Initialize the appropriate connector
    if source.lower() == "ticktick":
        connector = TickTickConnector()
    elif source.lower() == "raindrop":
        connector = RaindropConnector()
    else:
        # Assume it's a ZIP source
        if zip_url is None:
            raise ValueError(f"ZIP URL required for source: {source}")
        connector = ZipConnector(source_name=source, zip_url=zip_url)
    
    # Fetch documents (connector verifies what's new internally)
    documents = connector.sync(incremental=incremental)
    
    logger.info(f"Fetched {len(documents)} documents from {source}")
    return documents
