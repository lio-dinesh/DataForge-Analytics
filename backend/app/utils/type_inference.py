import re
from typing import Dict, Any, List, Optional
import pandas as pd
import numpy as np

def infer_column_type(series: pd.Series) -> str:
    """
    Intelligently infer column data type:
    'numeric_integer', 'numeric_float', 'datetime', 'boolean', 'category', 'text'
    """
    # Drop NAs for type deduction
    valid_series = series.dropna()
    if len(valid_series) == 0:
        return "empty"

    # Boolean check
    if pd.api.types.is_bool_dtype(series):
        return "boolean"
    if valid_series.isin([True, False, 0, 1, '0', '1', 'true', 'false', 'True', 'False', 'yes', 'no', 'Y', 'N']).all() and valid_series.nunique() <= 2:
        # Check if values are boolean-like
        str_vals = valid_series.astype(str).str.lower()
        if set(str_vals.unique()).issubset({'true', 'false', 'yes', 'no', 'y', 'n'}):
            return "boolean"

    # Datetime check
    if pd.api.types.is_datetime64_any_dtype(series):
        return "datetime"

    # Try date parsing if string
    if pd.api.types.is_object_dtype(series) or pd.api.types.is_string_dtype(series):
        sample = valid_series.head(100).astype(str)
        # Check if matches common date patterns (YYYY-MM-DD, DD/MM/YYYY, etc.)
        date_patterns = [
            r'^\d{4}[-/.]\d{1,2}[-/.]\d{1,2}',
            r'^\d{1,2}[-/.]\d{1,2}[-/.]\d{4}',
            r'^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}'
        ]
        match_count = sum(any(re.match(p, s.strip()) for p in date_patterns) for s in sample)
        if match_count / len(sample) >= 0.8:
            try:
                pd.to_datetime(sample, errors='raise', format='mixed')
                return "datetime"
            except Exception:
                pass

    # Numeric check
    if pd.api.types.is_numeric_dtype(series):
        if pd.api.types.is_integer_dtype(series):
            return "numeric_integer"
        # Check if floats are actually whole numbers
        if (valid_series % 1 == 0).all():
            return "numeric_integer"
        return "numeric_float"

    # Check for currency or percentage strings
    if pd.api.types.is_object_dtype(series) or pd.api.types.is_string_dtype(series):
        sample = valid_series.head(100).astype(str).str.strip()
        cleaned_sample = sample.str.replace(r'[\$,%€£¥\s]', '', regex=True).str.replace(',', '')
        numeric_convertible = pd.to_numeric(cleaned_sample, errors='coerce')
        if numeric_convertible.notna().sum() / len(sample) >= 0.85:
            if (numeric_convertible.dropna() % 1 == 0).all():
                return "numeric_integer"
            return "numeric_float"

    # Categorical vs Text based on cardinality
    unique_count = valid_series.nunique()
    total_count = len(valid_series)
    ratio = unique_count / total_count if total_count > 0 else 0

    if unique_count <= 50 or ratio < 0.08:
        return "category"

    return "text"

def clean_convertible_string_to_numeric(series: pd.Series) -> pd.Series:
    """Strips currency signs, commas, percentages, and casts to float/int where applicable."""
    if pd.api.types.is_numeric_dtype(series):
        return series

    cleaned = series.astype(str).str.strip()
    cleaned = cleaned.str.replace(r'[\$,€£¥\s]', '', regex=True).str.replace(',', '')
    
    # Handle percentage
    is_pct = cleaned.str.endswith('%')
    cleaned = cleaned.str.replace('%', '')

    numeric_vals = pd.to_numeric(cleaned, errors='coerce')
    # If percentage, scale
    numeric_vals = np.where(is_pct, numeric_vals / 100.0, numeric_vals)
    return pd.Series(numeric_vals, index=series.index)
