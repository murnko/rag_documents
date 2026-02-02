"""Tests for TickTick connector."""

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

from data_connector.ticktick_connector import TickTickConnector


class TestTickTickConnector(unittest.TestCase):
    """Test cases for TickTickConnector."""

    def setUp(self):
        """Set up test fixtures."""
        self.temp_dir = tempfile.mkdtemp()
        
        # Mock API key
        self.api_key = "test_ticktick_api_key"
        
        # Sample task data
        self.sample_tasks = [
            {
                "id": "task1",
                "title": "Complete project proposal",
                "content": "Write and submit the Q1 project proposal",
                "projectId": "proj1",
                "status": 0,
                "priority": 5,
                "tags": ["work", "urgent"],
                "createdTime": 1640995200000,  # 2022-01-01
                "modifiedTime": 1641081600000,  # 2022-01-02
                "dueDate": 1641168000000,
            },
            {
                "id": "task2",
                "title": "Buy groceries",
                "content": "Milk, eggs, bread",
                "projectId": "proj2",
                "status": 2,  # Completed
                "priority": 1,
                "tags": ["personal"],
                "createdTime": 1640995200000,
                "modifiedTime": 1641081600000,
            },
        ]
        
        # Sample task lists
        self.sample_lists = [
            {"id": "proj1", "name": "Work Projects"},
            {"id": "proj2", "name": "Personal Tasks"},
        ]

    def tearDown(self):
        """Clean up test fixtures."""
        # Remove temp directory
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    @patch('data_connector.ticktick_connector.settings')
    @patch('data_connector.ticktick_connector.requests.get')
    def test_fetch_data(self, mock_get, mock_settings):
        """Test fetching data from TickTick API."""
        # Mock settings
        mock_settings.TICKTICK_API_KEY = self.api_key
        mock_settings.DATA_SOURCES = {
            "ticktick": {"api_base_url": "https://api.ticktick.com/open/v1"}
        }
        
        # Mock API responses
        def mock_api_response(url, *args, **kwargs):
            response = MagicMock()
            response.raise_for_status = MagicMock()
            
            if "project" in url:
                response.json.return_value = self.sample_lists
            elif "task" in url:
                response.json.return_value = self.sample_tasks
            
            return response
        
        mock_get.side_effect = mock_api_response
        
        # Create connector
        connector = TickTickConnector(api_key=self.api_key, state_dir=self.temp_dir)
        
        # Fetch data
        data = connector.fetch_data(incremental=False)
        
        # Verify
        self.assertEqual(len(data), 2)
        self.assertEqual(data[0]["title"], "Complete project proposal")
        self.assertEqual(data[0]["list_name"], "Work Projects")
        self.assertEqual(data[1]["list_name"], "Personal Tasks")

    @patch('data_connector.ticktick_connector.settings')
    def test_transform_to_documents(self, mock_settings):
        """Test transforming tasks to Document objects."""
        # Mock settings
        mock_settings.TICKTICK_API_KEY = self.api_key
        mock_settings.DATA_SOURCES = {
            "ticktick": {"api_base_url": "https://api.ticktick.com/open/v1"}
        }
        
        # Create connector
        connector = TickTickConnector(api_key=self.api_key, state_dir=self.temp_dir)
        
        # Add list_name to tasks
        for i, task in enumerate(self.sample_tasks):
            task["list_name"] = self.sample_lists[i]["name"]
        
        # Transform
        documents = connector.transform_to_documents(self.sample_tasks)
        
        # Verify
        self.assertEqual(len(documents), 2)
        
        # Check first document
        doc1 = documents[0]
        self.assertIsInstance(doc1, Document)
        self.assertIn("Complete project proposal", doc1.page_content)
        self.assertIn("Work Projects", doc1.page_content)
        self.assertIn("Active", doc1.page_content)
        self.assertIn("High", doc1.page_content)  # Priority 5 = High
        self.assertEqual(doc1.metadata["source"], "ticktick")
        self.assertEqual(doc1.metadata["task_id"], "task1")
        self.assertEqual(doc1.metadata["status"], "Active")
        
        # Check second document
        doc2 = documents[1]
        self.assertIn("Buy groceries", doc2.page_content)
        self.assertIn("Personal Tasks", doc2.page_content)
        self.assertIn("Completed", doc2.page_content)
        self.assertEqual(doc2.metadata["status"], "Completed")

    @patch('data_connector.ticktick_connector.settings')
    @patch('data_connector.ticktick_connector.requests.get')
    def test_incremental_sync(self, mock_get, mock_settings):
        """Test incremental sync functionality."""
        # Mock settings
        mock_settings.TICKTICK_API_KEY = self.api_key
        mock_settings.DATA_SOURCES = {
            "ticktick": {"api_base_url": "https://api.ticktick.com/open/v1"}
        }
        
        # Create connector
        connector = TickTickConnector(api_key=self.api_key, state_dir=self.temp_dir)
        
        # Set last sync timestamp to a date between the two tasks
        connector._state["last_sync_timestamp"] = "2022-01-01T12:00:00"
        connector._save_state()
        
        # Mock API responses
        def mock_api_response(url, *args, **kwargs):
            response = MagicMock()
            response.raise_for_status = MagicMock()
            
            if "project" in url:
                response.json.return_value = self.sample_lists
            elif "task" in url:
                response.json.return_value = self.sample_tasks
            
            return response
        
        mock_get.side_effect = mock_api_response
        
        # Fetch with incremental=True
        data = connector.fetch_data(incremental=True)
        
        # Both tasks should be returned since they were modified after the sync time
        self.assertEqual(len(data), 2)

    @patch('data_connector.ticktick_connector.settings')
    def test_state_persistence(self, mock_settings):
        """Test that connector state is persisted correctly."""
        # Mock settings
        mock_settings.TICKTICK_API_KEY = self.api_key
        mock_settings.DATA_SOURCES = {
            "ticktick": {"api_base_url": "https://api.ticktick.com/open/v1"}
        }
        
        # Create connector
        connector1 = TickTickConnector(api_key=self.api_key, state_dir=self.temp_dir)
        
        # Update state
        connector1.update_state("test_key", "test_value")
        
        # Create new connector instance (should load saved state)
        connector2 = TickTickConnector(api_key=self.api_key, state_dir=self.temp_dir)
        
        # Verify state was loaded
        state = connector2.get_state()
        self.assertEqual(state.get("test_key"), "test_value")


if __name__ == "__main__":
    unittest.main()
