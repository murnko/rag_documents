"""Step 2: Chunk documents into smaller pieces for embedding."""

import logging
from typing import List

from langchain_core.documents import Document

from config import settings
from data_ingestion.document_chunker import DocSplitter
from data_ingestion.chunks_schema import Chunk, ChunkMetadata
from data_ingestion.pipeline_db import PipelineDB

logger = logging.getLogger(__name__)


def run_chunking(documents: List[Document], use_db: bool = True) -> List[Chunk]:
    """
    Chunk documents into smaller pieces.
    
    This step ONLY chunks documents. It does NOT:
    - Connect to data sources
    - Create embeddings
    - Store in vector database
    
    Args:
        documents: List of Document objects to chunk
        
    Returns:
        List of Chunk objects ready for vectorization
    """
    logger.info(f"Chunking {len(documents)} documents")
    
    # Initialize database
    db = PipelineDB() if use_db else None
    
    # Initialize text splitter
    text_splitter = DocSplitter()
    
    all_chunks = []
    doc_chunk_counts = {}  # Track chunk count per document
    all_metadata = [
        "source_doc",
        "source_path",
        "doc_hash",
        "source_sanitized",
        "num_pages",
        "source",
        "task_id",
        "list_name",
        "bookmark_id",
        "url",
        "collection",
    ]
    
    for doc in documents:
        try:
            logger.debug(f"Processing document: {doc.metadata.get('source', 'unknown')}")
            
            # Split document into chunks
            chunk_texts = text_splitter.split_text(doc.page_content)
            
            # Create chunk objects with metadata
            for idx, chunk_text in enumerate(chunk_texts):
                # Create chunk ID
                doc_id = doc.metadata.get("source_sanitized") or doc.metadata.get("task_id") or doc.metadata.get("bookmark_id") or "unknown"
                chunk_id = f"{doc_id}/{idx}"
                
                # Extract relevant metadata
                metadata = {
                    "source_chunk": chunk_id,
                    **{k: doc.metadata.get(k) for k in all_metadata if k in doc.metadata}
                }
                
                chunk_obj = Chunk(
                    page_content=chunk_text,
                    metadata=ChunkMetadata(**metadata),
                )
                all_chunks.append(chunk_obj)
                
                # Track chunk count
                item_id = doc.metadata.get('bookmark_id') or doc.metadata.get('task_id')
                if item_id:
                    doc_chunk_counts[item_id] = doc_chunk_counts.get(item_id, 0) + 1
            
            # Mark as chunked in DB
            if use_db and db:
                item_id = doc.metadata.get('bookmark_id') or doc.metadata.get('task_id')
                if item_id:
                    db.mark_chunked(item_id, doc_chunk_counts.get(item_id, 0))
                
        except Exception as e:
            logger.error(f"Failed to chunk document: {e}", exc_info=True)
            continue
    
    logger.info(f"Created {len(all_chunks)} chunks from {len(documents)} documents")
    
    if use_db and db:
        db.close()
    
    return all_chunks
