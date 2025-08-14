"""
Exception Reporting Engine
Generate data quality and exception reports
"""

import pandas as pd
from typing import Dict, List, Any
import logging
from datetime import datetime
from pathlib import Path

logger = logging.getLogger(__name__)

class ExceptionReporter:
    """
    Generate exception reports for data quality issues and unmatched records.
    MVP implementation with CSV export functionality.
    """
    
    def __init__(self):
        self.reports = {}
        
    def generate_unmatched_records_report(self, correlation_results: Dict[str, Any]) -> pd.DataFrame:
        """Generate report of records that couldn't be correlated across sources"""
        
        unmatched_records = []
        
        for corr_key, correlation in correlation_results.items():
            source1, source2 = corr_key.split('__')
            
            # Add unmatched records from first source
            for record in correlation.get('unmatched_1', []):
                unmatched_records.append({
                    'source': source1,
                    'record_name': record.get('name', 'Unknown'),
                    'record_index': record.get('index'),
                    'issue_type': 'No match found',
                    'compared_with': source2,
                    'confidence': 0.0,
                    'timestamp': datetime.now()
                })
            
            # Add unmatched records from second source  
            for record in correlation.get('unmatched_2', []):
                unmatched_records.append({
                    'source': source2,
                    'record_name': record.get('name', 'Unknown'),
                    'record_index': record.get('index'),
                    'issue_type': 'No match found',
                    'compared_with': source1,
                    'confidence': 0.0,
                    'timestamp': datetime.now()
                })
        
        df = pd.DataFrame(unmatched_records)
        self.reports['unmatched_records'] = df
        
        logger.info(f"Generated unmatched records report with {len(df)} entries")
        return df
    
    def generate_data_quality_report(self, source_data: Dict[str, pd.DataFrame]) -> pd.DataFrame:
        """Generate data quality report showing completeness and accuracy by CI"""
        
        quality_records = []
        
        for source_name, data in source_data.items():
            for idx, row in data.iterrows():
                # Calculate completeness score for this record
                total_fields = len(data.columns)
                non_null_fields = row.notna().sum()
                completeness = (non_null_fields / total_fields) * 100
                
                # Identify missing critical fields
                critical_fields = ['compute_name', 'primary_ip_address', 'data_source']
                missing_critical = [field for field in critical_fields 
                                  if field in data.columns and pd.isna(row.get(field))]
                
                # Confidence score based on data quality
                confidence = self._calculate_confidence_score(row)
                
                quality_records.append({
                    'source': source_name,
                    'ci_name': row.get('compute_name', 'Unknown'),
                    'completeness_percent': round(completeness, 2),
                    'confidence_score': round(confidence, 2),
                    'missing_critical_fields': ', '.join(missing_critical) if missing_critical else 'None',
                    'total_fields': total_fields,
                    'populated_fields': int(non_null_fields),
                    'data_quality_grade': self._get_quality_grade(completeness, confidence),
                    'timestamp': datetime.now()
                })
        
        df = pd.DataFrame(quality_records)
        self.reports['data_quality'] = df
        
        logger.info(f"Generated data quality report with {len(df)} CI records")
        return df
    
    def generate_source_comparison_report(self, correlation_results: Dict[str, Any]) -> pd.DataFrame:
        """Generate report highlighting discrepancies between data sources"""
        
        discrepancy_records = []
        
        for corr_key, correlation in correlation_results.items():
            source1, source2 = corr_key.split('__')
            
            for match in correlation.get('matches', []):
                if match['confidence'] < 0.9:  # Highlight low-confidence matches
                    discrepancy_records.append({
                        'ci_name': match.get('match_value', 'Unknown'),
                        'source_1': source1,
                        'source_2': source2,
                        'match_strategy': match.get('strategy'),
                        'confidence': round(match['confidence'], 2),
                        'discrepancy_type': 'Low confidence match',
                        'details': f"Matched using {match.get('strategy')} with {match['confidence']:.2%} confidence",
                        'requires_review': match['confidence'] < 0.8,
                        'timestamp': datetime.now()
                    })
        
        df = pd.DataFrame(discrepancy_records)
        self.reports['source_comparison'] = df
        
        logger.info(f"Generated source comparison report with {len(df)} discrepancies")
        return df
    
    def generate_summary_report(self, correlation_results: Dict[str, Any], 
                              source_data: Dict[str, pd.DataFrame]) -> Dict[str, Any]:
        """Generate high-level summary of data processing results"""
        
        total_records = sum(len(data) for data in source_data.values())
        total_sources = len(source_data)
        
        # Calculate overall match rates
        match_rates = []
        total_matches = 0
        
        for correlation in correlation_results.values():
            match_rates.append(correlation.get('match_rate', 0))
            total_matches += len(correlation.get('matches', []))
        
        avg_match_rate = sum(match_rates) / len(match_rates) if match_rates else 0
        
        # Calculate data quality metrics
        quality_grades = {'A': 0, 'B': 0, 'C': 0, 'D': 0, 'F': 0}
        if 'data_quality' in self.reports:
            grade_counts = self.reports['data_quality']['data_quality_grade'].value_counts()
            for grade, count in grade_counts.items():
                quality_grades[grade] = count
        
        summary = {
            'processing_summary': {
                'total_records_processed': total_records,
                'total_data_sources': total_sources,
                'correlation_pairs': len(correlation_results),
                'total_matches_found': total_matches,
                'average_match_rate': round(avg_match_rate * 100, 2),
                'processing_timestamp': datetime.now().isoformat()
            },
            'data_quality_summary': {
                'records_by_grade': quality_grades,
                'high_quality_records': quality_grades['A'] + quality_grades['B'],
                'needs_attention': quality_grades['D'] + quality_grades['F']
            },
            'exception_summary': {
                'unmatched_records': len(self.reports.get('unmatched_records', [])),
                'low_confidence_matches': len(self.reports.get('source_comparison', [])),
                'data_quality_issues': quality_grades['D'] + quality_grades['F']
            }
        }
        
        self.reports['summary'] = summary
        logger.info("Generated processing summary report")
        
        return summary
    
    def export_reports(self, output_dir: str = './reports') -> Dict[str, str]:
        """Export all generated reports to CSV files"""
        
        output_path = Path(output_dir)
        output_path.mkdir(exist_ok=True)
        
        exported_files = {}
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        for report_name, report_data in self.reports.items():
            if isinstance(report_data, pd.DataFrame):
                filename = f"{report_name}_{timestamp}.csv"
                file_path = output_path / filename
                
                report_data.to_csv(file_path, index=False)
                exported_files[report_name] = str(file_path)
                
                logger.info(f"Exported {report_name} to {file_path}")
            
            elif report_name == 'summary' and isinstance(report_data, dict):
                filename = f"summary_{timestamp}.json"
                file_path = output_path / filename
                
                import json
                with open(file_path, 'w') as f:
                    json.dump(report_data, f, indent=2, default=str)
                
                exported_files[report_name] = str(file_path)
                logger.info(f"Exported summary to {file_path}")
        
        return exported_files
    
    def _calculate_confidence_score(self, record: pd.Series) -> float:
        """Calculate confidence score for a single record"""
        
        # Base confidence from field completeness
        total_fields = len(record)
        populated_fields = record.notna().sum()
        completeness_score = populated_fields / total_fields
        
        # Bonus for critical fields
        critical_fields = ['compute_name', 'primary_ip_address']
        critical_bonus = 0
        for field in critical_fields:
            if field in record.index and pd.notna(record[field]):
                critical_bonus += 0.1
        
        # Penalty for suspicious values
        suspicious_penalty = 0
        name = record.get('compute_name', '')
        if isinstance(name, str):
            if len(name) < 3 or name.lower() in ['unknown', 'temp', 'test']:
                suspicious_penalty += 0.2
        
        # Final confidence calculation
        confidence = min(1.0, completeness_score + critical_bonus - suspicious_penalty)
        return confidence
    
    def _get_quality_grade(self, completeness: float, confidence: float) -> str:
        """Assign quality grade based on completeness and confidence"""
        
        combined_score = (completeness + confidence * 100) / 2
        
        if combined_score >= 90:
            return 'A'
        elif combined_score >= 80:
            return 'B'
        elif combined_score >= 70:
            return 'C'
        elif combined_score >= 60:
            return 'D'
        else:
            return 'F'