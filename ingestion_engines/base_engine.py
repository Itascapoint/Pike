"""
Base Ingestion Engine
Common framework for all ingestion engines
"""

from abc import ABC, abstractmethod
import pandas as pd
from typing import Dict, List, Any, Optional
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

class BaseIngestionEngine(ABC):
    """
    Abstract base class for all ingestion engines.
    Provides common functionality for data validation, cleansing, and progress reporting.
    """
    
    def __init__(self, name: str):
        self.name = name
        self.data = None
        self.errors = []
        self.warnings = []
        self.processed_count = 0
        self.total_count = 0
        self.confidence_scores = {}
        self.start_time = None
        self.end_time = None
        
    @abstractmethod
    def validate_file(self, file_path: str) -> bool:
        """Validate that the file is in the expected format"""
        pass
    
    @abstractmethod
    def parse_file(self, file_path: str) -> pd.DataFrame:
        """Parse the file and return a DataFrame"""
        pass
    
    @abstractmethod
    def map_fields(self, data: pd.DataFrame, field_mappings: Dict[str, str]) -> pd.DataFrame:
        """Map source fields to Pike Island schema"""
        pass
    
    @abstractmethod
    def validate_data(self, data: pd.DataFrame) -> Dict[str, Any]:
        """Validate data and return quality metrics"""
        pass
    
    def process(self, file_path: str, field_mappings: Dict[str, str] = None) -> Dict[str, Any]:
        """
        Main processing method that orchestrates the ingestion pipeline
        """
        self.start_time = datetime.now()
        result = {
            'success': False,
            'data': None,
            'errors': [],
            'warnings': [],
            'metrics': {}
        }
        
        try:
            # Validate file format
            if not self.validate_file(file_path):
                result['errors'].append(f"Invalid file format for {self.name}")
                return result
            
            # Parse file
            logger.info(f"Parsing file with {self.name}")
            raw_data = self.parse_file(file_path)
            self.total_count = len(raw_data)
            
            # Map fields if mappings provided
            if field_mappings:
                logger.info("Applying field mappings")
                mapped_data = self.map_fields(raw_data, field_mappings)
            else:
                mapped_data = raw_data
            
            # Validate data
            logger.info("Validating data")
            validation_results = self.validate_data(mapped_data)
            
            # Clean data
            cleaned_data = self.clean_data(mapped_data)
            
            # Calculate confidence scores
            self.calculate_confidence_scores(cleaned_data)
            
            self.end_time = datetime.now()
            processing_time = (self.end_time - self.start_time).total_seconds()
            
            result['success'] = True
            result['data'] = cleaned_data
            result['errors'] = self.errors
            result['warnings'] = self.warnings
            result['metrics'] = {
                'total_records': self.total_count,
                'processed_records': self.processed_count,
                'processing_time': processing_time,
                'validation_results': validation_results,
                'confidence_scores': self.confidence_scores
            }
            
        except Exception as e:
            logger.error(f"Error processing file with {self.name}: {str(e)}")
            result['errors'].append(str(e))
        
        return result
    
    def clean_data(self, data: pd.DataFrame) -> pd.DataFrame:
        """
        Common data cleaning operations
        """
        # Remove duplicates
        data = data.drop_duplicates()
        
        # Trim whitespace
        for col in data.select_dtypes(include=['object']).columns:
            data[col] = data[col].str.strip()
        
        # Handle null values
        data = data.fillna('')
        
        self.processed_count = len(data)
        return data
    
    def calculate_confidence_scores(self, data: pd.DataFrame) -> None:
        """
        Calculate confidence scores for data quality
        """
        for column in data.columns:
            # Calculate completeness score
            completeness = 1 - (data[column].isna().sum() / len(data))
            
            # Calculate uniqueness score (for identifier fields)
            if 'id' in column.lower() or 'name' in column.lower():
                uniqueness = len(data[column].unique()) / len(data)
            else:
                uniqueness = 1.0
            
            # Combined confidence score
            self.confidence_scores[column] = {
                'completeness': completeness,
                'uniqueness': uniqueness,
                'overall': (completeness + uniqueness) / 2
            }
    
    def add_error(self, error: str) -> None:
        """Add an error message"""
        self.errors.append({
            'timestamp': datetime.now().isoformat(),
            'engine': self.name,
            'message': error
        })
    
    def add_warning(self, warning: str) -> None:
        """Add a warning message"""
        self.warnings.append({
            'timestamp': datetime.now().isoformat(),
            'engine': self.name,
            'message': warning
        })
    
    def get_progress(self) -> float:
        """Get processing progress as percentage"""
        if self.total_count == 0:
            return 0.0
        return (self.processed_count / self.total_count) * 100