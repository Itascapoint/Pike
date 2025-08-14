"""
Configuration settings for Pike Island
"""

import os
from typing import Dict, Any

class Settings:
    """Application settings"""
    
    # Database settings
    DATABASE_URL = os.getenv('DATABASE_URL', 'postgresql://user:password@192.168.1.214:5432/pike_island')
    
    # Application settings
    DEBUG = os.getenv('DEBUG', 'False').lower() == 'true'
    HOST = os.getenv('HOST', '0.0.0.0')
    PORT = int(os.getenv('PORT', 8050))
    
    # Data processing settings
    MAX_FILE_SIZE_MB = int(os.getenv('MAX_FILE_SIZE_MB', 500))
    CONFIDENCE_THRESHOLD = float(os.getenv('CONFIDENCE_THRESHOLD', 0.7))
    
    # ServiceNow compatibility
    SERVICENOW_URL = os.getenv('SERVICENOW_URL', '')
    SERVICENOW_USER = os.getenv('SERVICENOW_USER', '')
    SERVICENOW_PASSWORD = os.getenv('SERVICENOW_PASSWORD', '')
    
    # Azure settings (for future API integration)
    AZURE_TENANT_ID = os.getenv('AZURE_TENANT_ID', '')
    AZURE_CLIENT_ID = os.getenv('AZURE_CLIENT_ID', '')
    AZURE_CLIENT_SECRET = os.getenv('AZURE_CLIENT_SECRET', '')
    
    # Logging settings
    LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')
    LOG_FILE = os.getenv('LOG_FILE', 'pike_island.log')
    
    @classmethod
    def to_dict(cls) -> Dict[str, Any]:
        """Convert settings to dictionary"""
        return {
            key: value for key, value in cls.__dict__.items()
            if not key.startswith('_') and not callable(value)
        }

# Field mapping templates
FIELD_MAPPINGS = {
    'rvtools': {
        'compute_name': 'VM',
        'compute_cpu_cores': 'CPUs',
        'compute_ram': 'Memory',
        'compute_storage': 'Provisioned MB',
        'datacenter': 'Datacenter',
        'cluster': 'Cluster',
        'host': 'Host',
        'primary_ip_address': 'Primary IP Address',
        'primary_vlan_id': 'VLAN (Extracted)',
        'os': 'OS according to the configuration file'
    },
    'servicenow': {
        'compute_name': 'name',
        'compute_cpu_cores': 'cpu_count',
        'compute_ram': 'ram',
        'primary_ip_address': 'ip_address',
        'os': 'os',
        'environment': 'environment',
        'servicenow_sys_id': 'sys_id',
        'servicenow_class': 'sys_class_name'
    },
    'azure': {
        'compute_name': 'name',
        'datacenter': 'location',
        'cluster': 'resourceGroup',
        'azure_resource_id': 'id',
        'azure_subscription': 'subscriptionId',
        'azure_resource_type': 'type'
    },
    'physical_audit': {
        'compute_name': 'hostname',
        'row': 'row',
        'rack': 'rack',
        'ru': 'rack_position',
        'chassis': 'chassis',
        'serial_number': 'serial_number',
        'asset_tag': 'asset_tag',
        'manufacturer': 'manufacturer',
        'model': 'model'
    }
}

# Data validation rules
VALIDATION_RULES = {
    'required_fields': {
        'all': ['compute_name'],
        'rvtools': ['compute_name', 'datacenter'],
        'servicenow': ['compute_name', 'servicenow_sys_id'],
        'azure': ['compute_name', 'azure_resource_id'],
        'physical_audit': ['serial_number']
    },
    'field_formats': {
        'primary_ip_address': r'^(?:[0-9]{1,3}\.){3}[0-9]{1,3}$',
        'servicenow_sys_id': r'^[a-f0-9]{32}$',
        'azure_resource_id': r'^/subscriptions/[a-f0-9-]{36}/',
        'email': r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    }
}