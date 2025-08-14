"""
RVTools Ingestion Engine
Processes VMware RVTools Excel exports with VLAN extraction
"""

import pandas as pd
from typing import Dict, Any, Optional
import re
from .base_engine import BaseIngestionEngine
import logging

logger = logging.getLogger(__name__)

class RVToolsEngine(BaseIngestionEngine):
    """
    Ingestion engine for RVTools Excel exports.
    Handles vInfo, vPort, vDisk, vCluster, vHost, and other worksheets.
    """
    
    def __init__(self):
        super().__init__("RVTools Engine")
        self.vinfo_data = None
        self.vport_data = None
        self.vlan_mappings = {}
        
    def validate_file(self, file_path: str) -> bool:
        """Validate that the file is an RVTools export"""
        try:
            # Check if it's an Excel file
            if not file_path.endswith(('.xlsx', '.xls')):
                return False
            
            # Check for required worksheets
            excel_file = pd.ExcelFile(file_path)
            required_sheets = ['vInfo']
            
            for sheet in required_sheets:
                if sheet not in excel_file.sheet_names:
                    self.add_error(f"Missing required worksheet: {sheet}")
                    return False
            
            return True
        except Exception as e:
            self.add_error(f"File validation failed: {str(e)}")
            return False
    
    def parse_file(self, file_path: str) -> pd.DataFrame:
        """Parse RVTools Excel file"""
        excel_file = pd.ExcelFile(file_path)
        
        # Read vInfo sheet (main VM information)
        self.vinfo_data = pd.read_excel(excel_file, sheet_name='vInfo')
        logger.info(f"Loaded {len(self.vinfo_data)} VMs from vInfo")
        
        # Read vPort sheet if available (for VLAN information)
        if 'vPort' in excel_file.sheet_names:
            self.vport_data = pd.read_excel(excel_file, sheet_name='vPort')
            self.extract_vlans()
        else:
            logger.warning("vPort worksheet not found, attempting VLAN extraction from network names")
            self.extract_vlans_from_network_names()
        
        # Enhance vInfo data with VLAN information
        self.vinfo_data['VLAN (Extracted)'] = self.vinfo_data['VM'].map(self.vlan_mappings)
        
        return self.vinfo_data
    
    def extract_vlans(self) -> None:
        """Extract VLAN mappings from vPort data"""
        if self.vport_data is None or self.vport_data.empty:
            self.extract_vlans_from_network_names()
            return
        
        # Create port group to VLAN mapping
        port_group_to_vlan = {}
        for _, row in self.vport_data.iterrows():
            if pd.notna(row.get('Port Group')) and pd.notna(row.get('VLAN')):
                port_group_to_vlan[row['Port Group']] = row['VLAN']
        
        # Map VLANs to VMs
        for _, vm in self.vinfo_data.iterrows():
            vm_name = vm.get('VM')
            if not vm_name:
                continue
            
            vm_vlans = []
            # Check Network #1 through Network #8
            for i in range(1, 9):
                network_field = f'Network #{i}'
                if network_field in vm and pd.notna(vm[network_field]):
                    network_value = vm[network_field]
                    if network_value in port_group_to_vlan:
                        vm_vlans.append(str(port_group_to_vlan[network_value]))
            
            if vm_vlans:
                self.vlan_mappings[vm_name] = ', '.join(set(vm_vlans))
        
        logger.info(f"Mapped VLANs for {len(self.vlan_mappings)} VMs using vPort data")
    
    def extract_vlans_from_network_names(self) -> None:
        """Extract VLANs from network names when vPort is not available"""
        vlan_pattern = re.compile(r'VLAN[_-]?(\d+)', re.IGNORECASE)
        
        for _, vm in self.vinfo_data.iterrows():
            vm_name = vm.get('VM')
            if not vm_name:
                continue
            
            vm_vlans = []
            # Check Network #1 through Network #8
            for i in range(1, 9):
                network_field = f'Network #{i}'
                if network_field in vm and pd.notna(vm[network_field]):
                    match = vlan_pattern.search(str(vm[network_field]))
                    if match:
                        vm_vlans.append(match.group(1))
            
            if vm_vlans:
                self.vlan_mappings[vm_name] = ', '.join(set(vm_vlans))
        
        logger.info(f"Extracted VLANs for {len(self.vlan_mappings)} VMs from network names")
    
    def map_fields(self, data: pd.DataFrame, field_mappings: Dict[str, str]) -> pd.DataFrame:
        """Map RVTools fields to Pike Island schema"""
        mapped_data = pd.DataFrame()
        
        # Default RVTools to Pike Island field mappings
        default_mappings = {
            'compute_name': 'VM',
            'compute_cpu_cores': 'CPUs',
            'compute_ram': 'Memory',
            'compute_storage': 'Provisioned MB',
            'datacenter': 'Datacenter',
            'cluster': 'Cluster',
            'host': 'Host',
            'primary_ip_address': 'Primary IP Address',
            'primary_vlan_id': 'VLAN (Extracted)',
            'os': 'OS according to the configuration file',
            'environment': 'Folder'
        }
        
        # Override with user-provided mappings
        if field_mappings:
            default_mappings.update(field_mappings)
        
        # Apply mappings
        for pike_field, rvtools_field in default_mappings.items():
            if rvtools_field in data.columns:
                mapped_data[pike_field] = data[rvtools_field]
            else:
                self.add_warning(f"RVTools field '{rvtools_field}' not found for mapping to '{pike_field}'")
                mapped_data[pike_field] = None
        
        # Add metadata
        mapped_data['data_source'] = 'RVTools'
        mapped_data['import_timestamp'] = pd.Timestamp.now()
        
        return mapped_data
    
    def validate_data(self, data: pd.DataFrame) -> Dict[str, Any]:
        """Validate RVTools data"""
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
                issues.append(f"Row {idx}: Missing VM name")
            
            # Validate IP address format
            ip = row.get('primary_ip_address')
            if pd.notna(ip) and not self._is_valid_ip(str(ip)):
                issues.append(f"Row {idx}: Invalid IP address format: {ip}")
            
            # Validate numeric fields
            for field in ['compute_cpu_cores', 'compute_ram']:
                value = row.get(field)
                if pd.notna(value):
                    try:
                        float(value)
                    except (ValueError, TypeError):
                        issues.append(f"Row {idx}: Invalid numeric value for {field}: {value}")
            
            if not issues:
                valid_count += 1
            else:
                validation_results['issues'].extend(issues)
        
        validation_results['valid_records'] = valid_count
        validation_results['validation_rate'] = (valid_count / len(data)) * 100 if len(data) > 0 else 0
        
        return validation_results
    
    def _is_valid_ip(self, ip: str) -> bool:
        """Validate IP address format"""
        parts = ip.split('.')
        if len(parts) != 4:
            return False
        try:
            return all(0 <= int(part) <= 255 for part in parts)
        except (ValueError, TypeError):
            return False