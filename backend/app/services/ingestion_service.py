import datetime
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple
import pandas as pd
import numpy as np

from backend.app.config import RAW_DATA_DIR, PROCESSED_DATA_DIR
from backend.app.utils.file_handler import (
    save_uploaded_file, load_dataframe_safely, get_raw_filepath, get_processed_filepath
)
from backend.app.utils.type_inference import infer_column_type
from backend.app.schemas.dataset import DatasetMetadata, DatasetPreviewResponse
from backend.app.utils.logger import logger

class IngestionService:
    @staticmethod
    def ingest_uploaded_file(file_content: bytes, original_filename: str) -> DatasetMetadata:
        dataset_id, file_path = save_uploaded_file(file_content, original_filename)
        df = load_dataframe_safely(file_path)
        
        file_size_kb = round(len(file_content) / 1024, 2)
        uploaded_at = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        metadata = DatasetMetadata(
            dataset_id=dataset_id,
            filename=file_path.name,
            original_filename=original_filename,
            file_size_kb=file_size_kb,
            uploaded_at=uploaded_at,
            has_cleaned_version=False,
            row_count=len(df),
            column_count=len(df.columns)
        )
        logger.info(f"Ingested dataset '{original_filename}' (ID: {dataset_id}, {len(df)} rows, {len(df.columns)} cols)")
        return metadata

    @staticmethod
    def load_demo_dataset() -> DatasetMetadata:
        """Loads or creates the demo sales dataset."""
        demo_bundled = Path(__file__).resolve().parent.parent.parent / "data" / "raw" / "demo_sales.csv"
        demo_path = RAW_DATA_DIR / "demo_sales.csv"
        if not demo_path.exists():
            if demo_bundled.exists():
                try:
                    import shutil
                    shutil.copyfile(demo_bundled, demo_path)
                except Exception:
                    demo_path = demo_bundled
            else:
                from backend.app.utils.generate_demo import generate_demo_dataset
                generate_demo_dataset(demo_path)

        dataset_id = "demo"
        target_path = RAW_DATA_DIR / f"{dataset_id}_demo_sales.csv"
        if not target_path.exists():
            try:
                import shutil
                shutil.copyfile(demo_path, target_path)
            except Exception:
                target_path = demo_path

        df = load_dataframe_safely(target_path)
        file_size_kb = round(target_path.stat().st_size / 1024, 2) if target_path.exists() else 170.0
        uploaded_at = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        metadata = DatasetMetadata(
            dataset_id=dataset_id,
            filename=target_path.name,
            original_filename="demo_sales.csv",
            file_size_kb=file_size_kb,
            uploaded_at=uploaded_at,
            has_cleaned_version=False,
            row_count=len(df),
            column_count=len(df.columns)
        )
        logger.info(f"Ingested demo dataset 'demo_sales.csv' (ID: {dataset_id}, {len(df)} rows, {len(df.columns)} cols)")
        return metadata

    @staticmethod
    def get_dataset_df(dataset_id: str, dataset_type: str = "raw") -> pd.DataFrame:
        """Retrieves raw or cleaned DataFrame by dataset ID."""
        if dataset_type == "cleaned":
            path = get_processed_filepath(dataset_id, "cleaned")
            if path and path.exists():
                return load_dataframe_safely(path)
            # fallback to raw if not cleaned yet
        
        path = get_raw_filepath(dataset_id)
        if not path or not path.exists():
            raise FileNotFoundError(f"Dataset with ID '{dataset_id}' not found")
        return load_dataframe_safely(path)

    @staticmethod
    def preview_dataset(
        dataset_id: str,
        dataset_type: str = "raw",
        page: int = 1,
        page_size: int = 50,
        sort_column: Optional[str] = None,
        sort_order: str = "asc",
        search_query: Optional[str] = None
    ) -> DatasetPreviewResponse:
        df = IngestionService.get_dataset_df(dataset_id, dataset_type)
        
        total_rows = len(df)
        total_columns = len(df.columns)
        
        # Inferred column types
        col_types = {col: infer_column_type(df[col]) for col in df.columns}
        
        # Apply search if provided
        filtered_df = df
        if search_query and search_query.strip():
            query = search_query.strip().lower()
            mask = pd.Series(False, index=filtered_df.index)
            for col in filtered_df.columns:
                mask |= filtered_df[col].astype(str).str.lower().str.contains(query, na=False)
            filtered_df = filtered_df[mask]

        # Apply sorting if provided
        if sort_column and sort_column in filtered_df.columns:
            ascending = (sort_order.lower() == "asc")
            filtered_df = filtered_df.sort_values(by=sort_column, ascending=ascending)

        # Pagination
        start_idx = (page - 1) * page_size
        end_idx = start_idx + page_size
        paged_df = filtered_df.iloc[start_idx:end_idx]

        # Convert NaNs to None for clean JSON serialization
        records = paged_df.replace({np.nan: None}).to_dict(orient="records")

        return DatasetPreviewResponse(
            dataset_id=dataset_id,
            dataset_type=dataset_type,
            total_rows=len(filtered_df),
            total_columns=total_columns,
            page=page,
            page_size=page_size,
            columns=list(df.columns),
            column_types=col_types,
            data=records
        )
