"""Test Raindrop API directly without connectors."""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from config import settings
import requests
import json

print("Fetching bookmarks from Raindrop...")

headers = {
    "Authorization": f"Bearer {settings.RAINDROP_API_KEY}",
    "Content-Type": "application/json"
}

# Fetch collections
collections_url = "https://api.raindrop.io/rest/v1/collections"
response = requests.get(collections_url, headers=headers)
collections = response.json().get("items", [])
print(f"\nFound {len(collections)} collections")

# Fetch bookmarks from all bookmarks (ID 0)
bookmarks_url = "https://api.raindrop.io/rest/v1/raindrops/0"
response = requests.get(bookmarks_url, headers=headers)
bookmarks = response.json().get("items", [])

print(f"Found {len(bookmarks)} bookmarks\n")

# Show first 3 bookmarks
for i, bookmark in enumerate(bookmarks[:3], 1):
    print(f"--- Bookmark {i} ---")
    print(f"Title: {bookmark.get('title')}")
    print(f"URL: {bookmark.get('link')}")
    print(f"Excerpt: {bookmark.get('excerpt', '')[:100]}")
    print(f"Tags: {bookmark.get('tags', [])}")
    print(f"Created: {bookmark.get('created')}")
    print(f"Last Update: {bookmark.get('lastUpdate')}")
    print()
