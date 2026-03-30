"""
PII Masking Module
Detects and masks personally identifiable information
"""

import pandas as pd
import numpy as np
import re
from typing import Dict, List, Set, Tuple
import hashlib


class PIIMasker:
    """Detects and masks personally identifiable information in DataFrames"""
    
    # Patterns for PII detection
    PII_PATTERNS = {
        "email": r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',
        "phone": r'\b(?:\+?1[-.\s]?)?\(?[0-9]{3}\)?[-.\s]?[0-9]{3}[-.\s]?[0-9]{4}\b',
        "ssn": r'\b\d{3}[-\s]?\d{2}[-\s]?\d{4}\b',
        "credit_card": r'\b(?:\d{4}[-\s]?){3}\d{4}\b',
        "ip_address": r'\b(?:\d{1,3}\.){3}\d{1,3}\b',
        "zip_code": r'\b\d{5}(?:[-\s]\d{4})?\b',
    }
    
    # Column name patterns that suggest PII
    PII_COLUMN_PATTERNS = [
        r"name", r"first.*name", r"last.*name", r"full.*name",
        r"email", r"e-mail", r"mail",
        r"phone", r"tel", r"mobile", r"cell",
        r"ssn", r"social.*security",
        r"address", r"street", r"city", r"state", r"zip", r"postal",
        r"birth", r"dob", r"age",
        r"gender", r"sex",
        r"salary", r"income", r"wage",
        r"credit.*card", r"card.*number", r"cvv", r"ccn",
        r"password", r"pwd", r"secret",
        r"ip.*address", r"ip",
    ]
    
    def __init__(self, df: pd.DataFrame):
        self.df = df.copy()
        self.pii_columns: Set[str] = set()
        self.pii_details: Dict[str, List[str]] = {}
    
    def detect_pii(self) -> Dict[str, List[str]]:
        """Detect columns that likely contain PII"""
        self.pii_columns = set()
        self.pii_details = {}
        
        for col in self.df.columns:
            pii_types = []
            
            # Check column name
            col_lower = col.lower()
            for pattern in self.PII_COLUMN_PATTERNS:
                if re.search(pattern, col_lower):
                    pii_types.append(f"column_name_match:{pattern}")
                    break
            
            # Check content patterns for string columns
            if self.df[col].dtype == 'object':
                sample = self.df[col].dropna().head(100).astype(str)
                for pii_type, pattern in self.PII_PATTERNS.items():
                    matches = sample.str.contains(pattern, regex=True, na=False)
                    if matches.any():
                        match_pct = matches.sum() / len(sample) * 100
                        if match_pct > 10:  # More than 10% match
                            pii_types.append(f"content_match:{pii_type}")
            
            if pii_types:
                self.pii_columns.add(col)
                self.pii_details[col] = pii_types
        
        return self.pii_details
    
    def mask_column(self, col: str, method: str = "hash") -> pd.Series:
        """Mask a single column"""
        series = self.df[col]
        
        if method == "hash":
            return series.apply(lambda x: self._hash_value(x) if pd.notna(x) else x)
        elif method == "redact":
            return series.apply(lambda x: "[REDACTED]" if pd.notna(x) else x)
        elif method == "partial":
            return series.apply(lambda x: self._partial_mask(x) if pd.notna(x) else x)
        else:
            return series
    
    def mask_all_pii(self, method: str = "hash") -> pd.DataFrame:
        """Mask all detected PII columns"""
        if not self.pii_columns:
            self.detect_pii()
        
        masked_df = self.df.copy()
        for col in self.pii_columns:
            masked_df[col] = self.mask_column(col, method)
        
        return masked_df
    
    def mask_selected(self, columns: List[str], method: str = "hash") -> pd.DataFrame:
        """Mask specified columns"""
        masked_df = self.df.copy()
        for col in columns:
            if col in masked_df.columns:
                masked_df[col] = self.mask_column(col, method)
        return masked_df
    
    def _hash_value(self, value) -> str:
        """Create a deterministic hash of a value"""
        str_value = str(value)
        return hashlib.sha256(str_value.encode()).hexdigest()[:12]
    
    def _partial_mask(self, value) -> str:
        """Partially mask a value, showing first and last characters"""
        str_value = str(value)
        if len(str_value) <= 4:
            return "*" * len(str_value)
        return str_value[0] + "*" * (len(str_value) - 2) + str_value[-1]
    
    def get_pii_report(self) -> Dict:
        """Generate a report of detected PII"""
        if not self.pii_details:
            self.detect_pii()
        
        return {
            "total_columns": len(self.df.columns),
            "pii_columns_count": len(self.pii_columns),
            "pii_columns": list(self.pii_columns),
            "details": self.pii_details,
            "recommendation": "Consider masking the detected PII columns before analysis" if self.pii_columns else "No PII detected"
        }
