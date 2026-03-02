"""Raindrop.io connector for fetching bookmarks."""

import hashlib
import logging
import re
from datetime import datetime
from typing import Dict, List, Optional

import requests
from langchain_core.documents import Document

from config import settings
from data_connector.base_connector import BaseConnector

logger = logging.getLogger(__name__)


class RaindropConnector(BaseConnector):
    """
    Connector for Raindrop.io bookmark manager.
    
    Fetches bookmarks with titles and URLs, with support for
    incremental updates.
    """

    def __init__(self, api_key: Optional[str] = None, state_dir: str = "data/connector_state"):
        """
        Initialize Raindrop connector.
        
        Args:
            api_key: Raindrop.io API token (defaults to settings.RAINDROP_API_KEY)
            state_dir: Directory to store connector state
        """
        super().__init__(state_dir=state_dir)
        self.api_key = api_key or settings.RAINDROP_API_KEY
        
        if not self.api_key:
            raise ValueError("Raindrop API key is required. Set RAINDROP_API_KEY in secrets.env")
        
        self.api_base_url = settings.DATA_SOURCES.get("raindrop", {}).get(
            "api_base_url", "https://api.raindrop.io/rest/v1"
        )
        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

    def fetch_data(self, incremental: bool = True) -> List[Dict]:
        """
        Fetch bookmarks from Raindrop.io.
        
        Args:
            incremental: If True, only fetch bookmarks modified since last sync
            
        Returns:
            List of bookmark dictionaries
        """
        try:
            # Fetch all collections first
            collections = self._fetch_collections()
            logger.info(f"Fetched {len(collections)} collections from Raindrop")
            
            # Fetch bookmarks from all collections
            all_bookmarks = []
            
            # Fetch from "All" collection (ID 0)
            bookmarks = self._fetch_bookmarks_from_collection(
                collection_id=0,
                incremental=incremental
            )
            
            # Add collection info to bookmarks
            collection_map = {col["_id"]: col["title"] for col in collections}
            for bookmark in bookmarks:
                collection_id = bookmark.get("collection", {}).get("$id", 0)
                bookmark["collection_name"] = collection_map.get(collection_id, "Unsorted")
            
            all_bookmarks.extend(bookmarks)
            
            logger.info(f"Fetched {len(all_bookmarks)} bookmarks from Raindrop")
            return all_bookmarks
            
        except requests.RequestException as e:
            logger.error(f"Raindrop API request failed: {e}")
            raise
        except Exception as e:
            logger.error(f"Error fetching Raindrop data: {e}", exc_info=True)
            raise

    def _fetch_collections(self) -> List[Dict]:
        """Fetch all collections from Raindrop.io."""
        try:
            url = f"{self.api_base_url}/collections"
            response = requests.get(url, headers=self.headers, timeout=30)
            response.raise_for_status()
            data = response.json()
            return data.get("items", [])
        except Exception as e:
            logger.warning(f"Failed to fetch collections: {e}")
            return []

    def _fetch_bookmarks_from_collection(
        self, 
        collection_id: int = 0, 
        incremental: bool = True
    ) -> List[Dict]:
        """
        Fetch bookmarks from a specific collection.
        
        Args:
            collection_id: Collection ID (0 for all bookmarks)
            incremental: If True, filter by modification date
            
        Returns:
            List of bookmark dictionaries
        """
        all_bookmarks = []
        page = 0
        per_page = 50  # Raindrop API default
        
        try:
            while True:
                url = f"{self.api_base_url}/raindrops/{collection_id}"
                params = {
                    "page": page,
                    "perpage": per_page
                }
                
                # Add search filter for incremental sync
                if incremental and self.get_last_sync_timestamp():
                    last_sync = datetime.fromisoformat(self.get_last_sync_timestamp())
                    # Raindrop uses ISO format for dates
                    params["search"] = f"lastUpdate:{last_sync.strftime('%Y-%m-%d')}"
                
                response = requests.get(url, headers=self.headers, params=params, timeout=30)
                response.raise_for_status()
                data = response.json()
                
                items = data.get("items", [])
                if not items:
                    break
                
                all_bookmarks.extend(items)
                
                # Check if there are more pages
                if len(items) < per_page:
                    break
                
                page += 1
            
            return all_bookmarks
            
        except Exception as e:
            logger.error(f"Failed to fetch bookmarks from collection {collection_id}: {e}")
            return all_bookmarks

    def transform_to_documents(self, raw_data: List[Dict]) -> List[Document]:
        """
        Transform Raindrop bookmarks into LangChain Document objects.
        
        Args:
            raw_data: List of bookmark dictionaries from Raindrop
            
        Returns:
            List of LangChain Document objects
        """
        documents = []
        
        for bookmark in raw_data:
            try:
                # Build the document content
                content_parts = []
                
                # Bookmark title
                title = bookmark.get("title", "Untitled Bookmark")
                content_parts.append(f"Bookmark: {title}")
                
                # URL
                url = bookmark.get("link", "")
                if url:
                    content_parts.append(f"URL: {url}")
                
                # Excerpt/description
                excerpt = bookmark.get("excerpt", "")
                if excerpt:
                    content_parts.append(f"\nDescription: {excerpt}")
                
                # Collection
                collection_name = bookmark.get("collection_name", "Unsorted")
                content_parts.append(f"\nCollection: {collection_name}")
                
                # Tags
                tags = bookmark.get("tags", [])
                if tags:
                    content_parts.append(f"Tags: {', '.join(tags)}")
                
                # Domain
                domain = bookmark.get("domain", "")
                if domain:
                    content_parts.append(f"Domain: {domain}")
                
                # Type
                bookmark_type = bookmark.get("type", "link")
                if bookmark_type != "link":
                    content_parts.append(f"Type: {bookmark_type}")
                
                page_content = "\n".join(content_parts)
                
                # Generate a unique hash for the bookmark
                bookmark_hash = hashlib.sha256(
                    f"{bookmark.get('_id', '')}{bookmark.get('lastUpdate', '')}".encode()
                ).hexdigest()
                
                # Create metadata
                created = bookmark.get("created")
                last_update = bookmark.get("lastUpdate")
                
                # Create safe filename from URL
                url_safe = re.sub(r'[^\w\-_.]', '_', url.replace('https://', '').replace('http://', ''))[:100]
                
                metadata = {
                    "source": "raindrop",
                    "bookmark_id": str(bookmark.get("_id", "")),
                    "title": title,
                    "url": url,
                    "collection": collection_name,
                    "doc_hash": bookmark_hash,
                    "created": created,
                    "lastUpdate": last_update,
                    "domain": domain,
                    # Required chunking fields
                    "source_doc": title,
                    "source_path": url,
                    "source_sanitized": url_safe,
                    "num_pages": 1,
                }
                
                # Create document
                doc = Document(
                    page_content=page_content,
                    metadata=metadata
                )
                documents.append(doc)
                
            except Exception as e:
                logger.warning(f"Failed to transform bookmark {bookmark.get('_id', 'unknown')}: {e}")
                continue
        
        return documents
