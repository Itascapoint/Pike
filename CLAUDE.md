# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Pike Island is a Python-based data integration platform for IT asset management, built with Plotly Dash. It ingests data from multiple sources (ServiceNow, RVTools, Azure, Physical Audits), normalizes it, and provides cross-source correlation with ServiceNow CMDB compatibility.

## Essential Commands

### Development
```bash
# Run the application
python app.py  # Serves on http://localhost:8050

# Run tests
pytest tests/

# Code formatting
black .
flake8 .

# Docker deployment
docker-compose up -d
```

## Architecture

### Core Components

1. **Ingestion Engines** (`engines/`)
   - Abstract base class `BaseIngestionEngine` defines the interface
   - Specialized engines: `ServiceNowEngine`, `RVToolsEngine`, `AzureEngine`, `PhysicalAuditEngine`
   - Each engine handles source-specific data transformation to ServiceNow CMDB schema

2. **Database Layer** (`database/`)
   - PostgreSQL with ServiceNow-compatible schema
   - Connection management with retry logic and offline mode support
   - Schema defined in `database/schema.py`

3. **Web Interface** (`app.py`, `layouts/`, `callbacks/`)
   - Plotly Dash application mimicking PowerShell interface
   - Drag-and-drop field mapping with template save/load
   - Real-time progress tracking and error reporting

### Key Design Patterns

- **Abstract Factory**: Base ingestion engine with specialized implementations
- **Repository Pattern**: Database operations abstracted through dedicated modules
- **Offline Mode**: Graceful degradation when database unavailable (checks `config/offline_mode.txt`)
- **Template System**: Reusable field mappings stored as JSON templates

### Data Flow

1. User uploads data file through web interface
2. Field mapping configured via drag-and-drop
3. Appropriate ingestion engine processes data
4. Data normalized to ServiceNow CMDB schema
5. Cross-source correlation identifies matching entities
6. Results stored in PostgreSQL or exported as reports

## Database Schema

The database maintains ServiceNow CMDB compatibility with tables including:
- `cmdb_ci_server` - Physical and virtual servers
- `cmdb_ci_vm_instance` - Virtual machine instances
- `cmdb_ci_database` - Database instances
- `cmdb_ci_appl` - Applications
- `cmdb_rel_ci` - CI relationships
- `sys_user` - User records
- `core_company` - Company/organization data

## Configuration

- Database connection: Environment variables or `config/db_config.json`
- Offline mode flag: `config/offline_mode.txt`
- Field mapping templates: `templates/` directory
- Logging configuration: `config/logging_config.py`

## Testing Approach

Tests are organized by component in the `tests/` directory:
- Unit tests for individual engines
- Integration tests for database operations
- UI component tests for Dash callbacks

Run specific test: `pytest tests/test_specific_module.py::test_function_name`