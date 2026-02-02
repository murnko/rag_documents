# Quick Start: TickTick & Raindrop Connectors

## 🚀 Get Started in 3 Steps

### Step 1: Add API Keys

Create or edit `src/config/secrets.env`:

```env
OPENAI_API_KEY=your_openai_key_here
TICKTICK_API_KEY=your_ticktick_key_here
RAINDROP_API_KEY=your_raindrop_test_token_here
```

**Get your keys:**
- **TickTick**: https://developer.ticktick.com/
- **Raindrop**: https://app.raindrop.io/settings/integrations

### Step 2: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 3: Run the Pipeline

```bash
cd src

# Sync all sources (Salesforce, TickTick, Raindrop)
python scripts/run_vectorize_pipeline.py --source all

# Or sync specific sources
python scripts/run_vectorize_pipeline.py --source ticktick
python scripts/run_vectorize_pipeline.py --source raindrop
```

## 📋 Common Commands

```bash
# List all configured sources
python scripts/run_vectorize_pipeline.py --list-sources

# Incremental sync (only new/updated items) - DEFAULT
python scripts/run_vectorize_pipeline.py --source all

# Full sync (re-fetch everything)
python scripts/run_vectorize_pipeline.py --source all --full-sync

# Sync specific sources
python scripts/run_vectorize_pipeline.py --source ticktick
python scripts/run_vectorize_pipeline.py --source raindrop
python scripts/run_vectorize_pipeline.py --source salesforce_transcripts
```

## 📊 What Gets Synced

### ZIP Archives
- ✅ PDF documents
- ✅ Automatic markdown conversion
- ✅ Text and metadata extraction
- ✅ Only new/changed files (incremental)

### TickTick
- ✅ All your tasks
- ✅ Task descriptions/notes
- ✅ Task lists/projects
- ✅ Priority, status, tags
- ✅ Due dates

### Raindrop
- ✅ All your bookmarks
- ✅ Bookmark titles and URLs
- ✅ Collections
- ✅ Tags and domains

## 🔄 Incremental Sync

After the first sync, the connectors automatically track what's been synced:
- **State files** stored in `data/connector_state/`
- Only new/updated items are fetched on subsequent runs
- Saves API calls and processing time

**Reset sync state:**
```bash
# Delete state files to force full re-sync
rm data/connector_state/ticktick_state.json
rm data/connector_state/raindrop_state.json
```

## 🧪 Testing

```bash
# Run all tests
python -m pytest tests/

# Test specific connector
python -m pytest tests/test_ticktick_connector.py
python -m unittest tests.test_raindrop_connector
```

## ⚙️ Configuration

Edit `src/config/config.json` to configure sources:

```json
{
  "zip_sources": [
    {
      "name": "my_documents",
      "enabled": true,
      "url": "https://example.com/docs.zip",
      "description": "My document collection"
    }
  ],
  "data_sources": {
    "ticktick": {
      "enabled": true,
      "sync_interval_hours": 24
    },
    "raindrop": {
      "enabled": true,
      "sync_interval_hours": 24
    }
  }
}
```

## 📚 More Information

- **ZIP Sources Guide**: See [ZIP_SOURCES_GUIDE.md](ZIP_SOURCES_GUIDE.md)
- **Connector Usage**: See [CONNECTOR_USAGE.md](CONNECTOR_USAGE.md)
- **Implementation Details**: See [IMPLEMENTATION_SUMMARY.md](IMPLEMENTATION_SUMMARY.md)
- **Main README**: See [README.md](README.md)

## 🆘 Troubleshooting

**Problem**: Authentication errors  
**Solution**: Double-check API keys in `secrets.env`

**Problem**: No data fetched  
**Solution**: Verify you have tasks/bookmarks in your account

**Problem**: State file issues  
**Solution**: Delete state files and run `--full-sync`

## 🎯 Next Steps

1. Configure your API keys
2. Run your first sync
3. Query your data using the Chainlit interface
4. Set up automated syncs (e.g., cron job)

---

**Need help?** Check the full documentation in [CONNECTOR_USAGE.md](CONNECTOR_USAGE.md)
