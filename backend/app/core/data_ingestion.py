"""
Data Ingestion Module
Handles CSV and Parquet file uploads and parsing
"""

import pandas as pd
import numpy as np
from typing import Optional, Dict, Any, BinaryIO
from io import BytesIO
import json


class DataIngestion:
    """Handles data file ingestion for CSV and Parquet formats"""
    
    SUPPORTED_FORMATS = ["csv", "parquet", "xlsx", "json"]
    MAX_FILE_SIZE_MB = 100
    
    def __init__(self):
        self.df: Optional[pd.DataFrame] = None
        self.metadata: Dict[str, Any] = {}
        self.file_type: Optional[str] = None
    
    def ingest_file(self, file_content: bytes, filename: str) -> pd.DataFrame:
        """
        Ingest a file and return a DataFrame
        
        Args:
            file_content: Raw bytes of the file
            filename: Original filename to determine format
        
        Returns:
            pandas DataFrame
        """
        self.file_type = self._detect_file_type(filename)
        
        if self.file_type not in self.SUPPORTED_FORMATS:
            raise ValueError(f"Unsupported file format. Supported: {self.SUPPORTED_FORMATS}")
        
        # Check file size
        file_size_mb = len(file_content) / (1024 * 1024)
        if file_size_mb > self.MAX_FILE_SIZE_MB:
            raise ValueError(f"File too large. Maximum size: {self.MAX_FILE_SIZE_MB}MB")
        
        # Parse based on type
        file_buffer = BytesIO(file_content)
        
        if self.file_type == "csv":
            self.df = self._parse_csv(file_buffer)
        elif self.file_type == "parquet":
            self.df = self._parse_parquet(file_buffer)
        elif self.file_type == "xlsx":
            self.df = self._parse_excel(file_buffer)
        elif self.file_type == "json":
            self.df = self._parse_json(file_buffer)
        
        # Collect metadata
        self._collect_metadata(filename)
        
        return self.df
    
    def _detect_file_type(self, filename: str) -> str:
        """Detect file type from filename"""
        filename_lower = filename.lower()
        if filename_lower.endswith(".csv"):
            return "csv"
        elif filename_lower.endswith(".parquet") or filename_lower.endswith(".pq"):
            return "parquet"
        elif filename_lower.endswith(".xlsx") or filename_lower.endswith(".xls"):
            return "xlsx"
        elif filename_lower.endswith(".json"):
            return "json"
        else:
            # Try to infer from content
            return "csv"  # Default to CSV
    
    def _parse_csv(self, file_buffer: BytesIO) -> pd.DataFrame:
        """Parse CSV file with automatic delimiter detection"""
        # Try to detect delimiter
        sample = file_buffer.read(8192).decode('utf-8', errors='ignore')
        file_buffer.seek(0)
        
        # Count potential delimiters
        delimiters = {',': 0, ';': 0, '\t': 0, '|': 0}
        for char in sample:
            if char in delimiters:
                delimiters[char] += 1
        
        # Use most common delimiter
        delimiter = max(delimiters, key=delimiters.get)
        if delimiters[delimiter] == 0:
            delimiter = ','
        
        try:
            df = pd.read_csv(
                file_buffer, 
                delimiter=delimiter,
                low_memory=False,
                on_bad_lines='skip'
            )
        except Exception as e:
            file_buffer.seek(0)
            # Fallback with default settings
            df = pd.read_csv(file_buffer, on_bad_lines='skip')
        
        return df
    
    def _parse_parquet(self, file_buffer: BytesIO) -> pd.DataFrame:
        """Parse Parquet file"""
        return pd.read_parquet(file_buffer)
    
    def _parse_excel(self, file_buffer: BytesIO) -> pd.DataFrame:
        """Parse Excel file"""
        return pd.read_excel(file_buffer)
    
    def _parse_json(self, file_buffer: BytesIO) -> pd.DataFrame:
        """Parse JSON file"""
        content = file_buffer.read().decode('utf-8')
        data = json.loads(content)
        
        # Handle different JSON structures
        if isinstance(data, list):
            return pd.DataFrame(data)
        elif isinstance(data, dict):
            # Check if it's a records-style dict
            if all(isinstance(v, list) for v in data.values()):
                return pd.DataFrame(data)
            else:
                return pd.json_normalize(data)
        else:
            raise ValueError("Unsupported JSON structure")
    
    def _collect_metadata(self, filename: str):
        """Collect metadata about the ingested data"""
        if self.df is None:
            return
        
        self.metadata = {
            "filename": filename,
            "file_type": self.file_type,
            "rows": len(self.df),
            "columns": len(self.df.columns),
            "column_names": self.df.columns.tolist(),
            "dtypes": {col: str(dtype) for col, dtype in self.df.dtypes.items()},
            "memory_usage_mb": round(self.df.memory_usage(deep=True).sum() / (1024 * 1024), 2),
            "null_counts": self.df.isnull().sum().to_dict(),
        }
    
    def get_preview(self, n_rows: int = 10) -> Dict:
        """Get a preview of the data"""
        if self.df is None:
            return {}
        
        preview_df = self.df.head(n_rows)
        
        return {
            "columns": preview_df.columns.tolist(),
            "data": preview_df.fillna("").to_dict(orient="records"),
            "total_rows": len(self.df),
            "preview_rows": len(preview_df),
        }
    
    def get_column_sample(self, column: str, n: int = 5) -> list:
        """Get sample values from a column"""
        if self.df is None or column not in self.df.columns:
            return []
        return self.df[column].dropna().head(n).tolist()
