from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional

class QueryGenerateRequest(BaseModel):
    prompt: str = Field(..., description="The natural language question to convert to SQL")

class QueryGenerateResponse(BaseModel):
    sql: Optional[str] = Field(None, description="The generated SQL query")
    explanation: Optional[str] = Field(None, description="Explanation of the generated SQL query")
    error: Optional[str] = Field(None, description="Error message if SQL generation failed or was blocked")

class QueryExecuteRequest(BaseModel):
    sql_query: str = Field(..., description="The SQL query to execute")
    page: int = Field(1, ge=1, description="Page number for pagination")
    page_size: int = Field(20, ge=1, le=100, description="Number of items per page")

class QueryExecuteResponse(BaseModel):
    columns: List[str] = Field([], description="List of column names returned by the query")
    rows: List[List[Any]] = Field([], description="List of row data returned by the query")
    total_rows: int = Field(0, description="Total count of rows matches by the query (pre-pagination)")
    page: int = Field(1, description="Current page number")
    page_size: int = Field(20, description="Items per page")
    execution_time_ms: int = Field(0, description="Execution time in milliseconds")
    error: Optional[str] = Field(None, description="Error message if execution failed")

class SaveQueryRequest(BaseModel):
    name: str = Field(..., description="User-given name for the favorite query")
    prompt: str = Field(..., description="The original natural language prompt")
    sql_query: str = Field(..., description="The executable SQL query")

class SaveQueryResponse(BaseModel):
    id: int
    name: str
    prompt: str
    sql_query: str
    created_at: str
