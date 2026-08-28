import re
import pandas as pd
import numpy as np
from typing import List, Dict, Any, Tuple

from backend.app.schemas.quality import DataQualityReport, QualityDimension, QualityIssue
from backend.app.services.ingestion_service import IngestionService
from backend.app.utils.type_inference import infer_column_type, clean_convertible_string_to_numeric
from backend.app.utils.logger import logger

class QualityScoreService:
    @staticmethod
    def assess_quality(dataset_id: str, dataset_type: str = "raw") -> DataQualityReport:
        df = IngestionService.get_dataset_df(dataset_id, dataset_type)
        total_rows = len(df)
        total_cols = len(df.columns)
        total_cells = total_rows * total_cols if total_rows > 0 else 1

        issues: List[QualityIssue] = []
        issue_counter = 1

        # ----------------------------------------------------
        # 1. COMPLETENESS (Weight: 0.25)
        # ----------------------------------------------------
        total_missing_cells = int(df.isna().sum().sum())
        missing_rate = total_missing_cells / total_cells
        # Penalize missing values
        completeness_score = max(0.0, min(100.0, round(100.0 - (missing_rate * 100 * 2.0), 1)))

        for col in df.columns:
            m_count = int(df[col].isna().sum())
            if m_count > 0:
                pct = round(m_count / total_rows * 100, 2)
                severity = "critical" if pct > 20 else ("warning" if pct > 3 else "info")
                issues.append(QualityIssue(
                    id=f"ISSUE-{issue_counter:03d}",
                    dimension="Completeness",
                    severity=severity,
                    column=str(col),
                    affected_rows=m_count,
                    affected_percentage=pct,
                    issue_type="missing_values",
                    message=f"Column '{col}' has {m_count} missing values ({pct}% of dataset).",
                    suggested_action=f"Apply imputation (median for numerical, mode for categorical) or drop if irrecoverable."
                ))
                issue_counter += 1

        # ----------------------------------------------------
        # 2. UNIQUENESS (Weight: 0.20)
        # ----------------------------------------------------
        duplicate_rows = int(df.duplicated().sum())
        dup_rate = duplicate_rows / total_rows if total_rows > 0 else 0
        uniqueness_score = max(0.0, min(100.0, round(100.0 - (dup_rate * 100 * 3.0), 1)))

        if duplicate_rows > 0:
            pct = round(duplicate_rows / total_rows * 100, 2)
            issues.append(QualityIssue(
                id=f"ISSUE-{issue_counter:03d}",
                dimension="Uniqueness",
                severity="warning" if pct < 5 else "critical",
                column=None,
                affected_rows=duplicate_rows,
                affected_percentage=pct,
                issue_type="duplicates",
                message=f"Found {duplicate_rows} duplicate rows ({pct}% of total records).",
                suggested_action="Deduplicate dataset keeping the first or last verified record."
            ))
            issue_counter += 1

        # Check ID column uniqueness if any
        id_cols = [c for c in df.columns if any(k in c.lower() for k in ["id", "code", "key"])]
        for c in id_cols:
            non_null = df[c].dropna()
            if len(non_null) > 0 and non_null.nunique() < len(non_null):
                dups_in_id = len(non_null) - non_null.nunique()
                pct = round(dups_in_id / len(non_null) * 100, 2)
                issues.append(QualityIssue(
                    id=f"ISSUE-{issue_counter:03d}",
                    dimension="Uniqueness",
                    severity="critical",
                    column=str(c),
                    affected_rows=dups_in_id,
                    affected_percentage=pct,
                    issue_type="duplicate_keys",
                    message=f"Primary identifier column '{c}' contains {dups_in_id} duplicate key values.",
                    suggested_action="Investigate upstream ETL pipeline for key collision."
                ))
                issue_counter += 1

        # ----------------------------------------------------
        # 3. VALIDITY (Weight: 0.20)
        # ----------------------------------------------------
        invalid_cells_count = 0
        for col in df.columns:
            series = df[col].dropna()
            col_lower = col.lower()
            
            # Check negative numbers in quantity, price, revenue, age, rating
            if any(k in col_lower for k in ["quantity", "qty", "price", "revenue", "sales", "age", "rating", "count"]):
                num_series = clean_convertible_string_to_numeric(series)
                neg_count = int((num_series < 0).sum())
                if neg_count > 0:
                    invalid_cells_count += neg_count
                    pct = round(neg_count / total_rows * 100, 2)
                    issues.append(QualityIssue(
                        id=f"ISSUE-{issue_counter:03d}",
                        dimension="Validity",
                        severity="critical",
                        column=str(col),
                        affected_rows=neg_count,
                        affected_percentage=pct,
                        issue_type="invalid_range",
                        message=f"Column '{col}' has {neg_count} negative values in a non-negative domain.",
                        suggested_action="Convert to absolute values or filter corrupted transaction rows."
                    ))
                    issue_counter += 1

            # Check impossible age (e.g. < 0 or > 120)
            if "age" in col_lower:
                num_series = clean_convertible_string_to_numeric(series)
                bad_age = int(((num_series < 0) | (num_series > 120)).sum())
                if bad_age > 0:
                    invalid_cells_count += bad_age
                    pct = round(bad_age / total_rows * 100, 2)
                    issues.append(QualityIssue(
                        id=f"ISSUE-{issue_counter:03d}",
                        dimension="Validity",
                        severity="warning",
                        column=str(col),
                        affected_rows=bad_age,
                        affected_percentage=pct,
                        issue_type="impossible_age",
                        message=f"Column '{col}' contains {bad_age} impossible age values (<0 or >120).",
                        suggested_action="Clamp to realistic age distribution (e.g. 18-99) or replace with median."
                    ))
                    issue_counter += 1

            # Check invalid date formats/impossible dates
            if any(k in col_lower for k in ["date", "time", "timestamp", "dob"]):
                if df[col].dtype == object:
                    sample = series.head(200).astype(str)
                    unparseable = 0
                    for val in sample:
                        try:
                            pd.to_datetime(val, errors='raise', format='mixed')
                        except Exception:
                            unparseable += 1
                    if unparseable > 0:
                        invalid_cells_count += unparseable
                        pct = round(unparseable / len(sample) * 100, 2)
                        issues.append(QualityIssue(
                            id=f"ISSUE-{issue_counter:03d}",
                            dimension="Validity",
                            severity="warning",
                            column=str(col),
                            affected_rows=unparseable,
                            affected_percentage=pct,
                            issue_type="invalid_date",
                            message=f"Column '{col}' has unparseable or out-of-bounds calendar date entries.",
                            suggested_action="Standardize to ISO-8601 YYYY-MM-DD format and coerce invalid dates."
                        ))
                        issue_counter += 1

        validity_rate = invalid_cells_count / total_cells
        validity_score = max(0.0, min(100.0, round(100.0 - (validity_rate * 100 * 5.0), 1)))

        # ----------------------------------------------------
        # 4. CONSISTENCY (Weight: 0.15)
        # ----------------------------------------------------
        inconsistent_cells = 0
        for col in df.columns:
            if df[col].dtype == object:
                clean_s = df[col].dropna().astype(str)
                if len(clean_s) > 0:
                    # Check casing discrepancies (e.g. "Male", "male", "MALE")
                    unique_raw = clean_s.unique()
                    unique_lower = set(s.lower().strip() for s in unique_raw)
                    if len(unique_raw) > len(unique_lower) and len(unique_lower) <= 30:
                        diff = len(unique_raw) - len(unique_lower)
                        inconsistent_cells += diff * 10
                        issues.append(QualityIssue(
                            id=f"ISSUE-{issue_counter:03d}",
                            dimension="Consistency",
                            severity="warning",
                            column=str(col),
                            affected_rows=diff * 10,
                            affected_percentage=round(diff * 10 / total_rows * 100, 2),
                            issue_type="inconsistent_casing",
                            message=f"Categorical column '{col}' has {diff} duplicate semantic categories due to mixed letter casing or whitespace.",
                            suggested_action="Normalize strings by trimming whitespace and applying title/upper case standardization."
                        ))
                        issue_counter += 1

                    # Check mixed currency/number formatting (e.g. "$100" and "100")
                    has_currency = clean_s.str.contains(r'[\$,€£¥%]', regex=True).any()
                    has_plain_numeric = clean_s.str.match(r'^\d+(\.\d+)?$').any()
                    if has_currency and has_plain_numeric:
                        inconsistent_cells += int(clean_s.str.contains(r'[\$,€£¥%]', regex=True).sum())
                        issues.append(QualityIssue(
                            id=f"ISSUE-{issue_counter:03d}",
                            dimension="Consistency",
                            severity="info",
                            column=str(col),
                            affected_rows=inconsistent_cells,
                            affected_percentage=round(inconsistent_cells / total_rows * 100, 2),
                            issue_type="mixed_formatting",
                            message=f"Column '{col}' mixes currency/percentage symbols with plain numbers.",
                            suggested_action="Standardize column to a pure numerical float/integer representation."
                        ))
                        issue_counter += 1

        consistency_rate = inconsistent_cells / total_cells
        consistency_score = max(0.0, min(100.0, round(100.0 - (consistency_rate * 100 * 3.0), 1)))

        # ----------------------------------------------------
        # 5. SCHEMA CONFORMITY (Weight: 0.10)
        # ----------------------------------------------------
        # Check column names for spaces, special symbols, unparsed data types
        bad_col_names = [c for c in df.columns if re.search(r'[^a-zA-Z0-9_]', str(c))]
        schema_conformity_score = 100.0
        if bad_col_names:
            schema_conformity_score -= min(30.0, len(bad_col_names) * 5.0)
            issues.append(QualityIssue(
                id=f"ISSUE-{issue_counter:03d}",
                dimension="Schema Conformity",
                severity="info",
                column=None,
                affected_rows=0,
                affected_percentage=0.0,
                issue_type="naming_convention",
                message=f"Columns {bad_col_names} contain special characters or spaces that may impact SQL queries.",
                suggested_action="Convert column headers to snake_case."
            ))
            issue_counter += 1

        # ----------------------------------------------------
        # 6. OUTLIER HEALTH (Weight: 0.10)
        # ----------------------------------------------------
        total_outliers = 0
        numeric_cols = []
        for col in df.columns:
            inferred = infer_column_type(df[col])
            if inferred in ["numeric_integer", "numeric_float"]:
                num_series = clean_convertible_string_to_numeric(df[col].dropna())
                if len(num_series) >= 10:
                    numeric_cols.append(col)
                    q25 = num_series.quantile(0.25)
                    q75 = num_series.quantile(0.75)
                    iqr = q75 - q25
                    if iqr > 0:
                        lower_b = q25 - 1.5 * iqr
                        upper_b = q75 + 1.5 * iqr
                        col_outliers = int(((num_series < lower_b) | (num_series > upper_b)).sum())
                        if col_outliers > 0:
                            total_outliers += col_outliers
                            pct = round(col_outliers / total_rows * 100, 2)
                            if pct > 1.0:
                                issues.append(QualityIssue(
                                    id=f"ISSUE-{issue_counter:03d}",
                                    dimension="Outlier Health",
                                    severity="info" if pct < 3 else "warning",
                                    column=str(col),
                                    affected_rows=col_outliers,
                                    affected_percentage=pct,
                                    issue_type="statistical_outliers",
                                    message=f"Column '{col}' has {col_outliers} statistical outliers ({pct}% of rows beyond 1.5x IQR).",
                                    suggested_action="Review high leverage records; consider winsorizing or capping if appropriate."
                                ))
                                issue_counter += 1

        outlier_rate = total_outliers / total_rows if total_rows > 0 else 0
        outlier_health_score = max(0.0, min(100.0, round(100.0 - (outlier_rate * 100 * 1.5), 1)))

        # ----------------------------------------------------
        # OVERALL WEIGHTED SCORE
        # ----------------------------------------------------
        dim_completeness = QualityDimension(
            name="Completeness",
            score=completeness_score,
            weight=0.25,
            description="Evaluates absence of missing, NaN, or null values across all columns.",
            status="optimal" if completeness_score >= 95 else ("acceptable" if completeness_score >= 80 else "needs_attention"),
            impact_factor=f"{total_missing_cells} missing cells ({round(missing_rate*100, 1)}%)"
        )
        dim_uniqueness = QualityDimension(
            name="Uniqueness",
            score=uniqueness_score,
            weight=0.20,
            description="Evaluates row-level duplicate rates and identifier entity collisions.",
            status="optimal" if uniqueness_score >= 95 else ("acceptable" if uniqueness_score >= 80 else "needs_attention"),
            impact_factor=f"{duplicate_rows} duplicate rows ({round(dup_rate*100, 1)}%)"
        )
        dim_validity = QualityDimension(
            name="Validity",
            score=validity_score,
            weight=0.20,
            description="Evaluates adherence to domain constraints (non-negative metrics, calendar bounds).",
            status="optimal" if validity_score >= 95 else ("acceptable" if validity_score >= 80 else "needs_attention"),
            impact_factor=f"{invalid_cells_count} invalid cell constraints"
        )
        dim_consistency = QualityDimension(
            name="Consistency",
            score=consistency_score,
            weight=0.15,
            description="Evaluates categorical casing uniformity and format standardizations.",
            status="optimal" if consistency_score >= 95 else ("acceptable" if consistency_score >= 80 else "needs_attention"),
            impact_factor=f"{inconsistent_cells} casing or format divergences"
        )
        dim_schema = QualityDimension(
            name="Schema Conformity",
            score=schema_conformity_score,
            weight=0.10,
            description="Evaluates column header syntax, type alignment, and database readiness.",
            status="optimal" if schema_conformity_score >= 95 else ("acceptable" if schema_conformity_score >= 80 else "needs_attention"),
            impact_factor=f"{len(bad_col_names)} non-standard column headers"
        )
        dim_outlier = QualityDimension(
            name="Outlier Health",
            score=outlier_health_score,
            weight=0.10,
            description="Evaluates distribution skewness and prevalence of extreme statistical anomalies.",
            status="optimal" if outlier_health_score >= 95 else ("acceptable" if outlier_health_score >= 80 else "needs_attention"),
            impact_factor=f"{total_outliers} outlier points detected"
        )

        overall_score = round(
            (completeness_score * 0.25) +
            (uniqueness_score * 0.20) +
            (validity_score * 0.20) +
            (consistency_score * 0.15) +
            (schema_conformity_score * 0.10) +
            (outlier_health_score * 0.10),
            1
        )

        if overall_score >= 92:
            grade = "A+ (Excellent)"
            summary = "Dataset exhibits high structural integrity, minimal missing values, and high readiness for production analytics."
        elif overall_score >= 80:
            grade = "A (Good)"
            summary = "Dataset has good overall quality with minor anomalies in missing fields or categorical standardizations."
        elif overall_score >= 65:
            grade = "B (Fair)"
            summary = "Dataset requires automated cleaning for missing records, duplicate rows, or inconsistent formatting before reliable modeling."
        elif overall_score >= 50:
            grade = "C (Poor)"
            summary = "Significant data quality issues detected across multiple dimensions including missing values and invalid ranges."
        else:
            grade = "D (Critical)"
            summary = "Critical data quality defects detected. Immediate cleaning and remediation required."

        critical_c = sum(1 for i in issues if i.severity == "critical")
        warning_c = sum(1 for i in issues if i.severity == "warning")
        info_c = sum(1 for i in issues if i.severity == "info")

        report = DataQualityReport(
            dataset_id=dataset_id,
            overall_score=overall_score,
            grade=grade,
            summary=summary,
            dimensions=[
                dim_completeness,
                dim_uniqueness,
                dim_validity,
                dim_consistency,
                dim_schema,
                dim_outlier
            ],
            issues=issues,
            total_issues_count=len(issues),
            critical_issues_count=critical_c,
            warning_issues_count=warning_c,
            info_issues_count=info_c
        )
        logger.info(f"Assessed quality for dataset {dataset_id}: Score {overall_score}/100, Grade {grade}")
        return report
