"""
Database package for Pike Island
ServiceNow-compatible schema with offline mode support
"""

# Use the simple models that work in both online and offline modes
from .models_simple import (
    Base,
    ConfigurationItem,
    CIRelationship,
    DataSource,
    ProcessingError,
    FieldMapping,
    DatabaseManager
)

__all__ = [
    'Base',
    'ConfigurationItem', 
    'CIRelationship',
    'DataSource',
    'ProcessingError',
    'FieldMapping',
    'DatabaseManager'
]