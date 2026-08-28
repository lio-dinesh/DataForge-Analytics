from fastapi import APIRouter, HTTPException, Body
from typing import List
from backend.app.schemas.sql import SQLQueryRequest, SQLQueryResult, ExampleQuery
from backend.app.services.sql_service import SQLService
from backend.app.utils.logger import logger

router = APIRouter(prefix="/sql", tags=["Analytical SQL (DuckDB)"])

@router.post("/{dataset_id}/execute", response_model=SQLQueryResult)
async def execute_sql_query(
    dataset_id: str,
    req: SQLQueryRequest = Body(...)
):
    try:
        result = SQLService.execute_query(dataset_id, req)
        return result
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"SQL router execution error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/{dataset_id}/examples", response_model=List[ExampleQuery])
async def get_example_queries(dataset_id: str):
    try:
        examples = SQLService.get_example_queries(dataset_id)
        return examples
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Example queries retrieval error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
