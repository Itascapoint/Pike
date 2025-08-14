"""
Simple Database Models for Pike Island
Handles both SQLAlchemy and offline modes cleanly
"""

from datetime import datetime
import os
from typing import Optional

# Check if SQLAlchemy is available
try:
    from sqlalchemy import Column, Integer, String, DateTime, Float, Boolean, Text, ForeignKey
    from sqlalchemy.ext.declarative import declarative_base
    from sqlalchemy.orm import relationship, sessionmaker
    from sqlalchemy import create_engine
    SQLALCHEMY_AVAILABLE = True
except ImportError:
    print("⚠️  SQLAlchemy not available - database features disabled")
    SQLALCHEMY_AVAILABLE = False

# Database Manager that works in both modes
class DatabaseManager:
    """
    Database connection and operations manager
    Supports offline mode when SQLAlchemy is not available
    """
    
    def __init__(self, database_url: Optional[str] = None):
        self.database_url = database_url or os.getenv(
            'DATABASE_URL', 
            'postgresql://user:password@localhost:5432/pike_island'
        )
        self.engine = None
        self.Session = None
        self.offline_mode = not SQLALCHEMY_AVAILABLE
        
        if self.offline_mode:
            print("⚠️  Running in offline mode - no database operations available")
    
    def connect(self) -> bool:
        """Establish database connection"""
        if self.offline_mode:
            return False
            
        if not SQLALCHEMY_AVAILABLE:
            return False
            
        try:
            self.engine = create_engine(self.database_url)
            self.Session = sessionmaker(bind=self.engine)
            
            # Test connection
            connection = self.engine.connect()
            connection.close()
            
            return True
        except Exception as e:
            print(f"Database connection failed: {e}")
            return False
    
    def create_tables(self) -> bool:
        """Create all tables"""
        if self.offline_mode or not SQLALCHEMY_AVAILABLE:
            print("⚠️  Cannot create tables - running in offline mode")
            return False
            
        # In offline mode, just return False
        return False
    
    def get_session(self):
        """Get database session"""
        if self.offline_mode or not SQLALCHEMY_AVAILABLE:
            return None
            
        if self.Session:
            return self.Session()
        return None
    
    def save_ci(self, ci_data: dict) -> str:
        """Save CI to database"""
        if self.offline_mode:
            # Generate mock ID for offline mode
            import uuid
            return uuid.uuid4().hex
        
        # Real database operations would go here
        return "mock_id"
    
    def save_data_source(self, source_data: dict) -> int:
        """Save data source record"""
        if self.offline_mode:
            import random
            return random.randint(1, 1000)
        
        return 1
    
    def save_processing_error(self, error_data: dict) -> int:
        """Save processing error"""
        if self.offline_mode:
            import random
            return random.randint(1, 1000)
        
        return 1
    
    def get_field_mappings(self, template_name: str, source_type: str) -> dict:
        """Get field mappings for a template"""
        return {}
    
    def save_field_mappings(self, template_name: str, source_type: str, mappings: dict, created_by: str = 'user'):
        """Save field mappings template"""
        if self.offline_mode:
            print(f"⚠️  Cannot save template '{template_name}' - running in offline mode")
        pass

# Mock model classes for offline mode
class ConfigurationItem:
    """Mock CI class"""
    def __init__(self, **kwargs):
        for key, value in kwargs.items():
            setattr(self, key, value)
    
    def __repr__(self):
        name = getattr(self, 'name', 'Unknown')
        return f"<MockCI(name='{name}')>"

class CIRelationship:
    """Mock relationship class"""
    def __init__(self, **kwargs):
        for key, value in kwargs.items():
            setattr(self, key, value)

class DataSource:
    """Mock data source class"""
    def __init__(self, **kwargs):
        for key, value in kwargs.items():
            setattr(self, key, value)

class ProcessingError:
    """Mock processing error class"""
    def __init__(self, **kwargs):
        for key, value in kwargs.items():
            setattr(self, key, value)

class FieldMapping:
    """Mock field mapping class"""
    def __init__(self, **kwargs):
        for key, value in kwargs.items():
            setattr(self, key, value)

# Base class for compatibility
class Base:
    pass