"""Generic ZIP file connector for downloading and processing ZIP archives."""

import hashlib
import logging
import os
import tempfile
import zipfile
from pathlib import Path
from typing import Dict, List, Optional

import requests
from langchain_core.documents import Document
from pathvalidate import sanitize_filename

from config import settings
from data_connector.base_connector import BaseConnector
from data_ingestion.loaders import EnhancedPDFLoader

logger = logging.getLogger(__name__)


class ZipConnector(BaseConnector):
    """
    Connector for ZIP file sources.
    
    Downloads and processes ZIP archives containing documents (PDFs, etc.).
    Supports incremental updates by tracking file hashes.
    """

    def __init__(
        self,
        source_name: str,
        zip_url: str,
        state_dir: str = "data/connector_state",
        cache_dir: str = "data/zip_cache"
    ):
        """
        Initialize ZIP connector.
        
        Args:
            source_name: Name of this ZIP source (used for state file)
            zip_url: URL to download the ZIP file from
            state_dir: Directory to store connector state
            cache_dir: Directory to cache downloaded ZIP files
        """
        # Override connector name before calling super
        self._connector_name_override = source_name.lower().replace(" ", "_")
        super().__init__(state_dir=state_dir)
        
        self.source_name = source_name
        self.zip_url = zip_url
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        
        # Determine cache file path
        url_hash = hashlib.md5(zip_url.encode()).hexdigest()[:8]
        safe_name = sanitize_filename(source_name.replace(" ", "_"))
        self.zip_cache_path = self.cache_dir / f"{safe_name}_{url_hash}.zip"
        
        # Supported file loaders
        self.extension_loaders = {
            "pdf": (
                EnhancedPDFLoader,
                {"convert_to_md": True, "extract_images": True},
            ),
        }

    @property
    def connector_name(self):
        """Override connector_name property."""
        return self._connector_name_override

    def fetch_data(self, incremental: bool = True) -> List[Dict]:
        """
        Download ZIP file and extract document metadata.
        
        Args:
            incremental: If True, only process files with changed hashes
            
        Returns:
            List of file metadata dictionaries
        """
        # Download ZIP if needed
        self._download_zip()
        
        # Extract file list with metadata
        files_metadata = []
        
        try:
            with zipfile.ZipFile(self.zip_cache_path, 'r') as archive:
                for file_info in archive.infolist():
                    if file_info.is_dir():
                        continue
                    
                    # Skip system files
                    if "__MACOSX" in file_info.filename or file_info.filename.startswith("."):
                        continue
                    
                    # Check file extension
                    file_extension = file_info.filename.split(".")[-1].lower()
                    if file_extension not in self.extension_loaders:
                        continue
                    
                    # Read file content to compute hash
                    with archive.open(file_info) as f:
                        file_content = f.read()
                    
                    file_hash = hashlib.sha256(file_content).hexdigest()
                    
                    # Check if file has changed (for incremental updates)
                    if incremental:
                        processed_hashes = self._state.get("processed_file_hashes", {})
                        if file_info.filename in processed_hashes:
                            if processed_hashes[file_info.filename] == file_hash:
                                logger.debug(f"Skipping unchanged file: {file_info.filename}")
                                continue
                    
                    files_metadata.append({
                        "filename": file_info.filename,
                        "file_hash": file_hash,
                        "file_content": file_content,
                        "file_extension": file_extension,
                        "file_size": file_info.file_size,
                    })
            
            logger.info(f"Found {len(files_metadata)} files to process from ZIP")
            return files_metadata
            
        except Exception as e:
            logger.error(f"Error reading ZIP file: {e}", exc_info=True)
            raise

    def transform_to_documents(self, raw_data: List[Dict]) -> List[Document]:
        """
        Transform ZIP file contents into LangChain Document objects.
        
        Args:
            raw_data: List of file metadata dictionaries
            
        Returns:
            List of LangChain Document objects
        """
        documents = []
        processed_hashes = self._state.get("processed_file_hashes", {})
        
        # Create temporary directory for processing
        with tempfile.TemporaryDirectory() as tmpdir:
            for file_meta in raw_data:
                try:
                    filename = file_meta["filename"]
                    file_extension = file_meta["file_extension"]
                    file_content = file_meta["file_content"]
                    file_hash = file_meta["file_hash"]
                    
                    logger.info(f"Processing {filename}")
                    
                    # Get loader for this file type
                    loader_class, loader_kwargs = self.extension_loaders[file_extension]
                    
                    # Write to temporary file
                    temp_file_path = os.path.join(tmpdir, f"temp_{file_hash[:8]}.{file_extension}")
                    with open(temp_file_path, "wb") as f:
                        f.write(file_content)
                    
                    # Load document
                    loader = loader_class(temp_file_path, **loader_kwargs)
                    docs = loader.load()
                    
                    # Add metadata
                    for doc in docs:
                        doc.metadata.update({
                            "source": self.source_name,
                            "source_path": filename,
                            "source_doc": Path(filename).name,
                            "source_sanitized": sanitize_filename(Path(filename).name),
                            "doc_hash": file_hash,
                            "file_size": file_meta["file_size"],
                        })
                        documents.append(doc)
                    
                    # Track processed file
                    processed_hashes[filename] = file_hash
                    
                except Exception as e:
                    logger.warning(f"Failed to process {file_meta['filename']}: {e}")
                    continue
        
        # Update state with processed hashes
        self._state["processed_file_hashes"] = processed_hashes
        self._save_state()
        
        return documents

    def _download_zip(self):
        """Download ZIP file from URL if not cached or if URL changed."""
        # Check if we need to download
        cached_url = self._state.get("cached_zip_url")
        
        if self.zip_cache_path.exists() and cached_url == self.zip_url:
            logger.info(f"Using cached ZIP at: {self.zip_cache_path}")
            return
        
        # Download the ZIP file
        logger.info(f"Downloading ZIP from: {self.zip_url}")
        
        try:
            with requests.get(self.zip_url, stream=True, timeout=30) as r:
                r.raise_for_status()
                
                # Write to cache
                with open(self.zip_cache_path, "wb") as f:
                    for chunk in r.iter_content(chunk_size=8192):
                        if chunk:
                            f.write(chunk)
            
            logger.info(f"Download successful: {self.zip_cache_path}")
            
            # Update state
            self._state["cached_zip_url"] = self.zip_url
            self._save_state()
            
        except requests.RequestException as e:
            logger.error(f"Download failed: {e}")
            raise
