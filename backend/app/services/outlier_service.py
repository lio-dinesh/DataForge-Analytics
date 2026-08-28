import pandas as pd
import numpy as np
from typing import List, Dict, Any, Optional

from backend.app.schemas.outlier import (
    OutlierDetectionConfig, ColumnOutlierDetail, OutlierAnalysisReport, OutlierRemediationRequest
)
from backend.app.services.ingestion_service import IngestionService
from backend.app.utils.file_handler import save_processed_dataframe
from backend.app.utils.type_inference import infer_column_type, clean_convertible_string_to_numeric
from backend.app.utils.logger import logger

class OutlierService:
    @staticmethod
    def detect_outliers(
        dataset_id: str,
        dataset_type: str = "cleaned",
        config: Optional[OutlierDetectionConfig] = None
    ) -> OutlierAnalysisReport:
        if config is None:
            config = OutlierDetectionConfig()

        df = IngestionService.get_dataset_df(dataset_id, dataset_type)
        details: List[ColumnOutlierDetail] = []
        
        # Pick numeric columns
        target_cols = config.columns or [
            col for col in df.columns
            if infer_column_type(df[col]) in ["numeric_integer", "numeric_float"] or pd.api.types.is_numeric_dtype(df[col])
        ]

        total_outliers = 0
        cols_with_outliers = 0

        for col in target_cols:
            if col not in df.columns:
                continue

            num_series = clean_convertible_string_to_numeric(df[col].dropna())
            if len(num_series) < 5:
                continue

            lower_bound = 0.0
            upper_bound = 0.0
            outlier_mask = pd.Series(False, index=num_series.index)

            if config.method == "iqr":
                q25 = float(num_series.quantile(0.25))
                q75 = float(num_series.quantile(0.75))
                iqr = q75 - q25
                k = config.iqr_multiplier
                lower_bound = round(q25 - k * iqr, 2)
                upper_bound = round(q75 + k * iqr, 2)
                outlier_mask = (num_series < lower_bound) | (num_series > upper_bound)

            elif config.method == "zscore":
                mean_val = float(num_series.mean())
                std_val = float(num_series.std()) if len(num_series) > 1 else 1.0
                if std_val == 0:
                    std_val = 1e-6
                z_scores = (num_series - mean_val) / std_val
                thresh = config.zscore_threshold
                lower_bound = round(mean_val - thresh * std_val, 2)
                upper_bound = round(mean_val + thresh * std_val, 2)
                outlier_mask = z_scores.abs() > thresh

            outlier_vals = num_series[outlier_mask]
            outlier_count = int(len(outlier_vals))
            outlier_pct = round((outlier_count / len(num_series) * 100) if len(num_series) > 0 else 0.0, 2)

            if outlier_count > 0:
                cols_with_outliers += 1
                total_outliers += outlier_count

            min_outlier = round(float(outlier_vals.min()), 2) if outlier_count > 0 else None
            max_outlier = round(float(outlier_vals.max()), 2) if outlier_count > 0 else None
            sample_outliers = [round(float(x), 2) for x in outlier_vals.head(5).tolist()]

            details.append(ColumnOutlierDetail(
                column_name=str(col),
                total_count=len(num_series),
                outlier_count=outlier_count,
                outlier_percentage=outlier_pct,
                method_used=config.method.upper(),
                lower_bound=lower_bound,
                upper_bound=upper_bound,
                min_outlier=min_outlier,
                max_outlier=max_outlier,
                sample_outliers=sample_outliers
            ))

        report = OutlierAnalysisReport(
            dataset_id=dataset_id,
            dataset_type=dataset_type,
            method_used=config.method.upper(),
            total_numeric_columns=len(target_cols),
            columns_with_outliers_count=cols_with_outliers,
            total_outliers_detected=total_outliers,
            details=details
        )
        logger.info(f"Outlier analysis for {dataset_id} ({config.method}): {total_outliers} outliers detected across {cols_with_outliers} columns.")
        return report

    @staticmethod
    def remediate_outliers(dataset_id: str, req: OutlierRemediationRequest) -> Dict[str, Any]:
        """Applies chosen outlier strategy (flag, keep, remove_rows, winsorize) to the dataset."""
        df = IngestionService.get_dataset_df(dataset_id, "cleaned")
        col = req.column_name
        if col not in df.columns:
            raise ValueError(f"Column '{col}' not found in dataset")

        num_series = clean_convertible_string_to_numeric(df[col])
        
        # Calculate bounds
        if req.method == "iqr":
            q25 = float(num_series.quantile(0.25))
            q75 = float(num_series.quantile(0.75))
            iqr = q75 - q25
            lower_b = q25 - req.threshold * iqr
            upper_b = q75 + req.threshold * iqr
        else:
            mean = float(num_series.mean())
            std = float(num_series.std()) if len(num_series) > 1 else 1.0
            lower_b = mean - req.threshold * std
            upper_b = mean + req.threshold * std

        outlier_mask = (num_series < lower_b) | (num_series > upper_b)
        affected = int(outlier_mask.sum())

        if req.strategy == "winsorize":
            # Cap at bounds
            capped = num_series.clip(lower=lower_b, upper=upper_b)
            df[col] = capped
            message = f"Winsorized/capped {affected} values in '{col}' to range [{lower_b:.2f}, {upper_b:.2f}]."
        elif req.strategy == "remove_rows":
            df = df[~outlier_mask].reset_index(drop=True)
            message = f"Removed {affected} rows with outlier values in '{col}'."
        elif req.strategy == "flag":
            df[f"{col}_is_outlier"] = outlier_mask
            message = f"Flagged {affected} records in new column '{col}_is_outlier'."
        else: # keep
            message = f"Kept all {affected} outlier observations as legitimate domain signals."

        save_processed_dataframe(df, dataset_id, "cleaned")
        logger.info(f"Remediated outliers in {col} ({req.strategy}): {message}")

        return {
            "success": True,
            "column": col,
            "strategy": req.strategy,
            "records_affected": affected,
            "message": message,
            "new_total_rows": len(df)
        }
