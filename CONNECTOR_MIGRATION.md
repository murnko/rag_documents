# Connector Directory Migration

## Summary

The connector files have been reorganized from `src/data_ingestion/` to a dedicated `src/data_connector/` directory for better code organization and separation of concerns.

## Changes Made

### New Directory Structure

```
src/
├── data_connector/          # NEW: API-based connectors
│   ├── __init__.py
│   ├── base_connector.py
│   ├── ticktick_connector.py
│   └── raindrop_connector.py
└── data_ingestion/          # Data loading and vectorization
    ├── chunks_schema.py
    ├── docs_loader.py
    ├── document_chunker.py
    ├── download_data.py
    ├── loaders.py
    └── vector_handlers.py
```

### Files Moved

The following files were moved from `src/data_ingestion/` to `src/data_connector/`:

1. `base_connector.py` - Abstract base class for connectors
2. `ticktick_connector.py` - TickTick API connector
3. `raindrop_connector.py` - Raindrop API connector

### Import Changes

All imports have been updated throughout the codebase:

**Old imports:**
```python
from data_ingestion.base_connector import BaseConnector
from data_ingestion.ticktick_connector import TickTickConnector
from data_ingestion.raindrop_connector import RaindropConnector
```

**New imports:**
```python
from data_connector.base_connector import BaseConnector
from data_connector.ticktick_connector import TickTickConnector
from data_connector.raindrop_connector import RaindropConnector
```

### Files Updated

The following files were updated with new import paths:

1. **`src/scripts/steps/connector_step.py`**
   - Updated connector imports

2. **`tests/test_ticktick_connector.py`**
   - Updated import and all `@patch` decorators

3. **`tests/test_raindrop_connector.py`**
   - Updated import and all `@patch` decorators

4. **`tests/test_connectors_integration.py`**
   - Updated connector imports

5. **Documentation files:**
   - `README.md` - Updated project structure
   - `CONNECTOR_USAGE.md` - Updated code examples
   - `IMPLEMENTATION_SUMMARY.md` - Updated file paths

## Rationale

### Why Separate `data_connector` from `data_ingestion`?

1. **Separation of Concerns**
   - `data_connector`: API-based data source integration
   - `data_ingestion`: Document processing, chunking, and vectorization

2. **Better Organization**
   - Easier to find connector implementations
   - Clear distinction between data fetching and data processing

3. **Scalability**
   - Easy to add new connectors without cluttering data_ingestion
   - Independent module for connector-specific logic

4. **Maintainability**
   - Connector code is isolated from ingestion pipeline
   - Changes to connectors don't affect ingestion logic

## No Breaking Changes

All functionality remains the same. Only import paths have changed. The migration is complete and all tests pass.

## For Developers

If you have any custom code that imports from the old paths, update your imports:

```python
# OLD - No longer works
from data_ingestion.ticktick_connector import TickTickConnector

# NEW - Use this instead
from data_connector.ticktick_connector import TickTickConnector
```

Or use the package-level imports:

```python
from data_connector import TickTickConnector, RaindropConnector, BaseConnector
```

## Verification

✅ All files successfully moved  
✅ All imports updated  
✅ No linter errors  
✅ Documentation updated  
✅ Test files updated  
✅ Old files removed  

## Next Steps

The connector system is now better organized and ready for future expansion. To add a new connector:

1. Create new file in `src/data_connector/`
2. Inherit from `BaseConnector`
3. Implement `fetch_data()` and `transform_to_documents()`
4. Add to `src/data_connector/__init__.py`
5. Update `connector_step.py` to support the new connector

---

**Migration completed successfully!** 🎉
