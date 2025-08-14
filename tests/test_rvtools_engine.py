"""
Test cases for RVTools Ingestion Engine
"""

import pytest
import pandas as pd
from pathlib import Path
import tempfile
import os

from ingestion_engines.rvtools_engine import RVToolsEngine

class TestRVToolsEngine:
    
    def setup_method(self):
        """Set up test fixtures"""
        self.engine = RVToolsEngine()
        
    def create_test_excel_file(self, sheets_data):
        """Create a test Excel file with specified sheets"""
        temp_file = tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False)
        
        with pd.ExcelWriter(temp_file.name, engine='openpyxl') as writer:
            for sheet_name, data in sheets_data.items():
                df = pd.DataFrame(data)
                df.to_excel(writer, sheet_name=sheet_name, index=False)
        
        return temp_file.name
    
    def test_validate_file_valid_rvtools(self):
        """Test validation of valid RVTools file"""
        vinfo_data = {
            'VM': ['VM001', 'VM002'],
            'CPUs': [2, 4],
            'Memory': [4096, 8192],
            'Datacenter': ['DC1', 'DC1'],
            'Host': ['ESX001', 'ESX002']
        }
        
        test_file = self.create_test_excel_file({'vInfo': vinfo_data})
        
        try:
            assert self.engine.validate_file(test_file) == True
        finally:
            os.unlink(test_file)
    
    def test_validate_file_missing_vinfo(self):
        """Test validation fails when vInfo sheet is missing"""
        other_data = {
            'VM': ['VM001'],
            'CPUs': [2]
        }
        
        test_file = self.create_test_excel_file({'vDisk': other_data})
        
        try:
            assert self.engine.validate_file(test_file) == False
            assert len(self.engine.errors) > 0
        finally:
            os.unlink(test_file)
    
    def test_parse_file_with_vport(self):
        """Test parsing RVTools file with vPort sheet"""
        vinfo_data = {
            'VM': ['VM001', 'VM002'],
            'CPUs': [2, 4],
            'Memory': [4096, 8192],
            'Network #1': ['VLAN-100', 'VLAN-200'],
            'Primary IP Address': ['192.168.1.10', '192.168.2.10']
        }
        
        vport_data = {
            'Port Group': ['VLAN-100', 'VLAN-200'],
            'VLAN': [100, 200]
        }
        
        test_file = self.create_test_excel_file({
            'vInfo': vinfo_data,
            'vPort': vport_data
        })
        
        try:
            result = self.engine.parse_file(test_file)
            
            assert len(result) == 2
            assert 'VLAN (Extracted)' in result.columns
            assert len(self.engine.vlan_mappings) > 0
        finally:
            os.unlink(test_file)
    
    def test_extract_vlans_from_network_names(self):
        """Test VLAN extraction from network names when vPort is unavailable"""
        vinfo_data = {
            'VM': ['VM001', 'VM002', 'VM003'],
            'Network #1': ['VLAN-100', 'VLAN_200', 'Production-VLAN300'],
            'Network #2': ['', 'VLAN-150', '']
        }
        
        test_file = self.create_test_excel_file({'vInfo': vinfo_data})
        
        try:
            result = self.engine.parse_file(test_file)
            
            assert 'VM001' in self.engine.vlan_mappings
            assert 'VM002' in self.engine.vlan_mappings
            assert 'VM003' in self.engine.vlan_mappings
            
            # Check extracted VLAN values
            assert '100' in self.engine.vlan_mappings['VM001']
            assert '200' in self.engine.vlan_mappings['VM002']
            assert '300' in self.engine.vlan_mappings['VM003']
        finally:
            os.unlink(test_file)
    
    def test_map_fields_default_mapping(self):
        """Test field mapping with default RVTools mappings"""
        test_data = pd.DataFrame({
            'VM': ['VM001', 'VM002'],
            'CPUs': [2, 4],
            'Memory': [4096, 8192],
            'Datacenter': ['DC1', 'DC1'],
            'Primary IP Address': ['192.168.1.10', '192.168.2.10']
        })
        
        result = self.engine.map_fields(test_data, {})
        
        assert 'compute_name' in result.columns
        assert 'compute_cpu_cores' in result.columns
        assert 'compute_ram' in result.columns
        assert 'datacenter' in result.columns
        assert 'primary_ip_address' in result.columns
        assert 'data_source' in result.columns
        
        assert result.iloc[0]['compute_name'] == 'VM001'
        assert result.iloc[0]['compute_cpu_cores'] == 2
        assert result.iloc[0]['data_source'] == 'RVTools'
    
    def test_map_fields_custom_mapping(self):
        """Test field mapping with custom user mappings"""
        test_data = pd.DataFrame({
            'VM_Name': ['VM001', 'VM002'],
            'CPU_Count': [2, 4],
            'Memory_MB': [4096, 8192]
        })
        
        custom_mappings = {
            'compute_name': 'VM_Name',
            'compute_cpu_cores': 'CPU_Count',
            'compute_ram': 'Memory_MB'
        }
        
        result = self.engine.map_fields(test_data, custom_mappings)
        
        assert result.iloc[0]['compute_name'] == 'VM001'
        assert result.iloc[0]['compute_cpu_cores'] == 2
        assert result.iloc[0]['compute_ram'] == 4096
    
    def test_validate_data_valid_records(self):
        """Test data validation with valid records"""
        test_data = pd.DataFrame({
            'compute_name': ['VM001', 'VM002'],
            'compute_cpu_cores': [2, 4],
            'compute_ram': [4096, 8192],
            'primary_ip_address': ['192.168.1.10', '192.168.2.10']
        })
        
        result = self.engine.validate_data(test_data)
        
        assert result['total_records'] == 2
        assert result['valid_records'] == 2
        assert result['validation_rate'] == 100.0
    
    def test_validate_data_invalid_records(self):
        """Test data validation with invalid records"""
        test_data = pd.DataFrame({
            'compute_name': ['VM001', None],  # Missing name
            'compute_cpu_cores': [2, 'invalid'],  # Invalid CPU count
            'primary_ip_address': ['192.168.1.10', '999.999.999.999']  # Invalid IP
        })
        
        result = self.engine.validate_data(test_data)
        
        assert result['total_records'] == 2
        assert result['valid_records'] < 2
        assert len(result['issues']) > 0
    
    def test_is_valid_ip(self):
        """Test IP address validation"""
        assert self.engine._is_valid_ip('192.168.1.1') == True
        assert self.engine._is_valid_ip('10.0.0.1') == True
        assert self.engine._is_valid_ip('172.16.0.1') == True
        
        assert self.engine._is_valid_ip('999.999.999.999') == False
        assert self.engine._is_valid_ip('192.168.1') == False
        assert self.engine._is_valid_ip('not.an.ip.address') == False
        assert self.engine._is_valid_ip('') == False

if __name__ == '__main__':
    pytest.main([__file__])