"""TickTick connector for fetching tasks, lists, and notes."""

import hashlib
import logging
from datetime import datetime
from typing import Dict, List, Optional

import requests
from langchain_core.documents import Document

from config import settings
from data_connector.base_connector import BaseConnector

logger = logging.getLogger(__name__)


class TickTickConnector(BaseConnector):
    """
    Connector for TickTick task management app.
    
    Fetches tasks, task lists, and task notes/descriptions with
    support for incremental updates.
    """

    def __init__(self, api_key: Optional[str] = None, state_dir: str = "data/connector_state"):
        """
        Initialize TickTick connector.
        
        Args:
            api_key: TickTick API key (defaults to settings.TICKTICK_API_KEY)
            state_dir: Directory to store connector state
        """
        super().__init__(state_dir=state_dir)
        self.api_key = api_key or settings.TICKTICK_API_KEY
        
        if not self.api_key:
            raise ValueError("TickTick API key is required. Set TICKTICK_API_KEY in secrets.env")
        
        self.api_base_url = settings.DATA_SOURCES.get("ticktick", {}).get(
            "api_base_url", "https://api.ticktick.com/open/v1"
        )
        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

    def fetch_data(self, incremental: bool = True) -> List[Dict]:
        """
        Fetch tasks and task lists from TickTick.
        
        Args:
            incremental: If True, only fetch tasks modified since last sync
            
        Returns:
            List of task dictionaries with associated list information
        """
        try:
            # Fetch all task lists
            task_lists = self._fetch_task_lists()
            logger.info(f"Fetched {len(task_lists)} task lists from TickTick")
            
            # Fetch tasks
            tasks = self._fetch_tasks(incremental=incremental)
            logger.info(f"Fetched {len(tasks)} tasks from TickTick")
            
            # Enrich tasks with list information
            list_map = {lst["id"]: lst["name"] for lst in task_lists}
            for task in tasks:
                list_id = task.get("projectId") or task.get("columnId")
                task["list_name"] = list_map.get(list_id, "Inbox")
            
            return tasks
            
        except requests.RequestException as e:
            logger.error(f"TickTick API request failed: {e}")
            raise
        except Exception as e:
            logger.error(f"Error fetching TickTick data: {e}", exc_info=True)
            raise

    def _fetch_task_lists(self) -> List[Dict]:
        """Fetch all task lists (projects) from TickTick."""
        try:
            url = f"{self.api_base_url}/project"
            response = requests.get(url, headers=self.headers, timeout=30)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.warning(f"Failed to fetch task lists: {e}")
            return []

    def _fetch_tasks(self, incremental: bool = True) -> List[Dict]:
        """
        Fetch tasks from TickTick.
        
        Args:
            incremental: If True, filter by modification date
            
        Returns:
            List of task dictionaries
        """
        all_tasks = []
        
        try:
            # Fetch all tasks (TickTick API typically returns all tasks in one call)
            url = f"{self.api_base_url}/task"
            response = requests.get(url, headers=self.headers, timeout=30)
            response.raise_for_status()
            tasks = response.json()
            
            # Filter by modification date if incremental
            if incremental and self.get_last_sync_timestamp():
                last_sync = datetime.fromisoformat(self.get_last_sync_timestamp())
                filtered_tasks = []
                
                for task in tasks:
                    modified_date_str = task.get("modifiedTime") or task.get("createdTime")
                    if modified_date_str:
                        # TickTick timestamps are in milliseconds
                        try:
                            modified_date = datetime.fromtimestamp(int(modified_date_str) / 1000)
                            if modified_date > last_sync:
                                filtered_tasks.append(task)
                        except (ValueError, TypeError):
                            # If date parsing fails, include the task to be safe
                            filtered_tasks.append(task)
                    else:
                        filtered_tasks.append(task)
                
                logger.info(f"Filtered to {len(filtered_tasks)} tasks modified since last sync")
                return filtered_tasks
            
            return tasks
            
        except Exception as e:
            logger.error(f"Failed to fetch tasks: {e}", exc_info=True)
            return []

    def transform_to_documents(self, raw_data: List[Dict]) -> List[Document]:
        """
        Transform TickTick tasks into LangChain Document objects.
        
        Args:
            raw_data: List of task dictionaries from TickTick
            
        Returns:
            List of LangChain Document objects
        """
        documents = []
        
        for task in raw_data:
            try:
                # Build the document content
                content_parts = []
                
                # Task title
                title = task.get("title", "Untitled Task")
                content_parts.append(f"Task: {title}")
                
                # Task content/description
                content = task.get("content", "")
                if content:
                    content_parts.append(f"\nDescription: {content}")
                
                # Task list/project
                list_name = task.get("list_name", "Inbox")
                content_parts.append(f"\nList: {list_name}")
                
                # Task status
                status = "Completed" if task.get("status") == 2 else "Active"
                content_parts.append(f"Status: {status}")
                
                # Priority
                priority = task.get("priority")
                if priority:
                    priority_map = {5: "High", 3: "Medium", 1: "Low"}
                    priority_str = priority_map.get(priority, "None")
                    content_parts.append(f"Priority: {priority_str}")
                
                # Tags
                tags = task.get("tags", [])
                if tags:
                    content_parts.append(f"Tags: {', '.join(tags)}")
                
                # Due date
                due_date = task.get("dueDate")
                if due_date:
                    try:
                        due_dt = datetime.fromtimestamp(int(due_date) / 1000)
                        content_parts.append(f"Due: {due_dt.strftime('%Y-%m-%d %H:%M')}")
                    except (ValueError, TypeError):
                        pass
                
                page_content = "\n".join(content_parts)
                
                # Generate a unique hash for the task
                task_hash = hashlib.sha256(
                    f"{task.get('id', '')}{task.get('modifiedTime', '')}".encode()
                ).hexdigest()
                
                # Create metadata
                created_time = task.get("createdTime")
                modified_time = task.get("modifiedTime")
                
                task_id = task.get("id", "")
                
                metadata = {
                    "source": "ticktick",
                    "task_id": task_id,
                    "title": title,
                    "list_name": list_name,
                    "status": status,
                    "doc_hash": task_hash,
                    "created_date": datetime.fromtimestamp(int(created_time) / 1000).isoformat() if created_time else None,
                    "modified_date": datetime.fromtimestamp(int(modified_time) / 1000).isoformat() if modified_time else None,
                    # Required chunking fields
                    "source_doc": title,
                    "source_path": f"ticktick/{list_name}/{task_id}",
                    "source_sanitized": task_id,
                    "num_pages": 1,
                }
                
                # Create document
                doc = Document(
                    page_content=page_content,
                    metadata=metadata
                )
                documents.append(doc)
                
            except Exception as e:
                logger.warning(f"Failed to transform task {task.get('id', 'unknown')}: {e}")
                continue
        
        return documents
