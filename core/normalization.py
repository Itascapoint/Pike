"""
Normalization Engine
Cross-source correlation and data standardization
"""

import pandas as pd
from typing import Dict, List, Any, Optional, Tuple
import logging
from datetime import datetime
import re
from difflib import SequenceMatcher

logger = logging.getLogger(__name__)

class NormalizationEngine:
    """
    Handles cross-source correlation, conflict resolution, and data standardization.
    Maintains ServiceNow CMDB schema compatibility.
    """
    
    def __init__(self):
        self.confidence_threshold = 0.7
        self.data_sources = {}
        self.correlations = {}
        self.conflicts = []
        
    def add_data_source(self, source_name: str, data: pd.DataFrame) -> None:
        """Add data from an ingestion engine"""
        self.data_sources[source_name] = {
            'data': data,
            'timestamp': datetime.now(),
            'record_count': len(data)
        }
        logger.info(f"Added {len(data)} records from {source_name}")
    
    def correlate_entities(self) -> Dict[str, Any]:
        """
        Correlate entities across data sources using multiple identifiers.
        Returns correlation results and confidence scores.
        """
        if len(self.data_sources) < 2:
            logger.warning("Need at least 2 data sources for correlation")
            return {}
        
        source_names = list(self.data_sources.keys())
        correlations = {}
        
        # Compare each pair of data sources
        for i, source1 in enumerate(source_names):
            for source2 in source_names[i+1:]:
                logger.info(f"Correlating {source1} with {source2}")
                
                corr_result = self._correlate_pair(
                    self.data_sources[source1]['data'],
                    self.data_sources[source2]['data'],
                    source1,
                    source2
                )
                
                correlations[f"{source1}__{source2}"] = corr_result
        
        self.correlations = correlations
        return correlations
    
    def _correlate_pair(self, data1: pd.DataFrame, data2: pd.DataFrame, 
                       source1: str, source2: str) -> Dict[str, Any]:
        """Correlate two datasets"""
        
        matches = []
        unmatched_1 = []
        unmatched_2 = []
        
        # Define matching strategies
        strategies = [
            self._match_by_name,
            self._match_by_ip,
            self._match_by_serial,
            self._match_by_fuzzy_name
        ]
        
        matched_indices_1 = set()
        matched_indices_2 = set()
        
        # Apply matching strategies in order of preference
        for strategy in strategies:
            new_matches = strategy(data1, data2, matched_indices_1, matched_indices_2)
            matches.extend(new_matches)
            
            # Update matched indices
            for match in new_matches:
                matched_indices_1.add(match['index_1'])
                matched_indices_2.add(match['index_2'])
        
        # Record unmatched items
        for idx in range(len(data1)):
            if idx not in matched_indices_1:
                unmatched_1.append({
                    'index': idx,
                    'name': data1.iloc[idx].get('compute_name', 'Unknown'),
                    'source': source1
                })
        
        for idx in range(len(data2)):
            if idx not in matched_indices_2:
                unmatched_2.append({
                    'index': idx,
                    'name': data2.iloc[idx].get('compute_name', 'Unknown'),
                    'source': source2
                })
        
        return {
            'matches': matches,
            'unmatched_1': unmatched_1,
            'unmatched_2': unmatched_2,
            'match_rate': len(matches) / max(len(data1), len(data2)) if max(len(data1), len(data2)) > 0 else 0
        }
    
    def _match_by_name(self, data1: pd.DataFrame, data2: pd.DataFrame,
                      matched_1: set, matched_2: set) -> List[Dict]:
        """Match by exact name"""
        matches = []
        
        for idx1, row1 in data1.iterrows():
            if idx1 in matched_1:
                continue
                
            name1 = self._normalize_name(row1.get('compute_name', ''))
            if not name1:
                continue
            
            for idx2, row2 in data2.iterrows():
                if idx2 in matched_2:
                    continue
                    
                name2 = self._normalize_name(row2.get('compute_name', ''))
                if name1 == name2:
                    matches.append({
                        'index_1': idx1,
                        'index_2': idx2,
                        'strategy': 'exact_name',
                        'confidence': 0.95,
                        'match_value': name1
                    })
                    break
        
        return matches
    
    def _match_by_ip(self, data1: pd.DataFrame, data2: pd.DataFrame,
                    matched_1: set, matched_2: set) -> List[Dict]:
        """Match by IP address"""
        matches = []
        
        for idx1, row1 in data1.iterrows():
            if idx1 in matched_1:
                continue
                
            ip1 = row1.get('primary_ip_address')
            if not ip1 or pd.isna(ip1):
                continue
            
            ip1 = str(ip1).strip()
            if not self._is_valid_ip(ip1):
                continue
            
            for idx2, row2 in data2.iterrows():
                if idx2 in matched_2:
                    continue
                    
                ip2 = row2.get('primary_ip_address')
                if ip1 == str(ip2).strip():
                    matches.append({
                        'index_1': idx1,
                        'index_2': idx2,
                        'strategy': 'ip_address',
                        'confidence': 0.90,
                        'match_value': ip1
                    })
                    break
        
        return matches
    
    def _match_by_serial(self, data1: pd.DataFrame, data2: pd.DataFrame,
                        matched_1: set, matched_2: set) -> List[Dict]:
        """Match by serial number"""
        matches = []
        
        for idx1, row1 in data1.iterrows():
            if idx1 in matched_1:
                continue
                
            serial1 = row1.get('serial_number')
            if not serial1 or pd.isna(serial1):
                continue
            
            serial1 = str(serial1).strip().upper()
            if len(serial1) < 5:  # Too short to be reliable
                continue
            
            for idx2, row2 in data2.iterrows():
                if idx2 in matched_2:
                    continue
                    
                serial2 = row2.get('serial_number')
                if serial1 == str(serial2).strip().upper():
                    matches.append({
                        'index_1': idx1,
                        'index_2': idx2,
                        'strategy': 'serial_number',
                        'confidence': 0.98,
                        'match_value': serial1
                    })
                    break
        
        return matches
    
    def _match_by_fuzzy_name(self, data1: pd.DataFrame, data2: pd.DataFrame,
                           matched_1: set, matched_2: set) -> List[Dict]:
        """Match by fuzzy name similarity"""
        matches = []
        
        for idx1, row1 in data1.iterrows():
            if idx1 in matched_1:
                continue
                
            name1 = self._normalize_name(row1.get('compute_name', ''))
            if not name1 or len(name1) < 3:
                continue
            
            best_match = None
            best_score = 0
            
            for idx2, row2 in data2.iterrows():
                if idx2 in matched_2:
                    continue
                    
                name2 = self._normalize_name(row2.get('compute_name', ''))
                if not name2:
                    continue
                
                # Calculate similarity
                similarity = SequenceMatcher(None, name1, name2).ratio()
                if similarity > best_score and similarity >= 0.8:
                    best_score = similarity
                    best_match = {
                        'index_1': idx1,
                        'index_2': idx2,
                        'strategy': 'fuzzy_name',
                        'confidence': similarity * 0.8,  # Reduce confidence for fuzzy matches
                        'match_value': f"{name1} ~ {name2}"
                    }
            
            if best_match and best_match['confidence'] >= self.confidence_threshold:
                matches.append(best_match)
        
        return matches
    
    def _normalize_name(self, name: str) -> str:
        """Normalize entity names for comparison"""
        if pd.isna(name):
            return ''
        
        name = str(name).strip().lower()
        # Remove common suffixes/prefixes
        name = re.sub(r'\.(local|corp|com)$', '', name)
        name = re.sub(r'^(srv|server|vm)-?', '', name)
        # Remove special characters
        name = re.sub(r'[^a-z0-9]', '', name)
        
        return name
    
    def _is_valid_ip(self, ip: str) -> bool:
        """Validate IP address format"""
        parts = ip.split('.')
        if len(parts) != 4:
            return False
        try:
            return all(0 <= int(part) <= 255 for part in parts)
        except (ValueError, TypeError):
            return False
    
    def resolve_conflicts(self, priority_order: List[str] = None) -> pd.DataFrame:
        """
        Resolve conflicts between data sources and create unified dataset.
        Uses 'last source wins' for MVP, with configurable priority order.
        """
        if not self.correlations:
            logger.warning("No correlations found. Run correlate_entities() first.")
            return pd.DataFrame()
        
        if not priority_order:
            priority_order = list(self.data_sources.keys())
        
        unified_data = []
        processed_matches = set()
        
        # Process matches and resolve conflicts
        for corr_key, correlation in self.correlations.items():
            for match in correlation['matches']:
                if match['confidence'] < self.confidence_threshold:
                    continue
                
                match_id = f"{corr_key}_{match['index_1']}_{match['index_2']}"
                if match_id in processed_matches:
                    continue
                
                # Get data from both sources
                source1, source2 = corr_key.split('__')
                record1 = self.data_sources[source1]['data'].iloc[match['index_1']]
                record2 = self.data_sources[source2]['data'].iloc[match['index_2']]
                
                # Resolve conflicts based on priority
                unified_record = self._merge_records(
                    record1, record2, source1, source2, priority_order
                )
                unified_record['correlation_confidence'] = match['confidence']
                unified_record['match_strategy'] = match['strategy']
                
                unified_data.append(unified_record)
                processed_matches.add(match_id)
        
        # Add unmatched records
        for source_name, source_data in self.data_sources.items():
            # Find unmatched records
            matched_indices = set()
            for correlation in self.correlations.values():
                for match in correlation['matches']:
                    if match['confidence'] >= self.confidence_threshold:
                        # This is simplified - would need proper tracking in production
                        pass
            
            # Add unmatched records (simplified for MVP)
            # In production, would properly track which records were matched
        
        result_df = pd.DataFrame(unified_data)
        logger.info(f"Created unified dataset with {len(result_df)} records")
        
        return result_df
    
    def _merge_records(self, record1: pd.Series, record2: pd.Series,
                      source1: str, source2: str, priority_order: List[str]) -> Dict:
        """Merge two correlated records based on priority"""
        
        # Determine which record has priority
        priority1 = priority_order.index(source1) if source1 in priority_order else len(priority_order)
        priority2 = priority_order.index(source2) if source2 in priority_order else len(priority_order)
        
        primary_record = record1 if priority1 <= priority2 else record2
        secondary_record = record2 if priority1 <= priority2 else record1
        primary_source = source1 if priority1 <= priority2 else source2
        
        # Start with primary record
        merged = primary_record.to_dict()
        
        # Fill missing values from secondary record
        for field, value in secondary_record.items():
            if pd.isna(merged.get(field)) and pd.notna(value):
                merged[field] = value
                # Track which source provided the value
                merged[f"{field}_source"] = source2 if priority1 <= priority2 else source1
        
        # Add metadata
        merged['primary_source'] = primary_source
        merged['sources'] = f"{source1}, {source2}"
        
        return merged
    
    def generate_quality_report(self) -> Dict[str, Any]:
        """Generate data quality and correlation report"""
        report = {
            'summary': {
                'total_sources': len(self.data_sources),
                'total_records': sum(src['record_count'] for src in self.data_sources.values()),
                'correlation_pairs': len(self.correlations),
                'avg_match_rate': 0
            },
            'source_details': {},
            'correlation_details': {},
            'data_quality_issues': []
        }
        
        # Source details
        for name, source in self.data_sources.items():
            report['source_details'][name] = {
                'record_count': source['record_count'],
                'timestamp': source['timestamp'].isoformat(),
                'completeness': self._calculate_completeness(source['data'])
            }
        
        # Correlation details
        total_match_rate = 0
        for corr_key, correlation in self.correlations.items():
            report['correlation_details'][corr_key] = {
                'total_matches': len(correlation['matches']),
                'high_confidence_matches': len([m for m in correlation['matches'] 
                                              if m['confidence'] >= self.confidence_threshold]),
                'match_rate': correlation['match_rate'],
                'unmatched_1': len(correlation['unmatched_1']),
                'unmatched_2': len(correlation['unmatched_2'])
            }
            total_match_rate += correlation['match_rate']
        
        if self.correlations:
            report['summary']['avg_match_rate'] = total_match_rate / len(self.correlations)
        
        return report
    
    def _calculate_completeness(self, data: pd.DataFrame) -> Dict[str, float]:
        """Calculate field completeness for a dataset"""
        completeness = {}
        for column in data.columns:
            total = len(data)
            non_null = data[column].notna().sum()
            completeness[column] = (non_null / total) * 100 if total > 0 else 0
        
        return completeness