import datetime
from pathlib import Path
from typing import Dict, Any, List, Optional
import pandas as pd
import numpy as np
import re

from backend.app.schemas.cleaning import CleaningConfig, CleaningResult, CleaningAuditLogEntry, BeforeAfterMetric
from backend.app.services.ingestion_service import IngestionService
from backend.app.utils.file_handler import save_processed_dataframe
from backend.app.utils.type_inference import infer_column_type, clean_convertible_string_to_numeric
from backend.app.utils.logger import logger

class CleaningService:
    @staticmethod
    def clean_dataset(dataset_id: str, config: CleaningConfig) -> CleaningResult:
        df_raw = IngestionService.get_dataset_df(dataset_id, "raw")
        df = df_raw.copy()
        
        audit_logs: List[CleaningAuditLogEntry] = []
        
        # Initial metrics
        before_rows = len(df)
        before_missing_cells = int(df.isna().sum().sum())
        before_duplicates = int(df.duplicated().sum())

        def log_step(step_name: str, column: Optional[str], action: str, count: int, details: str):
            audit_logs.append(CleaningAuditLogEntry(
                timestamp=datetime.datetime.now().strftime("%H:%M:%S"),
                step_name=step_name,
                column=column,
                action_applied=action,
                records_affected=count,
                details=details
            ))

        # ----------------------------------------------------
        # 1. DUPLICATE REMOVAL
        # ----------------------------------------------------
        if config.handle_duplicates == "remove":
            dup_count = int(df.duplicated().sum())
            if dup_count > 0:
                df = df.drop_duplicates().reset_index(drop=True)
                log_step(
                    "Deduplication", None, "drop_duplicates", dup_count,
                    f"Removed {dup_count} identical row duplicates across all columns."
                )

        # ----------------------------------------------------
        # 2. STRING & NUMERIC TYPE STANDARDIZATION
        # ----------------------------------------------------
        if config.clean_currency_percentage:
            for col in df.columns:
                inferred = infer_column_type(df[col])
                if pd.api.types.is_string_dtype(df[col]) or df[col].dtype == object or inferred in ["numeric_integer", "numeric_float"]:
                    sample = df[col].dropna().astype(str)
                    has_curr_or_pct = sample.str.contains(r'[\$,€£¥%]', regex=True).any()
                    if has_curr_or_pct or inferred in ["numeric_integer", "numeric_float"]:
                        cleaned_num = clean_convertible_string_to_numeric(df[col])
                        if cleaned_num.notna().sum() > 0:
                            conv_count = int(cleaned_num.notna().sum())
                            df[col] = cleaned_num
                            log_step(
                                "Type Standardization", str(col), "parse_currency_percentage", conv_count,
                                f"Standardized column '{col}' to numeric representation."
                            )

        # ----------------------------------------------------
        # 3. DATE STANDARDIZATION
        # ----------------------------------------------------
        if config.standardize_dates:
            for col in df.columns:
                inferred = infer_column_type(df[col])
                if inferred == "datetime" or any(k in str(col).lower() for k in ["date", "time", "timestamp"]):
                    try:
                        converted_dates = pd.to_datetime(df[col], errors='coerce', format='mixed')
                        valid_c = int(converted_dates.notna().sum())
                        if valid_c > 0:
                            df[col] = converted_dates.dt.strftime("%Y-%m-%d")
                            log_step(
                                "Date Normalization", str(col), "to_iso_date", valid_c,
                                f"Standardized mixed date strings in '{col}' to ISO-8601 YYYY-MM-DD format."
                            )
                    except Exception as e:
                        logger.warning(f"Could not convert date column {col}: {e}")

        # ----------------------------------------------------
        # 4. TEXT & CATEGORICAL NORMALIZATION
        # ----------------------------------------------------
        if config.standardize_text:
            gender_map = {
                "m": "Male", "male": "Male", "m.": "Male",
                "f": "Female", "female": "Female", "f.": "Female"
            }
            category_synonyms = {
                "home &amp; kitchen": "Home & Kitchen",
                "home & kitchen": "Home & Kitchen",
                "electronics": "Electronics",
                "fashion": "Fashion",
                "books": "Books",
                "sports": "Sports",
                "beauty": "Beauty"
            }

            for col in df.columns:
                if pd.api.types.is_string_dtype(df[col]) or df[col].dtype == object:
                    # Strip leading/trailing whitespaces
                    s = df[col].astype(str).str.strip()
                    # Keep nulls
                    s = s.replace({"nan": np.nan, "None": np.nan, "": np.nan})
                    
                    # Normalize common categorical columns
                    if "gender" in str(col).lower():
                        normalized_g = s.str.lower().map(gender_map).fillna(s.str.title())
                        norm_count = int((s != normalized_g).sum())
                        df[col] = normalized_g
                        if norm_count > 0:
                            log_step(
                                "Categorical Standardization", str(col), "normalize_gender", norm_count,
                                f"Mapped {norm_count} gender variant entries to standard categories."
                            )
                    elif "category" in str(col).lower():
                        normalized_cat = s.str.lower().map(category_synonyms).fillna(s.str.title())
                        norm_count = int((s != normalized_cat).sum())
                        df[col] = normalized_cat
                        if norm_count > 0:
                            log_step(
                                "Categorical Standardization", str(col), "normalize_categories", norm_count,
                                f"Mapped {norm_count} category variants to clean title-cased labels."
                            )
                    else:
                        df[col] = s

        # ----------------------------------------------------
        # 5. REMEDIATE INVALID VALUES (Negative numbers, impossible ages)
        # ----------------------------------------------------
        if config.remediate_invalid_values:
            for col in df.columns:
                col_l = str(col).lower()
                if any(k in col_l for k in ["quantity", "qty", "price", "revenue", "sales", "rating"]):
                    if pd.api.types.is_numeric_dtype(df[col]):
                        neg_mask = df[col] < 0
                        neg_c = int(neg_mask.sum())
                        if neg_c > 0:
                            df[col] = df[col].abs()
                            log_step(
                                "Invalid Value Remediation", str(col), "absolute_value", neg_c,
                                f"Fixed {neg_c} negative values in non-negative column '{col}' to positive values."
                            )

                if "age" in col_l and pd.api.types.is_numeric_dtype(df[col]):
                    bad_age_mask = (df[col] < 16) | (df[col] > 105)
                    bad_age_c = int(bad_age_mask.sum())
                    if bad_age_c > 0:
                        valid_ages = df.loc[~bad_age_mask, col].dropna()
                        median_age = valid_ages.median() if len(valid_ages) > 0 else 30
                        df.loc[bad_age_mask, col] = median_age
                        log_step(
                            "Invalid Value Remediation", str(col), "clamp_to_median", bad_age_c,
                            f"Replaced {bad_age_c} impossible age records (<16 or >105) with valid median age ({median_age:.0f})."
                        )

        # ----------------------------------------------------
        # 6. MISSING VALUE IMPUTATION
        # ----------------------------------------------------
        for col in df.columns:
            missing_c = int(df[col].isna().sum())
            if missing_c == 0:
                continue

            inferred = infer_column_type(df[col])
            
            # Numeric columns
            if inferred in ["numeric_integer", "numeric_float"] or pd.api.types.is_numeric_dtype(df[col]):
                num_col_clean = clean_convertible_string_to_numeric(df[col])
                df[col] = num_col_clean
                strat = config.handle_missing_numeric
                if strat == "median":
                    med_val = float(df[col].median()) if len(df[col].dropna()) > 0 else 0.0
                    df[col] = df[col].fillna(med_val)
                    log_step(
                        "Imputation", str(col), f"fill_median ({med_val:.2f})", missing_c,
                        f"Imputed {missing_c} missing numeric values in '{col}' using column median."
                    )
                elif strat == "mean":
                    mean_val = float(df[col].mean()) if len(df[col].dropna()) > 0 else 0.0
                    df[col] = df[col].fillna(mean_val)
                    log_step(
                        "Imputation", str(col), f"fill_mean ({mean_val:.2f})", missing_c,
                        f"Imputed {missing_c} missing numeric values in '{col}' using column mean."
                    )
                elif strat == "zero":
                    df[col] = df[col].fillna(0)
                    log_step(
                        "Imputation", str(col), "fill_zero", missing_c,
                        f"Imputed {missing_c} missing numeric values in '{col}' with 0."
                    )
                elif strat == "constant":
                    c_val = config.numeric_constant_value or 0.0
                    df[col] = df[col].fillna(c_val)
                    log_step(
                        "Imputation", str(col), f"fill_constant ({c_val})", missing_c,
                        f"Imputed {missing_c} missing numeric values in '{col}' with constant {c_val}."
                    )
                elif strat == "drop_row":
                    df = df.dropna(subset=[col]).reset_index(drop=True)
                    log_step(
                        "Imputation", str(col), "drop_na_rows", missing_c,
                        f"Dropped {missing_c} rows containing null values in column '{col}'."
                    )

            # Categorical / Text columns
            elif inferred in ["category", "text"] or pd.api.types.is_string_dtype(df[col]) or df[col].dtype == object:
                strat = config.handle_missing_categorical
                if strat == "mode":
                    mode_series = df[col].dropna().mode()
                    mode_val = str(mode_series[0]) if len(mode_series) > 0 else "Unknown"
                    df[col] = df[col].fillna(mode_val)
                    log_step(
                        "Imputation", str(col), f"fill_mode ({mode_val})", missing_c,
                        f"Imputed {missing_c} missing categorical values in '{col}' using most frequent category ('{mode_val}')."
                    )
                elif strat == "unknown":
                    c_val = config.categorical_constant_value or "Unknown"
                    df[col] = df[col].fillna(c_val)
                    log_step(
                        "Imputation", str(col), f"fill_constant ({c_val})", missing_c,
                        f"Imputed {missing_c} missing values in '{col}' with '{c_val}'."
                    )
                elif strat == "drop_row":
                    df = df.dropna(subset=[col]).reset_index(drop=True)
                    log_step(
                        "Imputation", str(col), "drop_na_rows", missing_c,
                        f"Dropped {missing_c} rows with missing category in '{col}'."
                    )

            # Date columns
            elif inferred == "datetime":
                strat = config.handle_missing_date
                if strat == "ffill":
                    df[col] = df[col].ffill().bfill()
                    log_step(
                        "Imputation", str(col), "forward_backward_fill", missing_c,
                        f"Imputed {missing_c} missing date values in '{col}' using sequential forward/backward propagation."
                    )
                elif strat == "drop_row":
                    df = df.dropna(subset=[col]).reset_index(drop=True)
                    log_step(
                        "Imputation", str(col), "drop_na_rows", missing_c,
                        f"Dropped {missing_c} rows with missing dates in '{col}'."
                    )

        # ----------------------------------------------------
        # 7. SAVE PROCESSED DATASET
        # ----------------------------------------------------
        cleaned_path = save_processed_dataframe(df, dataset_id, "cleaned")
        
        after_rows = len(df)
        after_missing_cells = int(df.isna().sum().sum())
        after_duplicates = int(df.duplicated().sum())

        # Comparison metrics
        metrics: List[BeforeAfterMetric] = [
            BeforeAfterMetric(
                metric_name="Total Records (Rows)",
                before_value=before_rows,
                after_value=after_rows,
                delta=after_rows - before_rows,
                change_type="neutral" if after_rows == before_rows else "improved"
            ),
            BeforeAfterMetric(
                metric_name="Missing Cells",
                before_value=before_missing_cells,
                after_value=after_missing_cells,
                delta=after_missing_cells - before_missing_cells,
                change_type="improved" if after_missing_cells < before_missing_cells else "neutral"
            ),
            BeforeAfterMetric(
                metric_name="Duplicate Rows",
                before_value=before_duplicates,
                after_value=after_duplicates,
                delta=after_duplicates - before_duplicates,
                change_type="improved" if after_duplicates < before_duplicates else "neutral"
            ),
            BeforeAfterMetric(
                metric_name="Data Completeness %",
                before_value=round((1.0 - before_missing_cells / (before_rows * len(df.columns) if before_rows > 0 else 1)) * 100, 2),
                after_value=round((1.0 - after_missing_cells / (after_rows * len(df.columns) if after_rows > 0 else 1)) * 100, 2),
                delta=round((after_missing_cells - before_missing_cells) * -1, 2),
                change_type="improved"
            )
        ]

        logger.info(f"Cleaning completed for {dataset_id}: Rows {before_rows} -> {after_rows}, Missing {before_missing_cells} -> {after_missing_cells}")

        return CleaningResult(
            dataset_id=dataset_id,
            success=True,
            message="Automated cleaning pipeline executed successfully.",
            before_rows=before_rows,
            after_rows=after_rows,
            before_missing_cells=before_missing_cells,
            after_missing_cells=after_missing_cells,
            before_duplicates=before_duplicates,
            after_duplicates=after_duplicates,
            metrics_comparison=metrics,
            audit_logs=audit_logs,
            cleaned_file_url=f"/api/reports/download/{dataset_id}/cleaned"
        )
