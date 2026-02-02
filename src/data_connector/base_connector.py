"""Base connector interface for data source integrations."""

import json
import logging
import os
from abc import ABC, abstractmethod
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

from langchain_core.documents import Document

logger = logging.getLogger(__name__)


class BaseConnector(ABC):
    """
    Abstract base class for data source connectors.
    
    Provides common functionality for API-based data sources with
    incremental sync support.
    """

    def __init__(self, state_dir: str = "data/connector_state"):
        """
        Initialize the base connector.
        
        Args:
            state_dir: Directory to store connector state files
        """
        self.state_dir = Path(state_dir)
        self.state_dir.mkdir(parents=True, exist_ok=True)
        self.connector_name = self.__class__.__name__.lower().replace("connector", "")
        self.state_file = self.state_dir / f"{self.connector_name}_state.json"
        self._state = self._load_state()

    @abstractmethod
    def fetch_data(self, incremental: bool = True) -> List[Dict]:
        """
        Fetch data from the data source.
        
        Args:
            incremental: If True, only fetch new/updated items since last sync
            
        Returns:
            List of raw data items from the data source
        """
        pass

    @abstractmethod
    def transform_to_documents(self, raw_data: List[Dict]) -> List[Document]:
        """
        Transform raw data into LangChain Document objects.
        
        Args:
            raw_data: List of raw data items from the data source
            
        Returns:
            List of LangChain Document objects with metadata
        """
        pass

    def sync(self, incremental: bool = True) -> List[Document]:
        """
        Perform a full sync operation: fetch and transform data.
        
        Args:
            incremental: If True, only fetch new/updated items
            
        Returns:
            List of LangChain Document objects
        """
        logger.info(f"Starting {'incremental' if incremental else 'full'} sync for {self.connector_name}")
        
        try:
            # Fetch raw data
            raw_data = self.fetch_data(incremental=incremental)
            logger.info(f"Fetched {len(raw_data)} items from {self.connector_name}")
            
            # Transform to documents
            documents = self.transform_to_documents(raw_data)
            logger.info(f"Transformed {len(documents)} documents from {self.connector_name}")
            
            # Update sync state
            self._update_sync_timestamp()
            
            return documents
            
        except Exception as e:
            logger.error(f"Error during {self.connector_name} sync: {e}", exc_info=True)
            raise

    def _load_state(self) -> Dict:
        """Load connector state from disk."""
        if self.state_file.exists():
            try:
                with open(self.state_file, "r") as f:
                    return json.load(f)
            except Exception as e:
                logger.warning(f"Failed to load state file: {e}")
                return {}
        return {}

    def _save_state(self):
        """Save connector state to disk."""
        try:
            with open(self.state_file, "w") as f:
                json.dump(self._state, f, indent=2)
        except Exception as e:
            logger.error(f"Failed to save state file: {e}")

    def get_last_sync_timestamp(self) -> Optional[str]:
        """
        Get the timestamp of the last successful sync.
        
        Returns:
            ISO format timestamp string or None if never synced
        """
        return self._state.get("last_sync_timestamp")

    def _update_sync_timestamp(self):
        """Update the last sync timestamp to now."""
        self._state["last_sync_timestamp"] = datetime.utcnow().isoformat()
        self._save_state()

    def get_state(self) -> Dict:
        """Get the current connector state."""
        return self._state.copy()

    def update_state(self, key: str, value):
        """
        Update a specific state value.
        
        Args:
            key: State key to update
            value: New value
        """
        self._state[key] = value
        self._save_state()
