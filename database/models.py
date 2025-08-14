"""
Database Models
ServiceNow-compatible schema for Pike Island
"""

from datetime import datetime
import os
from typing import Optional

try:
    from sqlalchemy import Column, Integer, String, DateTime, Float, Boolean, Text, ForeignKey
    from sqlalchemy.ext.declarative import declarative_base
    from sqlalchemy.orm import relationship, sessionmaker
    from sqlalchemy import create_engine
    SQLALCHEMY_AVAILABLE = True
    Base = declarative_base()
except ImportError:
    print("⚠️  SQLAlchemy not available - database features disabled")
    SQLALCHEMY_AVAILABLE = False
    
    # Create mock classes for offline mode
    class MockBase:
        pass
    
    # Mock SQLAlchemy components
    def Column(*args, **kwargs): pass
    def Integer(*args, **kwargs): pass
    def String(*args, **kwargs): pass
    def DateTime(*args, **kwargs): pass
    def Float(*args, **kwargs): pass
    def Boolean(*args, **kwargs): pass
    def Text(*args, **kwargs): pass
    def ForeignKey(*args, **kwargs): pass
    def relationship(*args, **kwargs): pass
    
    Base = MockBase

if SQLALCHEMY_AVAILABLE:
    class ConfigurationItem(Base):
        """
        Base CI class - ServiceNow CMDB compatible
        """
        __tablename__ = 'cmdb_ci'
    
    sys_id = Column(String(32), primary_key=True)
    name = Column(String(255), nullable=False)
    sys_class_name = Column(String(100))
    state = Column(String(50), default='In use')
    operational_status = Column(String(50), default='Operational')
    
    # Compute fields
    compute_cpu_cores = Column(Integer)
    compute_ram = Column(Integer)  # MB
    compute_storage = Column(Integer)  # MB
    
    # Network fields
    primary_ip_address = Column(String(15))
    primary_vlan_id = Column(String(50))
    subnet = Column(String(18))
    subnet_mask = Column(String(15))
    cidr = Column(String(18))
    
    # Hardware fields
    row = Column(String(50))
    rack = Column(String(50))
    ru = Column(Integer)
    chassis = Column(String(100))
    serial_number = Column(String(100))
    asset_tag = Column(String(100))
    
    # Location/Infrastructure
    datacenter = Column(String(100))
    cluster = Column(String(100))
    host = Column(String(255))
    cpu_model = Column(String(255))
    host_model = Column(String(255))
    
    # Application fields
    environment = Column(String(50))
    technical_application = Column(String(255))
    business_application = Column(String(255))
    database = Column(String(255))
    os = Column(String(100))
    
    # Contact fields
    technical_manager = Column(String(255))
    business_manager = Column(String(255))
    technical_manager_email = Column(String(255))
    business_manager_email = Column(String(255))
    
    # Data source tracking
    data_source = Column(String(50))
    import_timestamp = Column(DateTime, default=datetime.utcnow)
    confidence_score = Column(Float, default=0.0)
    
    # ServiceNow compatibility
    sys_created_on = Column(DateTime, default=datetime.utcnow)
    sys_updated_on = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    sys_created_by = Column(String(100), default='pike_island')
    sys_updated_by = Column(String(100), default='pike_island')
    
    def __repr__(self):
        return f"<CI(name='{self.name}', class='{self.sys_class_name}', source='{self.data_source}')>"

class CIRelationship(Base):
    """
    CI Relationships - ServiceNow compatible
    """
    __tablename__ = 'cmdb_rel_ci'
    
    sys_id = Column(String(32), primary_key=True)
    parent = Column(String(32), ForeignKey('cmdb_ci.sys_id'))
    child = Column(String(32), ForeignKey('cmdb_ci.sys_id'))
    type = Column(String(100))  # 'Runs on::Runs', 'Contains::Contained by', etc.
    
    # Data tracking
    data_source = Column(String(50))
    confidence_score = Column(Float, default=0.0)
    sys_created_on = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    parent_ci = relationship("ConfigurationItem", foreign_keys=[parent])
    child_ci = relationship("ConfigurationItem", foreign_keys=[child])
    
    def __repr__(self):
        return f"<Relationship(parent='{self.parent}', child='{self.child}', type='{self.type}')>"

class DataSource(Base):
    """
    Track data sources and their processing status
    """
    __tablename__ = 'pike_data_sources'
    
    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)
    source_type = Column(String(50))  # 'rvtools', 'servicenow', 'azure', 'physical_audit'
    file_path = Column(String(500))
    file_size = Column(Integer)
    
    # Processing status
    status = Column(String(50), default='pending')  # pending, processing, completed, failed
    total_records = Column(Integer, default=0)
    processed_records = Column(Integer, default=0)
    valid_records = Column(Integer, default=0)
    error_count = Column(Integer, default=0)
    
    # Timestamps
    started_at = Column(DateTime)
    completed_at = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f"<DataSource(name='{self.name}', type='{self.source_type}', status='{self.status}')>"

class ProcessingError(Base):
    """
    Track processing errors and data quality issues
    """
    __tablename__ = 'pike_processing_errors'
    
    id = Column(Integer, primary_key=True)
    data_source_id = Column(Integer, ForeignKey('pike_data_sources.id'))
    error_type = Column(String(100))  # 'validation', 'mapping', 'correlation'
    severity = Column(String(20), default='error')  # 'error', 'warning', 'info'
    message = Column(Text)
    row_number = Column(Integer)
    field_name = Column(String(100))
    
    # Resolution tracking
    resolved = Column(Boolean, default=False)
    resolution_notes = Column(Text)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationship
    data_source = relationship("DataSource")
    
    def __repr__(self):
        return f"<ProcessingError(type='{self.error_type}', severity='{self.severity}')>"

class FieldMapping(Base):
    """
    Store field mapping templates
    """
    __tablename__ = 'pike_field_mappings'
    
    id = Column(Integer, primary_key=True)
    template_name = Column(String(100), nullable=False)
    source_type = Column(String(50), nullable=False)
    pike_field = Column(String(100), nullable=False)
    source_field = Column(String(100), nullable=False)
    is_required = Column(Boolean, default=False)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    created_by = Column(String(100))
    
    def __repr__(self):
        return f"<FieldMapping(template='{self.template_name}', {self.pike_field}={self.source_field})>"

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
            print("❌ SQLAlchemy not available - cannot connect to database")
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
            
        try:
            Base.metadata.create_all(self.engine)
            return True
        except Exception as e:
            print(f"Failed to create tables: {e}")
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
        session = self.get_session()
        try:
            # Generate sys_id if not provided
            if 'sys_id' not in ci_data:
                import uuid
                ci_data['sys_id'] = uuid.uuid4().hex
            
            ci = ConfigurationItem(**ci_data)
            session.add(ci)
            session.commit()
            return ci.sys_id
        except Exception as e:
            session.rollback()
            raise e
        finally:
            session.close()
    
    def save_data_source(self, source_data: dict) -> int:
        """Save data source record"""
        session = self.get_session()
        try:
            source = DataSource(**source_data)
            session.add(source)
            session.commit()
            return source.id
        except Exception as e:
            session.rollback()
            raise e
        finally:
            session.close()
    
    def save_processing_error(self, error_data: dict) -> int:
        """Save processing error"""
        session = self.get_session()
        try:
            error = ProcessingError(**error_data)
            session.add(error)
            session.commit()
            return error.id
        except Exception as e:
            session.rollback()
            raise e
        finally:
            session.close()
    
    def get_field_mappings(self, template_name: str, source_type: str) -> dict:
        """Get field mappings for a template"""
        session = self.get_session()
        try:
            mappings = session.query(FieldMapping).filter(
                FieldMapping.template_name == template_name,
                FieldMapping.source_type == source_type
            ).all()
            
            return {mapping.pike_field: mapping.source_field for mapping in mappings}
        finally:
            session.close()
    
    def save_field_mappings(self, template_name: str, source_type: str, mappings: dict, created_by: str = 'user'):
        """Save field mappings template"""
        session = self.get_session()
        try:
            # Delete existing mappings for this template
            session.query(FieldMapping).filter(
                FieldMapping.template_name == template_name,
                FieldMapping.source_type == source_type
            ).delete()
            
            # Add new mappings
            for pike_field, source_field in mappings.items():
                mapping = FieldMapping(
                    template_name=template_name,
                    source_type=source_type,
                    pike_field=pike_field,
                    source_field=source_field,
                    created_by=created_by
                )
                session.add(mapping)
            
            session.commit()
        except Exception as e:
            session.rollback()
            raise e
        finally:
            session.close()

else:
    # Create mock classes when SQLAlchemy is not available
    class ConfigurationItem:
        def __init__(self, **kwargs):
            for key, value in kwargs.items():
                setattr(self, key, value)
    
    class CIRelationship:
        def __init__(self, **kwargs):
            for key, value in kwargs.items():
                setattr(self, key, value)
    
    class DataSource:
        def __init__(self, **kwargs):
            for key, value in kwargs.items():
                setattr(self, key, value)
    
    class ProcessingError:
        def __init__(self, **kwargs):
            for key, value in kwargs.items():
                setattr(self, key, value)
    
    class FieldMapping:
        def __init__(self, **kwargs):
            for key, value in kwargs.items():
                setattr(self, key, value)