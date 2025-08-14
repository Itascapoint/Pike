"""
Physical Audit Ingestion Engine
Processes data center physical audit spreadsheets
"""

import pandas as pd
from typing import Dict, Any
from .base_engine import BaseIngestionEngine
import logging
import re

logger = logging.getLogger(__name__)

class PhysicalAuditEngine(BaseIngestionEngine):
    """
    Ingestion engine for physical audit spreadsheets.
    Handles rack locations, power consumption, and physical connections.
    """
    
    def __init__(self):
        super().__init__("Physical Audit Engine")
        self.rack_inventory = {}
        self.power_data = {}
        
    def validate_file(self, file_path: str) -> bool:
        """Validate that the file is a physical audit spreadsheet"""
        try:
            if not file_path.endswith(('.xlsx', '.xls')):
                self.add_warning("Expected Excel format for physical audit")
                return False
            
            # Check for expected columns
            df = pd.read_excel(file_path, nrows=5)
            
            # Look for physical audit specific fields
            physical_fields = ['serial_number', 'asset_tag', 'rack', 'rack_position', 
                             'row', 'ru', 'chassis', 'power_consumption']
            has_physical_fields = any(field.lower() in [col.lower() for col in df.columns] 
                                     for field in physical_fields)
            
            if not has_physical_fields:
                self.add_warning("File does not appear to be a physical audit spreadsheet")
            
            return True
            
        except Exception as e:
            self.add_error(f"File validation failed: {str(e)}")
            return False
    
    def parse_file(self, file_path: str) -> pd.DataFrame:
        """Parse physical audit Excel file"""
        data = pd.read_excel(file_path)
        
        # Standardize column names
        data.columns = [col.lower().replace(' ', '_') for col in data.columns]
        
        logger.info(f"Loaded {len(data)} physical assets")
        
        # Extract rack inventory
        if 'rack' in data.columns:
            self.extract_rack_inventory(data)
        
        # Extract power consumption data
        if 'power_consumption' in data.columns or 'power_watts' in data.columns:
            self.extract_power_data(data)
        
        return data
    
    def extract_rack_inventory(self, data: pd.DataFrame) -> None:
        """Extract rack inventory from physical audit data"""
        for _, row in data.iterrows():
            rack = row.get('rack')
            if pd.notna(rack):
                if rack not in self.rack_inventory:
                    self.rack_inventory[rack] = {
                        'assets': [],
                        'total_ru': 0,
                        'used_ru': 0
                    }
                
                asset = {
                    'serial_number': row.get('serial_number'),
                    'asset_tag': row.get('asset_tag'),
                    'ru_position': row.get('rack_position') or row.get('ru'),
                    'ru_size': row.get('ru_size', 1)
                }
                
                self.rack_inventory[rack]['assets'].append(asset)
                self.rack_inventory[rack]['used_ru'] += asset.get('ru_size', 1)
        
        logger.info(f"Extracted inventory for {len(self.rack_inventory)} racks")
    
    def extract_power_data(self, data: pd.DataFrame) -> None:
        """Extract power consumption data"""
        power_col = 'power_consumption' if 'power_consumption' in data.columns else 'power_watts'
        
        for _, row in data.iterrows():
            serial = row.get('serial_number')
            if pd.notna(serial) and pd.notna(row.get(power_col)):
                try:
                    # Parse power value (handle units like "500W" or "0.5kW")
                    power_str = str(row[power_col])
                    power_value = self._parse_power_value(power_str)
                    self.power_data[serial] = power_value
                except:
                    self.add_warning(f"Could not parse power value: {row[power_col]}")
        
        if self.power_data:
            total_power = sum(self.power_data.values())
            logger.info(f"Total power consumption: {total_power}W across {len(self.power_data)} assets")
    
    def _parse_power_value(self, power_str: str) -> float:
        """Parse power value with units"""
        power_str = str(power_str).upper().strip()
        
        # Extract numeric value
        match = re.search(r'([\d.]+)\s*([KW]?W?)', power_str)
        if match:
            value = float(match.group(1))
            unit = match.group(2)
            
            # Convert to watts
            if 'K' in unit:
                value *= 1000
            
            return value
        
        # Try to parse as plain number
        return float(power_str)
    
    def map_fields(self, data: pd.DataFrame, field_mappings: Dict[str, str]) -> pd.DataFrame:
        """Map physical audit fields to Pike Island schema"""
        mapped_data = pd.DataFrame()
        
        # Default physical audit to Pike Island field mappings
        default_mappings = {
            'compute_name': 'hostname',
            'row': 'row',
            'rack': 'rack',
            'ru': 'rack_position',
            'chassis': 'chassis',
            'serial_number': 'serial_number',
            'asset_tag': 'asset_tag',
            'manufacturer': 'manufacturer',
            'model': 'model',
            'host_model': 'model',
            'power_consumption': 'power_consumption'
        }
        
        # Override with user-provided mappings
        if field_mappings:
            default_mappings.update(field_mappings)
        
        # Apply mappings
        for pike_field, audit_field in default_mappings.items():
            # Handle case-insensitive column matching
            matching_cols = [col for col in data.columns 
                           if col.lower() == audit_field.lower()]
            
            if matching_cols:
                mapped_data[pike_field] = data[matching_cols[0]]
            else:
                mapped_data[pike_field] = None
        
        # Add calculated fields
        if 'power_consumption' in mapped_data.columns:
            # Standardize power values to watts
            mapped_data['power_watts'] = mapped_data['power_consumption'].apply(
                lambda x: self._parse_power_value(x) if pd.notna(x) else None
            )
        
        # Add metadata
        mapped_data['data_source'] = 'Physical Audit'
        mapped_data['import_timestamp'] = pd.Timestamp.now()
        
        return mapped_data
    
    def validate_data(self, data: pd.DataFrame) -> Dict[str, Any]:
        """Validate physical audit data"""
        validation_results = {
            'total_records': len(data),
            'valid_records': 0,
            'issues': [],
            'rack_summary': {}
        }
        
        valid_count = 0
        rack_usage = {}
        
        for idx, row in data.iterrows():
            issues = []
            
            # Validate serial number format
            serial = row.get('serial_number')
            if pd.isna(serial):
                issues.append(f"Row {idx}: Missing serial number")
            elif not self._is_valid_serial(str(serial)):
                self.add_warning(f"Row {idx}: Unusual serial number format: {serial}")
            
            # Validate rack location
            rack = row.get('rack')
            if pd.notna(rack):
                if rack not in rack_usage:
                    rack_usage[rack] = {'total_assets': 0, 'total_ru': 0}
                rack_usage[rack]['total_assets'] += 1
                
                # Validate RU position
                ru = row.get('ru')
                if pd.notna(ru):
                    try:
                        ru_val = int(ru)
                        if ru_val < 1 or ru_val > 48:  # Standard rack is 42-48U
                            issues.append(f"Row {idx}: Invalid RU position: {ru}")
                        rack_usage[rack]['total_ru'] += 1
                    except:
                        issues.append(f"Row {idx}: Invalid RU value: {ru}")
            
            # Validate power consumption
            power = row.get('power_watts')
            if pd.notna(power):
                try:
                    power_val = float(power)
                    if power_val < 0 or power_val > 10000:  # Reasonable range
                        self.add_warning(f"Row {idx}: Unusual power consumption: {power_val}W")
                except:
                    issues.append(f"Row {idx}: Invalid power value")
            
            if not issues:
                valid_count += 1
            else:
                validation_results['issues'].extend(issues)
        
        validation_results['valid_records'] = valid_count
        validation_results['validation_rate'] = (valid_count / len(data)) * 100 if len(data) > 0 else 0
        validation_results['rack_summary'] = rack_usage
        
        return validation_results
    
    def _is_valid_serial(self, serial: str) -> bool:
        """Basic serial number validation"""
        # Serial should be alphanumeric and at least 5 characters
        serial = str(serial).strip()
        return len(serial) >= 5 and serial.replace('-', '').replace('_', '').isalnum()