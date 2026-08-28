import yaml
from pathlib import Path
from typing import Dict, Any, List, Optional
import pandas as pd

from backend.app.config import CONFIG_DIR
from backend.app.schemas.validation import ColumnSchemaRule, SchemaValidationResult, DatasetValidationReport
from backend.app.services.ingestion_service import IngestionService
from backend.app.utils.type_inference import infer_column_type, clean_convertible_string_to_numeric
from backend.app.utils.logger import logger

class ValidationService:
    @staticmethod
    def load_schema_rules(custom_schema_path: Optional[Path] = None) -> Dict[str, ColumnSchemaRule]:
        path = custom_schema_path or (CONFIG_DIR / "default_schema.yaml")
        if not path.exists():
            return {}
        
        with open(path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f)
            
        columns_data = data.get("columns", {})
        rules = {}
        for col_name, rule_dict in columns_data.items():
            rules[col_name] = ColumnSchemaRule(
                name=col_name,
                expected_type=rule_dict.get("type", "string"),
                required=rule_dict.get("required", False),
                allow_null=rule_dict.get("allow_null", True),
                min_value=rule_dict.get("min"),
                max_value=rule_dict.get("max"),
                allowed_values=rule_dict.get("allowed_values"),
                regex_pattern=rule_dict.get("pattern")
            )
        return rules

    @staticmethod
    def validate_dataset(
        dataset_id: str,
        dataset_type: str = "raw",
        custom_rules: Optional[Dict[str, ColumnSchemaRule]] = None
    ) -> DatasetValidationReport:
        df = IngestionService.get_dataset_df(dataset_id, dataset_type)
        rules = custom_rules if custom_rules is not None else ValidationService.load_schema_rules()
        
        actual_cols = list(df.columns)
        matched_cols = 0
        missing_cols = []
        unexpected_cols = [c for c in actual_cols if c not in rules]
        results: List[SchemaValidationResult] = []
        is_overall_valid = True

        for expected_name, rule in rules.items():
            # Check existence
            if expected_name not in df.columns:
                if rule.required:
                    is_overall_valid = False
                    missing_cols.append(expected_name)
                    results.append(SchemaValidationResult(
                        column_name=expected_name,
                        status="missing_column",
                        expected_type=rule.expected_type,
                        actual_type=None,
                        violation_count=len(df),
                        message=f"Required column '{expected_name}' is missing from the dataset."
                    ))
                continue

            matched_cols += 1
            series = df[expected_name]
            inferred = infer_column_type(series)
            violations = 0
            status = "valid"
            message = "Column conforms to specified schema."

            # Check nullability
            if not rule.allow_null:
                null_c = int(series.isna().sum())
                if null_c > 0:
                    violations += null_c
                    status = "null_violation"
                    message = f"Column contains {null_c} null entries where allow_null is false."

            # Check ranges for numeric
            if rule.min_value is not None or rule.max_value is not None:
                num_s = clean_convertible_string_to_numeric(series.dropna())
                if rule.min_value is not None:
                    below_min = int((num_s < rule.min_value).sum())
                    if below_min > 0:
                        violations += below_min
                        status = "range_violation"
                        message = f"Found {below_min} values below minimum threshold of {rule.min_value}."
                if rule.max_value is not None:
                    above_max = int((num_s > rule.max_value).sum())
                    if above_max > 0:
                        violations += above_max
                        status = "range_violation"
                        message = f"Found {above_max} values above maximum threshold of {rule.max_value}."

            # Check categorical allowed values
            if rule.allowed_values and len(rule.allowed_values) > 0:
                allowed_set = set(str(v).lower().strip() for v in rule.allowed_values)
                str_s = series.dropna().astype(str).str.lower().str.strip()
                invalid_cat = int((~str_s.isin(allowed_set)).sum())
                if invalid_cat > 0:
                    violations += invalid_cat
                    status = "category_violation"
                    message = f"Found {invalid_cat} values outside permitted categorical domain: {rule.allowed_values}."

            if violations > 0 and status != "valid":
                is_overall_valid = False

            results.append(SchemaValidationResult(
                column_name=expected_name,
                status=status,
                expected_type=rule.expected_type,
                actual_type=inferred,
                violation_count=violations,
                message=message
            ))

        report = DatasetValidationReport(
            dataset_id=dataset_id,
            is_valid=is_overall_valid,
            total_expected_columns=len(rules),
            matched_columns=matched_cols,
            missing_columns=missing_cols,
            unexpected_columns=unexpected_cols,
            column_results=results
        )
        logger.info(f"Validated dataset {dataset_id}: Valid={is_overall_valid}")
        return report
