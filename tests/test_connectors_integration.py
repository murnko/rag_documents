"""Integration tests for connectors with DocsLoader."""

import os
import tempfile
import unittest
from unittest.mock import MagicMock, patch

# Add src to path for imports
import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from data_connector.raindrop_connector import RaindropConnector
from data_connector.ticktick_connector import TickTickConnector
from data_ingestion.docs_loader import DocsLoader
from data_ingestion.document_chunker import DocSplitter
from data_ingestion.vector_handlers import FAISSAdapter


class TestConnectorIntegration(unittest.TestCase):
    """Integration tests for connectors with the document processing pipeline."""

    def setUp(self):
        """Set up test fixtures."""
        self.temp_dir = tempfile.mkdtemp()

    def tearDown(self):
        """Clean up test fixtures."""
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    @patch('data_connector.ticktick_connector.settings')
    @patch('data_connector.ticktick_connector.requests.get')
    def test_ticktick_end_to_end(self, mock_get, mock_settings):
        """Test end-to-end flow with TickTick connector."""
        # Mock settings
        mock_settings.TICKTICK_API_KEY = "test_key"
        mock_settings.DATA_SOURCES = {
            "ticktick": {"api_base_url": "https://api.ticktick.com/open/v1"}
        }
        
        # Sample data
        sample_tasks = [
            {
                "id": "task1",
                "title": "Test Task",
                "content": "This is a test task with enough content to be chunked properly.",
                "projectId": "proj1",
                "status": 0,
                "createdTime": 1640995200000,
                "modifiedTime": 1641081600000,
            }
        ]
        
        sample_lists = [{"id": "proj1", "name": "Test Project"}]
        
        # Mock API responses
        def mock_api_response(url, *args, **kwargs):
            response = MagicMock()
            response.raise_for_status = MagicMock()
            
            if "project" in url:
                response.json.return_value = sample_lists
            elif "task" in url:
                response.json.return_value = sample_tasks
            
            return response
        
        mock_get.side_effect = mock_api_response
        
        # Create pipeline components
        text_splitter = DocSplitter()
        vector_store = FAISSAdapter()
        docs_loader = DocsLoader(
            text_splitter=text_splitter,
            vector_store=vector_store
        )
        
        # Create connector
        connector = TickTickConnector(
            api_key="test_key",
            state_dir=self.temp_dir
        )
        
        # Run the pipeline
        index_path = os.path.join(self.temp_dir, "test_faiss.index")
        docs_loader.load_from_connector(
            connector=connector,
            index_path=index_path,
            incremental=False
        )
        
        # Verify chunks were created
        self.assertGreater(len(docs_loader.chunks), 0)
        
        # Verify metadata
        chunk = docs_loader.chunks[0]
        self.assertEqual(chunk.metadata.source_doc, "task1")

    @patch('data_connector.raindrop_connector.settings')
    @patch('data_connector.raindrop_connector.requests.get')
    def test_raindrop_end_to_end(self, mock_get, mock_settings):
        """Test end-to-end flow with Raindrop connector."""
        # Mock settings
        mock_settings.RAINDROP_API_KEY = "test_key"
        mock_settings.DATA_SOURCES = {
            "raindrop": {"api_base_url": "https://api.raindrop.io/rest/v1"}
        }
        
        # Sample data
        sample_bookmarks = [
            {
                "_id": 12345,
                "title": "Test Bookmark",
                "link": "https://example.com",
                "excerpt": "This is a test bookmark with enough content to verify the pipeline works.",
                "domain": "example.com",
                "tags": ["test"],
                "collection": {"$id": 1},
                "type": "link",
                "created": "2022-01-01T10:00:00.000Z",
                "lastUpdate": "2022-01-02T10:00:00.000Z",
            }
        ]
        
        sample_collections = [{"_id": 1, "title": "Test Collection"}]
        
        # Mock API responses
        def mock_api_response(url, *args, **kwargs):
            response = MagicMock()
            response.raise_for_status = MagicMock()
            
            if "collections" in url:
                response.json.return_value = {"items": sample_collections}
            elif "raindrops" in url:
                response.json.return_value = {"items": sample_bookmarks}
            
            return response
        
        mock_get.side_effect = mock_api_response
        
        # Create pipeline components
        text_splitter = DocSplitter()
        vector_store = FAISSAdapter()
        docs_loader = DocsLoader(
            text_splitter=text_splitter,
            vector_store=vector_store
        )
        
        # Create connector
        connector = RaindropConnector(
            api_key="test_key",
            state_dir=self.temp_dir
        )
        
        # Run the pipeline
        index_path = os.path.join(self.temp_dir, "test_faiss.index")
        docs_loader.load_from_connector(
            connector=connector,
            index_path=index_path,
            incremental=False
        )
        
        # Verify chunks were created
        self.assertGreater(len(docs_loader.chunks), 0)
        
        # Verify metadata
        chunk = docs_loader.chunks[0]
        self.assertIsNotNone(chunk.metadata)


if __name__ == "__main__":
    unittest.main()
