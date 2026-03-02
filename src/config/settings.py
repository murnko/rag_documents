import json
import os

from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(__file__), "secrets.env"))

# Load static config
CONFIG_PATH = os.path.join(os.path.dirname(__file__), "config.json")
with open(CONFIG_PATH, "r") as f:
    config = json.load(f)

# Access patterns
DATA_DIR = config.get("data_dir", "data/")
VECTOR_STORE = config.get("vector_store", "FAISS")
RETRIEVAL_METHOD = config.get("retrieval_method", "with_neighbors")
DATA_SOURCES = config.get("data_sources", {})
ZIP_SOURCES = config.get("zip_sources", [])

# Secrets
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
TICKTICK_API_KEY = os.getenv("TICKTICK_API_KEY")
RAINDROP_API_KEY = os.getenv("RAINDROP_API_KEY")
JINA_API_KEY = os.getenv("JINA_API_KEY")  # Optional: For Jina AI Reader