"""
Azure Ingestion Engine
Processes Azure resource exports and cost reports
"""

import pandas as pd
from typing import Dict, Any, Optional
from .base_engine import BaseIngestionEngine
import logging
import json

logger = logging.getLogger(__name__)

class AzureEngine(BaseIngestionEngine):
    """
    Ingestion engine for Azure resource exports.
    Handles VM configurations, resource groups, and cost data.
    """
    
    def __init__(self):
        super().__init__("Azure Engine")
        self.resource_groups = {}
        self.cost_data = None
        
    def validate_file(self, file_path: str) -> bool:
        """Validate that the file is an Azure export"""
        try:
            if file_path.endswith('.csv'):
                # Check for Azure-specific columns
                df = pd.read_csv(file_path, nrows=5)
                azure_fields = ['resourceGroup', 'subscriptionId', 'location', 'type']
                has_azure_fields = any(field in df.columns for field in azure_fields)
                
                if not has_azure_fields:
                    self.add_warning("File does not appear to be an Azure export")
                    return False
                
            elif file_path.endswith('.json'):
                # Handle JSON exports from Azure CLI/PowerShell
                with open(file_path, 'r') as f:
                    data = json.load(f)
                    if not isinstance(data, list):
                        return False
            else:
                return False
            
            return True
            
        except Exception as e:
            self.add_error(f"File validation failed: {str(e)}")
            return False
    
    def parse_file(self, file_path: str) -> pd.DataFrame:
        """Parse Azure export file"""
        if file_path.endswith('.csv'):
            data = pd.read_csv(file_path)
        else:
            # JSON format
            with open(file_path, 'r') as f:
                json_data = json.load(f)
                data = pd.json_normalize(json_data)
        
        logger.info(f"Loaded {len(data)} Azure resources")
        
        # Extract resource groups
        if 'resourceGroup' in data.columns:
            self.resource_groups = data.groupby('resourceGroup').size().to_dict()
            logger.info(f"Found {len(self.resource_groups)} resource groups")
        
        # Filter for VMs and related resources
        if 'type' in data.columns:
            vm_types = [
                'Microsoft.Compute/virtualMachines',
                'Microsoft.Compute/virtualMachineScaleSets',
                'Microsoft.SqlDatabase/servers',
                'Microsoft.DBforMySQL/servers',
                'Microsoft.DBforPostgreSQL/servers'
            ]
            vm_data = data[data['type'].isin(vm_types)]
            logger.info(f"Filtered to {len(vm_data)} compute resources")
            return vm_data
        
        return data
    
    def map_fields(self, data: pd.DataFrame, field_mappings: Dict[str, str]) -> pd.DataFrame:
        """Map Azure fields to Pike Island schema"""
        mapped_data = pd.DataFrame()
        
        # Default Azure to Pike Island field mappings
        default_mappings = {
            'compute_name': 'name',
            'compute_cpu_cores': 'properties.hardwareProfile.vmSize',
            'primary_ip_address': 'properties.networkProfile.networkInterfaces[0].properties.ipConfigurations[0].properties.privateIPAddress',
            'os': 'properties.storageProfile.osDisk.osType',
            'environment': 'tags.environment',
            'datacenter': 'location',
            'cluster': 'resourceGroup',
            'azure_resource_id': 'id',
            'azure_subscription': 'subscriptionId',
            'azure_resource_type': 'type'
        }
        
        # Override with user-provided mappings
        if field_mappings:
            default_mappings.update(field_mappings)
        
        # Apply mappings
        for pike_field, azure_field in default_mappings.items():
            if '.' in azure_field or '[' in azure_field:
                # Handle nested fields
                mapped_data[pike_field] = self._extract_nested_field(data, azure_field)
            elif azure_field in data.columns:
                mapped_data[pike_field] = data[azure_field]
            else:
                mapped_data[pike_field] = None
        
        # Map VM size to CPU/RAM if possible
        if 'properties.hardwareProfile.vmSize' in data.columns:
            mapped_data = self._map_vm_sizes(mapped_data, data['properties.hardwareProfile.vmSize'])
        
        # Add metadata
        mapped_data['data_source'] = 'Azure'
        mapped_data['import_timestamp'] = pd.Timestamp.now()
        
        return mapped_data
    
    def _extract_nested_field(self, data: pd.DataFrame, field_path: str) -> pd.Series:
        """Extract nested field from JSON-normalized data"""
        try:
            # Simple extraction for demonstration - in production would be more robust
            if field_path in data.columns:
                return data[field_path]
            
            # Try to extract from nested structure
            parts = field_path.replace('[', '.').replace(']', '').split('.')
            result = data
            for part in parts:
                if part in result.columns:
                    result = result[part]
                else:
                    return pd.Series([None] * len(data))
            return result
        except:
            return pd.Series([None] * len(data))
    
    def _map_vm_sizes(self, mapped_data: pd.DataFrame, vm_sizes: pd.Series) -> pd.DataFrame:
        """Map Azure VM sizes to CPU and RAM values"""
        # Common Azure VM size mappings (subset for demonstration)
        size_mappings = {
            'Standard_B1s': {'cpu': 1, 'ram': 1},
            'Standard_B2s': {'cpu': 2, 'ram': 4},
            'Standard_D2s_v3': {'cpu': 2, 'ram': 8},
            'Standard_D4s_v3': {'cpu': 4, 'ram': 16},
            'Standard_D8s_v3': {'cpu': 8, 'ram': 32},
            'Standard_E2s_v3': {'cpu': 2, 'ram': 16},
            'Standard_E4s_v3': {'cpu': 4, 'ram': 32},
            'Standard_F2s_v2': {'cpu': 2, 'ram': 4},
            'Standard_F4s_v2': {'cpu': 4, 'ram': 8}
        }
        
        for idx, size in vm_sizes.items():
            if size in size_mappings:
                if pd.isna(mapped_data.loc[idx, 'compute_cpu_cores']):
                    mapped_data.loc[idx, 'compute_cpu_cores'] = size_mappings[size]['cpu']
                if pd.isna(mapped_data.loc[idx, 'compute_ram']):
                    mapped_data.loc[idx, 'compute_ram'] = size_mappings[size]['ram'] * 1024  # Convert to MB
        
        return mapped_data
    
    def validate_data(self, data: pd.DataFrame) -> Dict[str, Any]:
        """Validate Azure data"""
        validation_results = {
            'total_records': len(data),
            'valid_records': 0,
            'issues': []
        }
        
        valid_count = 0
        for idx, row in data.iterrows():
            issues = []
            
            # Check for required fields
            if pd.isna(row.get('compute_name')):
                issues.append(f"Row {idx}: Missing resource name")
            
            # Validate Azure resource ID format
            resource_id = row.get('azure_resource_id')
            if pd.notna(resource_id):
                if not str(resource_id).startswith('/subscriptions/'):
                    issues.append(f"Row {idx}: Invalid Azure resource ID format")
            
            # Validate location
            location = row.get('datacenter')
            if pd.notna(location):
                valid_locations = [
                    'eastus', 'westus', 'centralus', 'northeurope', 
                    'westeurope', 'eastasia', 'southeastasia'
                ]
                if location not in valid_locations:
                    self.add_warning(f"Row {idx}: Uncommon Azure location: {location}")
            
            if not issues:
                valid_count += 1
            else:
                validation_results['issues'].extend(issues)
        
        validation_results['valid_records'] = valid_count
        validation_results['validation_rate'] = (valid_count / len(data)) * 100 if len(data) > 0 else 0
        
        return validation_results