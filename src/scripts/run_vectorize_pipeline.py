import argparse
import logging

from config import settings
from scripts.steps.connector_step import run_connector
from scripts.steps.chunking_step import run_chunking
from scripts.steps.vectorization_step import run_vectorization

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


def main():
    parser = argparse.ArgumentParser(
        description="Run the vectorization pipeline for various data sources"
    )
    parser.add_argument(
        "--source",
        type=str,
        help="Data source to process (e.g., 'ticktick', 'raindrop', ZIP source name, or 'all')"
    )
    parser.add_argument(
        "--incremental",
        action="store_true",
        default=True,
        help="Only sync new/updated items (default: True)"
    )
    parser.add_argument(
        "--full-sync",
        action="store_true",
        help="Force full sync (overrides --incremental)"
    )
    parser.add_argument(
        "--list-sources",
        action="store_true",
        help="List all configured data sources"
    )
    
    args = parser.parse_args()
    
    # List sources if requested
    if args.list_sources:
        logger.info("Configured data sources:")
        
        # List ZIP sources
        for zip_source in settings.ZIP_SOURCES:
            if zip_source.get("enabled", True):
                logger.info(f"  - {zip_source['name']} (ZIP): {zip_source.get('description', 'No description')}")
        
        # List API sources
        for source_name, source_config in settings.DATA_SOURCES.items():
            if source_config.get("enabled", True):
                logger.info(f"  - {source_name} ({source_config.get('type', 'API')})")
        
        return
    
    # Determine if incremental sync
    incremental = not args.full_sync
    
    # Collect all enabled sources
    all_zip_sources = [
        zs["name"] for zs in settings.ZIP_SOURCES 
        if zs.get("enabled", True)
    ]
    all_api_sources = [
        name for name, config in settings.DATA_SOURCES.items() 
        if config.get("enabled", True)
    ]
    all_sources = all_zip_sources + all_api_sources
    
    # Determine which sources to process
    if args.source is None or args.source.lower() == "all":
        sources_to_process = all_sources
    else:
        # Check if it's a valid source
        if args.source not in all_sources:
            logger.error(f"Unknown source: {args.source}")
            logger.info(f"Available sources: {', '.join(all_sources)}")
            logger.info("Use --list-sources to see all configured sources")
            return
        sources_to_process = [args.source]
    
    logger.info(f"Processing sources: {', '.join(sources_to_process)}")
    
    # Process each source through the 3-step pipeline
    for source in sources_to_process:
        try:
            # Determine index path
            index_path = f"{settings.DATA_DIR}{source}_faiss.index"
            
            # Check if it's a ZIP source
            zip_source = next(
                (zs for zs in settings.ZIP_SOURCES if zs["name"] == source),
                None
            )
            
            logger.info(f"=== Processing {source} ===")
            
            # STEP 1: Connect and fetch documents
            if zip_source:
                logger.info(f"Step 1/3: Connecting to ZIP source")
                documents = run_connector(
                    source=source,
                    incremental=incremental,
                    zip_url=zip_source["url"]
                )
            elif source in settings.DATA_SOURCES:
                logger.info(f"Step 1/3: Connecting to API source")
                documents = run_connector(source, incremental=incremental)
            else:
                logger.warning(f"Source not found in configuration: {source}")
                continue
            
            if not documents:
                logger.warning(f"No documents fetched from {source}, skipping")
                continue
            
            # STEP 2: Chunk documents
            logger.info(f"Step 2/3: Chunking documents")
            chunks = run_chunking(documents)
            
            if not chunks:
                logger.warning(f"No chunks created from {source}, skipping")
                continue
            
            # STEP 3: Vectorize and store
            logger.info(f"Step 3/3: Vectorizing and storing")
            run_vectorization(chunks, index_path)
            
            logger.info(f"✓ Successfully processed {source}")
                
        except Exception as e:
            logger.error(f"Error processing {source}: {e}", exc_info=True)
            continue
    
    logger.info("Pipeline completed successfully.")


if __name__ == "__main__":
    main()
