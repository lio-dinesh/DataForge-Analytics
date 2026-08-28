import pandas as pd
import numpy as np
from typing import List, Dict, Any, Optional

from backend.app.schemas.profiling import DatasetProfile, ColumnProfile
from backend.app.utils.type_inference import infer_column_type, clean_convertible_string_to_numeric
from backend.app.services.ingestion_service import IngestionService
from backend.app.utils.logger import logger

class ProfilingService:
    @staticmethod
    def profile_dataset(dataset_id: str, dataset_type: str = "raw") -> DatasetProfile:
        df = IngestionService.get_dataset_df(dataset_id, dataset_type)
        
        total_rows = len(df)
        total_columns = len(df.columns)
        total_cells = total_rows * total_columns if total_rows > 0 else 0
        
        memory_usage_mb = round(df.memory_usage(deep=True).sum() / (1024 * 1024), 2)
        
        # Duplicates
        duplicate_rows_count = int(df.duplicated().sum())
        duplicate_rows_percentage = round((duplicate_rows_count / total_rows * 100) if total_rows > 0 else 0.0, 2)
        
        # Missing values
        total_missing_cells = int(df.isna().sum().sum())
        overall_missing_percentage = round((total_missing_cells / total_cells * 100) if total_cells > 0 else 0.0, 2)
        
        column_profiles: List[ColumnProfile] = []
        num_count = 0
        cat_count = 0
        dt_count = 0
        bool_count = 0

        for col_name in df.columns:
            series = df[col_name]
            inferred = infer_column_type(series)
            dtype_str = str(series.dtype)
            
            missing_c = int(series.isna().sum())
            missing_pct = round((missing_c / total_rows * 100) if total_rows > 0 else 0.0, 2)
            
            non_null = series.dropna()
            unique_c = int(non_null.nunique())
            cardinality_ratio = round(unique_c / total_rows if total_rows > 0 else 0.0, 4)
            
            # Numeric stats
            mean_val = None
            median_val = None
            std_val = None
            min_val = None
            max_val = None
            q25 = None
            q50 = None
            q75 = None
            top_vals = None
            
            if inferred in ["numeric_integer", "numeric_float"]:
                num_count += 1
                num_series = clean_convertible_string_to_numeric(non_null)
                if len(num_series.dropna()) > 0:
                    mean_val = round(float(num_series.mean()), 2)
                    median_val = round(float(num_series.median()), 2)
                    std_val = round(float(num_series.std()), 2) if len(num_series) > 1 else 0.0
                    min_val = round(float(num_series.min()), 2)
                    max_val = round(float(num_series.max()), 2)
                    q25 = round(float(num_series.quantile(0.25)), 2)
                    q50 = round(float(num_series.quantile(0.50)), 2)
                    q75 = round(float(num_series.quantile(0.75)), 2)
            elif inferred == "datetime":
                dt_count += 1
                try:
                    dt_series = pd.to_datetime(non_null, errors='coerce').dropna()
                    if len(dt_series) > 0:
                        min_val = dt_series.min().strftime("%Y-%m-%d")
                        max_val = dt_series.max().strftime("%Y-%m-%d")
                except Exception:
                    pass
            elif inferred == "boolean":
                bool_count += 1
            else:
                cat_count += 1

            # Top values frequency for categorical / text / low-cardinality
            if unique_c <= 100 and len(non_null) > 0:
                val_counts = non_null.astype(str).value_counts().head(5)
                top_vals = [{"value": str(k), "count": int(v), "percentage": round(v / total_rows * 100, 1)} for k, v in val_counts.items()]

            # Sample values (up to 5 distinct non-null)
            sample_vals = [str(x) for x in non_null.unique()[:5]]

            col_prof = ColumnProfile(
                name=str(col_name),
                data_type=dtype_str,
                inferred_type=inferred,
                missing_count=missing_c,
                missing_percentage=missing_pct,
                unique_count=unique_c,
                cardinality_ratio=cardinality_ratio,
                mean=mean_val,
                median=median_val,
                std=std_val,
                min_val=min_val,
                max_val=max_val,
                q25=q25,
                q50=q50,
                q75=q75,
                top_values=top_vals,
                sample_values=sample_vals
            )
            column_profiles.append(col_prof)

        profile = DatasetProfile(
            dataset_id=dataset_id,
            dataset_type=dataset_type,
            total_rows=total_rows,
            total_columns=total_columns,
            memory_usage_mb=memory_usage_mb,
            duplicate_rows_count=duplicate_rows_count,
            duplicate_rows_percentage=duplicate_rows_percentage,
            total_cells=total_cells,
            total_missing_cells=total_missing_cells,
            overall_missing_percentage=overall_missing_percentage,
            numerical_columns_count=num_count,
            categorical_columns_count=cat_count,
            datetime_columns_count=dt_count,
            boolean_columns_count=bool_count,
            columns=column_profiles
        )
        logger.info(f"Generated profile for dataset {dataset_id} ({dataset_type})")
        return profile
