import json
from fastapi import FastAPI, UploadFile, File, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from typing import List, Dict, Any

from backend.app.models.schemas import (
    QueryGenerateRequest,
    QueryGenerateResponse,
    QueryExecuteRequest,
    QueryExecuteResponse,
    SaveQueryRequest,
    SaveQueryResponse
)
from backend.app.services.sql_validator import validate_sql_query_is_safe
from backend.app.services.db_executor import (
    init_databases,
    execute_ddl_on_sandbox,
    create_schema_from_json,
    inspect_schema,
    execute_sandbox_query,
    get_query_history,
    add_query_history,
    get_saved_queries,
    save_query,
    delete_saved_query
)
from backend.app.services.llm_service import generate_sql_query

app = FastAPI(
    title="AI-Powered SQL Query Builder & Data Explorer",
    description="Backend API for translating natural language into safe executable SQL queries."
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # In development, allow all origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
def startup_event():
    """
    Initializes databases on application startup.
    Creates sample e-commerce DB if no sandbox DB is present.
    """
    init_databases()


@app.post("/api/schema/upload")
async def upload_schema(file: UploadFile = File(...)):
    """
    Uploads a database schema in either SQL (.sql) format or JSON (.json) format.
    Constructs the target tables inside the SQLite sandbox.
    """
    contents = await file.read()
    filename = file.filename.lower()

    if filename.endswith(".sql"):
        try:
            ddl_text = contents.decode("utf-8")
            success, err = execute_ddl_on_sandbox(ddl_text)
            if not success:
                raise HTTPException(status_code=400, detail=f"Failed to execute SQL DDL: {err}")
            return {"status": "success", "message": "SQL schema uploaded and initialized successfully."}
        except UnicodeDecodeError:
            raise HTTPException(status_code=400, detail="Invalid file encoding. Please upload a UTF-8 encoded text SQL file.")

    elif filename.endswith(".json"):
        try:
            schema_json = json.loads(contents.decode("utf-8"))
            success, err = create_schema_from_json(schema_json)
            if not success:
                raise HTTPException(status_code=400, detail=f"Failed to load JSON schema: {err}")
            return {"status": "success", "message": "JSON schema uploaded and tables created successfully."}
        except json.JSONDecodeError:
            raise HTTPException(status_code=400, detail="Invalid JSON format. Please upload a valid JSON schema file.")
        except UnicodeDecodeError:
            raise HTTPException(status_code=400, detail="Invalid file encoding. Please upload a UTF-8 encoded JSON file.")
    else:
        raise HTTPException(status_code=400, detail="Unsupported file format. Please upload a .sql or .json schema file.")


@app.get("/api/schema/tables")
def get_tables_and_columns():
    """
    Returns tables and their columns to inspect in the sidebar.
    """
    try:
        schema = inspect_schema()
        return schema
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to inspect database schema: {str(e)}")


@app.post("/api/query/generate", response_model=QueryGenerateResponse)
def generate_sql_from_prompt(payload: QueryGenerateRequest):
    """
    Takes a natural language prompt, fetches current schema metadata,
    calls Gemini to construct the SQL query, and returns the generated SQL.
    """
    try:
        schema = inspect_schema()
        result = generate_sql_query(payload.prompt, schema)
        return QueryGenerateResponse(
            sql=result.get("sql"),
            explanation=result.get("explanation"),
            error=result.get("error")
        )
    except Exception as e:
        return QueryGenerateResponse(error=f"Internal Server Error: {str(e)}")


@app.post("/api/query/execute", response_model=QueryExecuteResponse)
def execute_sql(payload: QueryExecuteRequest):
    """
    Validates the SQL query structure via AST analysis for write-prevention,
    and then executes it in a sandboxed, read-only session with page offsets.
    """
    sql_query = payload.sql_query.strip()
    
    # 1. AST Validation Check
    is_safe, error_msg = validate_sql_query_is_safe(sql_query)
    
    if not is_safe:
        # Log unsafe attempt to history
        add_query_history(
            prompt="[Manual Execution/AST Failure]",
            sql_query=sql_query,
            execution_time_ms=0,
            status="error",
            error=error_msg
        )
        return QueryExecuteResponse(
            page=payload.page,
            page_size=payload.page_size,
            error=error_msg
        )

    # 2. Execute Sandboxed Query
    result = execute_sandbox_query(
        sql_query=sql_query,
        page=payload.page,
        page_size=payload.page_size
    )

    # 3. Log query execution to database history
    # Determine the status and error
    status_str = "success" if not result.get("error") else "error"
    error_logged = result.get("error")

    # If executing user edited SQL, prompt isn't tied to a specific NL generation,
    # we can specify manual. We'll handle pairing on the frontend if needed.
    add_query_history(
        prompt="Manual SQL Execution" if status_str == "success" else "Failed SQL Execution",
        sql_query=sql_query,
        execution_time_ms=result["execution_time_ms"],
        status=status_str,
        error=error_logged
    )

    return QueryExecuteResponse(
        columns=result["columns"],
        rows=result["rows"],
        total_rows=result["total_rows"],
        page=result["page"],
        page_size=result["page_size"],
        execution_time_ms=result["execution_time_ms"],
        error=result["error"]
    )


@app.post("/api/query/save", response_model=SaveQueryResponse)
def save_favorite(payload: SaveQueryRequest):
    """
    Saves a generated query to favorites/bookmarks.
    """
    try:
        saved = save_query(payload.name, payload.prompt, payload.sql_query)
        return SaveQueryResponse(
            id=saved["id"],
            name=saved["name"],
            prompt=saved["prompt"],
            sql_query=saved["sql_query"],
            created_at=saved["created_at"]
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to save query: {str(e)}")


@app.get("/api/query/saved")
def get_saved_favorites():
    """
    Returns all bookmarked/favorite queries.
    """
    try:
        return get_saved_queries()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to retrieve saved queries: {str(e)}")


@app.delete("/api/query/saved/{query_id}")
def delete_favorite(query_id: int):
    """
    Deletes a query from favorites.
    """
    try:
        deleted = delete_saved_query(query_id)
        if not deleted:
            raise HTTPException(status_code=404, detail="Saved query not found.")
        return {"status": "success", "message": "Saved query deleted."}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to delete saved query: {str(e)}")


@app.get("/api/query/history")
def get_recent_history():
    """
    Returns recent executions history.
    """
    try:
        return get_query_history(limit=50)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to retrieve query history: {str(e)}")


if __name__ == "__main__":
    import uvicorn
    from backend.app.config import settings
    uvicorn.run("backend.app.main:app", host=settings.host, port=settings.port, reload=True)
