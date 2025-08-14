# Pike Island - Data Integration Platform

Pike Island is a data integration and normalization platform designed for IT asset management, application dependency mapping, and infrastructure relationship discovery. It features modular ingestion engines for multiple data sources and configurable output engines for exception reporting and data export.

## Features

- **Modular Ingestion Engines**: ServiceNow, Physical Audits, Azure, RVTools
- **ServiceNow CMDB Compatibility**: Maintains schema structure for seamless integration
- **Cross-Source Correlation**: Intelligent entity matching across data sources
- **Data Quality Reporting**: Comprehensive exception and quality reports
- **Web-Based Interface**: Modern Plotly Dash GUI mimicking PowerShell application

## MVP Architecture

### Ingestion Engines
- **ServiceNow Engine**: Process CMDB exports (CSV format)
- **Physical Audit Engine**: Process data center audit spreadsheets
- **Azure Engine**: Process Azure resource exports and cost reports
- **RVTools Engine**: Process VMware RVTools Excel exports with VLAN extraction

### Core Features
- Field mapping with drag-and-drop interface
- Real-time processing progress
- Exception reporting and data quality metrics
- Template save/load functionality
- PostgreSQL database with ServiceNow-compatible schema

## Quick Start

### Prerequisites
- Python 3.9+
- PostgreSQL database
- Required Python packages (see requirements.txt)

### Installation

1. Clone the repository:
```bash
git clone https://github.com/your-org/pike-island.git
cd pike-island
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Set up environment variables:
```bash
export DATABASE_URL="postgresql://user:password@localhost:5432/pike_island"
export DEBUG=True
```

4. Initialize the database:
```python
from database.models import DatabaseManager
db = DatabaseManager()
db.connect()
db.create_tables()
```

5. Run the application:
```bash
python app.py
```

6. Open your browser to `http://localhost:8050`

## Usage

### File Upload
1. Select data source type (ServiceNow, RVTools, Azure, Physical Audit)
2. Drag and drop or select files
3. Configure field mappings
4. Set database connection details
5. Process data

### Field Mapping
The interface provides dropdown selectors for mapping source fields to Pike Island schema fields:

- **Compute**: CPU cores, RAM, storage, datacenter, cluster, host
- **Network**: IP address, VLAN ID, subnet, CIDR
- **Hardware**: Row, rack, RU, chassis
- **Application**: Environment, applications, database, OS
- **Contacts**: Technical and business managers

### Templates
Save and load field mapping templates for consistent processing of similar data sources.

## Data Sources

### RVTools
Processes VMware RVTools Excel exports:
- vInfo worksheet for VM details
- vPort worksheet for VLAN information
- Automatic VLAN extraction from network names when vPort is unavailable

### ServiceNow
Handles ServiceNow CMDB exports:
- CSV format support
- sys_id and CI class validation
- Relationship processing

### Azure
Processes Azure resource exports:
- CSV and JSON format support
- VM size to CPU/RAM mapping
- Resource group and subscription tracking

### Physical Audit
Handles data center audit spreadsheets:
- Rack location and RU position tracking
- Power consumption analysis
- Serial number and asset tag correlation

## Database Schema

Pike Island uses a ServiceNow-compatible PostgreSQL schema:

- **cmdb_ci**: Configuration Items with compute, network, hardware, and application fields
- **cmdb_rel_ci**: CI relationships and dependencies
- **pike_data_sources**: Data source tracking and processing status
- **pike_processing_errors**: Error logging and data quality issues
- **pike_field_mappings**: Template storage for field mappings

## Configuration

### Environment Variables
- `DATABASE_URL`: PostgreSQL connection string
- `DEBUG`: Enable debug mode
- `HOST`: Application host (default: 0.0.0.0)
- `PORT`: Application port (default: 8050)
- `MAX_FILE_SIZE_MB`: Maximum upload file size
- `CONFIDENCE_THRESHOLD`: Entity correlation confidence threshold

### Field Mappings
Default field mappings are configured in `config/settings.py` and can be customized per data source.

## Development

### Project Structure
```
pike_island/
├── app.py                 # Main Dash application
├── requirements.txt       # Dependencies
├── setup.py              # Package setup
├── ingestion_engines/    # Data source processors
│   ├── base_engine.py
│   ├── rvtools_engine.py
│   ├── servicenow_engine.py
│   ├── azure_engine.py
│   └── physical_audit_engine.py
├── core/                 # Business logic
│   └── normalization.py
├── database/             # Data models
│   └── models.py
├── config/               # Configuration
│   └── settings.py
├── output_engines/       # Report generators
├── ui/                   # UI components
└── tests/               # Test suite
```

### Running Tests
```bash
pytest tests/
```

### Code Formatting
```bash
black .
flake8 .
```

## Roadmap

### Phase 1 (MVP - Months 1-6)
- ✅ Core ingestion engines
- ✅ Basic web interface
- ✅ Field mapping functionality
- ✅ Exception reporting
- ✅ ServiceNow schema compatibility

### Phase 2 (Production - Months 6+)
- [ ] ServiceNow API integration
- [ ] Machine learning entity matching
- [ ] Advanced analytics and reporting
- [ ] Multi-user support with RBAC
- [ ] Real-time synchronization

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Support

For questions and support, please contact the Pike Island development team.