"""
ServiceNow Ingestion Engine
Processes ServiceNow CMDB exports (CSV format for MVP)
"""

import pandas as pd
from typing import Dict, Any
import re
from .base_engine import BaseIngestionEngine
import logging

logger = logging.getLogger(__name__)

class ServiceNowEngine(BaseIngestionEngine):
    """
    Ingestion engine for ServiceNow CMDB exports.
    MVP: Handles CSV exports
    Future: Direct API integration
    """
    
    def __init__(self):
        super().__init__("ServiceNow Engine")
        self.ci_relationships = []
        
    def validate_file(self, file_path: str) -> bool:
        """Validate that the file is a ServiceNow export"""
        try:
            if not file_path.endswith('.csv'):
                self.add_warning("Expected CSV format for ServiceNow export")
                return False
            
            # Try to read the file and check for ServiceNow-specific columns
            df = pd.read_csv(file_path, nrows=5)
            
            # Check for common ServiceNow fields
            servicenow_fields = ['sys_id', 'name', 'sys_class_name']
            has_sn_fields = any(field in df.columns for field in servicenow_fields)
            
            if not has_sn_fields:
                self.add_warning("File does not appear to be a ServiceNow export")
            
            return True
            
        except Exception as e:
            self.add_error(f"File validation failed: {str(e)}")
            return False
    
    def parse_file(self, file_path: str) -> pd.DataFrame:
        """Parse ServiceNow CSV export"""
        data = pd.read_csv(file_path)
        logger.info(f"Loaded {len(data)} CIs from ServiceNow export")
        
        # Process relationships if present
        if 'parent' in data.columns or 'relationship_type' in data.columns:
            self.extract_relationships(data)
        
        return data
    
    def extract_relationships(self, data: pd.DataFrame) -> None:
        """Extract CI relationships from ServiceNow data"""
        for _, row in data.iterrows():
            if pd.notna(row.get('parent')):
                self.ci_relationships.append({
                    'child': row.get('sys_id'),
                    'parent': row.get('parent'),
                    'type': row.get('relationship_type', 'Parent-Child')
                })
        
        logger.info(f"Extracted {len(self.ci_relationships)} CI relationships")
    
    def map_fields(self, data: pd.DataFrame, field_mappings: Dict[str, str]) -> pd.DataFrame:
        """Map ServiceNow fields to Pike Island schema"""
        mapped_data = pd.DataFrame()
        
        # Default ServiceNow to Pike Island field mappings
        default_mappings = {
            'compute_name': 'name',
            'compute_cpu_cores': 'cpu_count',
            'compute_ram': 'ram',
            'compute_storage': 'disk_space',
            'primary_ip_address': 'ip_address',
            'os': 'os',
            'environment': 'environment',
            'technical_application': 'u_technical_application',
            'business_application': 'u_business_application',
            'technical_manager': 'managed_by',
            'servicenow_sys_id': 'sys_id',
            'servicenow_class': 'sys_class_name'
        }
        
        # Override with user-provided mappings
        if field_mappings:
            default_mappings.update(field_mappings)
        
        # Apply mappings
        for pike_field, sn_field in default_mappings.items():
            if sn_field in data.columns:
                mapped_data[pike_field] = data[sn_field]
            else:
                mapped_data[pike_field] = None
        
        # Add metadata
        mapped_data['data_source'] = 'ServiceNow'
        mapped_data['import_timestamp'] = pd.Timestamp.now()
        
        return mapped_data
    
    def validate_data(self, data: pd.DataFrame) -> Dict[str, Any]:
        """Validate ServiceNow data"""
        validation_results = {
            'total_records': len(data),
            'valid_records': 0,
            'issues': []
        }
        
        valid_count = 0
        for idx, row in data.iterrows():
            issues = []
            
            # Validate sys_id format (32-character hexadecimal)
            sys_id = row.get('servicenow_sys_id')
            if pd.notna(sys_id):
                if not re.match(r'^[a-f0-9]{32}$', str(sys_id)):
                    issues.append(f"Row {idx}: Invalid sys_id format: {sys_id}")
            
            # Check for required fields
            if pd.isna(row.get('compute_name')):
                issues.append(f"Row {idx}: Missing CI name")
            
            # Validate CI class
            ci_class = row.get('servicenow_class')
            valid_classes = [
                'cmdb_ci_server', 'cmdb_ci_vm', 'cmdb_ci_app_server',
                'cmdb_ci_database', 'cmdb_ci_service', 'cmdb_ci_linux_server',
                'cmdb_ci_win_server'
            ]
            if pd.notna(ci_class) and ci_class not in valid_classes:
                self.add_warning(f"Row {idx}: Unknown CI class: {ci_class}")
            
            if not issues:
                valid_count += 1
            else:
                validation_results['issues'].extend(issues)
        
        validation_results['valid_records'] = valid_count
        validation_results['validation_rate'] = (valid_count / len(data)) * 100 if len(data) > 0 else 0
        
        return validation_results