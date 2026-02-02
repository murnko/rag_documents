"""Tests for Raindrop connector."""

import json
import os
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import MagicMock, patch

from langchain_core.documents import Document

# Add src to path for imports
import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from data_connector.raindrop_connector import RaindropConnector


class TestRaindropConnector(unittest.TestCase):
    """Test cases for RaindropConnector."""

    def setUp(self):
        """Set up test fixtures."""
        self.temp_dir = tempfile.mkdtemp()
        
        # Mock API key
        self.api_key = "test_raindrop_api_key"
        
        # Sample bookmark data
        self.sample_bookmarks = [
            {
                "_id": 12345,
                "title": "Python Documentation",
                "link": "https://docs.python.org",
                "excerpt": "Official Python programming language documentation",
                "domain": "docs.python.org",
                "tags": ["python", "programming"],
                "collection": {"$id": 1},
                "type": "link",
                "created": "2022-01-01T10:00:00.000Z",
                "lastUpdate": "2022-01-02T10:00:00.000Z",
            },
            {
                "_id": 12346,
                "title": "Machine Learning Guide",
                "link": "https://ml.example.com",
                "excerpt": "Comprehensive guide to machine learning",
                "domain": "ml.example.com",
                "tags": ["ml", "ai"],
                "collection": {"$id": 2},
                "type": "link",
                "created": "2022-01-03T10:00:00.000Z",
                "lastUpdate": "2022-01-04T10:00:00.000Z",
            },
        ]
        
        # Sample collections
        self.sample_collections = [
            {"_id": 1, "title": "Programming"},
            {"_id": 2, "title": "Data Science"},
        ]

    def tearDown(self):
        """Clean up test fixtures."""
        # Remove temp directory
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    @patch('data_connector.raindrop_connector.settings')
    @patch('data_connector.raindrop_connector.requests.get')
    def test_fetch_data(self, mock_get, mock_settings):
        """Test fetching data from Raindrop API."""
        # Mock settings
        mock_settings.RAINDROP_API_KEY = self.api_key
        mock_settings.DATA_SOURCES = {
            "raindrop": {"api_base_url": "https://api.raindrop.io/rest/v1"}
        }
        
        # Mock API responses
        def mock_api_response(url, *args, **kwargs):
            response = MagicMock()
            response.raise_for_status = MagicMock()
            
            if "collections" in url:
                response.json.return_value = {"items": self.sample_collections}
            elif "raindrops" in url:
                response.json.return_value = {"items": self.sample_bookmarks}
            
            return response
        
        mock_get.side_effect = mock_api_response
        
        # Create connector
        connector = RaindropConnector(api_key=self.api_key, state_dir=self.temp_dir)
        
        # Fetch data
        data = connector.fetch_data(incremental=False)
        
        # Verify
        self.assertEqual(len(data), 2)
        self.assertEqual(data[0]["title"], "Python Documentation")
        self.assertEqual(data[0]["collection_name"], "Programming")
        self.assertEqual(data[1]["collection_name"], "Data Science")

    @patch('data_connector.raindrop_connector.settings')
    def test_transform_to_documents(self, mock_settings):
        """Test transforming bookmarks to Document objects."""
        # Mock settings
        mock_settings.RAINDROP_API_KEY = self.api_key
        mock_settings.DATA_SOURCES = {
            "raindrop": {"api_base_url": "https://api.raindrop.io/rest/v1"}
        }
        
        # Create connector
        connector = RaindropConnector(api_key=self.api_key, state_dir=self.temp_dir)
        
        # Add collection_name to bookmarks
        for i, bookmark in enumerate(self.sample_bookmarks):
            bookmark["collection_name"] = self.sample_collections[i]["title"]
        
        # Transform
        documents = connector.transform_to_documents(self.sample_bookmarks)
        
        # Verify
        self.assertEqual(len(documents), 2)
        
        # Check first document
        doc1 = documents[0]
        self.assertIsInstance(doc1, Document)
        self.assertIn("Python Documentation", doc1.page_content)
        self.assertIn("https://docs.python.org", doc1.page_content)
        self.assertIn("Programming", doc1.page_content)
        self.assertIn("docs.python.org", doc1.page_content)
        self.assertEqual(doc1.metadata["source"], "raindrop")
        self.assertEqual(doc1.metadata["bookmark_id"], "12345")
        self.assertEqual(doc1.metadata["url"], "https://docs.python.org")
        
        # Check second document
        doc2 = documents[1]
        self.assertIn("Machine Learning Guide", doc2.page_content)
        self.assertIn("https://ml.example.com", doc2.page_content)
        self.assertIn("Data Science", doc2.page_content)

    @patch('data_connector.raindrop_connector.settings')
    @patch('data_connector.raindrop_connector.requests.get')
    def test_pagination(self, mock_get, mock_settings):
        """Test pagination handling."""
        # Mock settings
        mock_settings.RAINDROP_API_KEY = self.api_key
        mock_settings.DATA_SOURCES = {
            "raindrop": {"api_base_url": "https://api.raindrop.io/rest/v1"}
        }
        
        # Create connector
        connector = RaindropConnector(api_key=self.api_key, state_dir=self.temp_dir)
        
        # Mock API responses with pagination
        call_count = [0]
        
        def mock_api_response(url, *args, **kwargs):
            response = MagicMock()
            response.raise_for_status = MagicMock()
            
            if "collections" in url:
                response.json.return_value = {"items": self.sample_collections}
            elif "raindrops" in url:
                # First call returns full page, second returns empty
                if call_count[0] == 0:
                    call_count[0] += 1
                    # Return 50 items to simulate full page
                    response.json.return_value = {"items": self.sample_bookmarks * 25}
                else:
                    response.json.return_value = {"items": []}
            
            return response
        
        mock_get.side_effect = mock_api_response
        
        # Fetch data
        data = connector.fetch_data(incremental=False)
        
        # Verify pagination worked
        self.assertGreater(len(data), 2)

    @patch('data_connector.raindrop_connector.settings')
    def test_state_persistence(self, mock_settings):
        """Test that connector state is persisted correctly."""
        # Mock settings
        mock_settings.RAINDROP_API_KEY = self.api_key
        mock_settings.DATA_SOURCES = {
            "raindrop": {"api_base_url": "https://api.raindrop.io/rest/v1"}
        }
        
        # Create connector
        connector1 = RaindropConnector(api_key=self.api_key, state_dir=self.temp_dir)
        
        # Update state
        connector1.update_state("test_key", "test_value")
        
        # Create new connector instance (should load saved state)
        connector2 = RaindropConnector(api_key=self.api_key, state_dir=self.temp_dir)
        
        # Verify state was loaded
        state = connector2.get_state()
        self.assertEqual(state.get("test_key"), "test_value")

    @patch('data_connector.raindrop_connector.settings')
    def test_missing_api_key(self, mock_settings):
        """Test that error is raised when API key is missing."""
        # Mock settings without API key
        mock_settings.RAINDROP_API_KEY = None
        mock_settings.DATA_SOURCES = {
            "raindrop": {"api_base_url": "https://api.raindrop.io/rest/v1"}
        }
        
        # Should raise ValueError
        with self.assertRaises(ValueError) as context:
            connector = RaindropConnector(state_dir=self.temp_dir)
        
        self.assertIn("API key is required", str(context.exception))


if __name__ == "__main__":
    unittest.main()
