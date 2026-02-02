"""Step 3: Create embeddings and store in vector database."""

import logging
from typing import List

from config import settings
from data_ingestion.chunks_schema import Chunk
from data_ingestion.vector_handlers import AzureSearchAdapter, FAISSAdapter

logger = logging.getLogger(__name__)


def run_vectorization(chunks: List[Chunk], index_path: str) -> str:
    """
    Create embeddings and store chunks in vector database.
    
    This step ONLY vectorizes and stores. It does NOT:
    - Connect to data sources
    - Chunk documents
    
    Args:
        chunks: List of Chunk objects to vectorize
        index_path: Path to save the vector index
        
    Returns:
        Path to the saved index
    """
    logger.info(f"Vectorizing {len(chunks)} chunks")
    
    # Initialize vector store based on config
    if settings.VECTOR_STORE == "FAISS":
        vector_store = FAISSAdapter()
    elif settings.VECTOR_STORE == "AZURE_SEARCH":
        vector_store = AzureSearchAdapter()
    else:
        raise ValueError(f"Unsupported vector store: {settings.VECTOR_STORE}")
    
    # Add chunks to vector store (creates embeddings internally)
    vector_store.add_documents(chunks)
    
    # Save the index
    vector_store.save(index_path)
    
    logger.info(f"Saved vector index to {index_path}")
    return index_path
