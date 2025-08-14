"""
Offline Database Models - Mock classes when SQLAlchemy is unavailable
"""

from datetime import datetime
import os
from typing import Optional

class MockBase:
    """Mock base class for offline mode"""
    pass

class ConfigurationItem(MockBase):
    """Mock CI class for offline mode"""
    def __init__(self, **kwargs):
        for key, value in kwargs.items():
            setattr(self, key, value)
    
    def __repr__(self):
        name = getattr(self, 'name', 'Unknown')
        return f"<MockCI(name='{name}')>"

class CIRelationship(MockBase):
    """Mock relationship class for offline mode"""
    def __init__(self, **kwargs):
        for key, value in kwargs.items():
            setattr(self, key, value)

class DataSource(MockBase):
    """Mock data source class for offline mode"""
    def __init__(self, **kwargs):
        for key, value in kwargs.items():
            setattr(self, key, value)

class ProcessingError(MockBase):
    """Mock processing error class for offline mode"""
    def __init__(self, **kwargs):
        for key, value in kwargs.items():
            setattr(self, key, value)

class FieldMapping(MockBase):
    """Mock field mapping class for offline mode"""
    def __init__(self, **kwargs):
        for key, value in kwargs.items():
            setattr(self, key, value)

class DatabaseManager:
    """
    Mock Database Manager for offline mode
    """
    
    def __init__(self, database_url: Optional[str] = None):
        self.database_url = database_url
        self.offline_mode = True
        print("⚠️  Running in offline mode - no database operations available")
    
    def connect(self) -> bool:
        """Mock connection - always returns False in offline mode"""
        return False
    
    def create_tables(self) -> bool:
        """Mock table creation - always returns False in offline mode"""
        return False
    
    def get_session(self):
        """Mock session - always returns None in offline mode"""
        return None
    
    def save_ci(self, ci_data: dict) -> str:
        """Mock save CI - returns generated ID"""
        import uuid
        return uuid.uuid4().hex
    
    def save_data_source(self, source_data: dict) -> int:
        """Mock save data source - returns generated ID"""
        import random
        return random.randint(1, 1000)
    
    def save_processing_error(self, error_data: dict) -> int:
        """Mock save processing error - returns generated ID"""
        import random
        return random.randint(1, 1000)
    
    def get_field_mappings(self, template_name: str, source_type: str) -> dict:
        """Mock get field mappings - returns empty dict"""
        return {}
    
    def save_field_mappings(self, template_name: str, source_type: str, mappings: dict, created_by: str = 'user'):
        """Mock save field mappings - does nothing"""
        pass

# Make the classes available at module level
Base = MockBase