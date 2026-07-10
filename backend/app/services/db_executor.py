import os
import sqlite3
import threading
import time
from datetime import datetime
from typing import Dict, List, Any, Tuple

# Database file paths
DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "data")
SANDBOX_DB_PATH = os.path.join(DATA_DIR, "sandbox.db")
TEMPLATE_DB_PATH = os.path.join(DATA_DIR, "sandbox_ecommerce.db")
INTERNAL_DB_PATH = os.path.join(DATA_DIR, "app_internal.db")

def init_databases():
    """
    Initializes internal database and ensures sandbox.db is set up.
    """
    os.makedirs(DATA_DIR, exist_ok=True)

    # Initialize Internal App Database
    conn = sqlite3.connect(INTERNAL_DB_PATH)
    cursor = conn.cursor()
    
    # Saved Queries Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS saved_queries (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        prompt TEXT NOT NULL,
        sql_query TEXT NOT NULL,
        created_at TEXT NOT NULL
    );
    """)

    # Query History Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS query_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        prompt TEXT NOT NULL,
        sql_query TEXT NOT NULL,
        execution_time_ms INTEGER NOT NULL,
        status TEXT NOT NULL, -- 'success' or 'error'
        error TEXT,
        created_at TEXT NOT NULL
    );
    """)
    conn.commit()
    conn.close()

    # Ensure template DB exists
    from backend.app.services.sample_data import create_sample_database
    if not os.path.exists(TEMPLATE_DB_PATH):
        create_sample_database(TEMPLATE_DB_PATH)

    # Ensure active sandbox DB exists (copy from template if missing)
    if not os.path.exists(SANDBOX_DB_PATH):
        import shutil
        shutil.copy(TEMPLATE_DB_PATH, SANDBOX_DB_PATH)


def execute_ddl_on_sandbox(sql_ddl: str) -> Tuple[bool, str | None]:
    """
    Runs DDL commands on the sandbox database to set up a new schema.
    Runs in read-write mode since it is modifying the schema structure.
    """
    # Make sure database directories exist
    init_databases()

    # Reset sandbox database to empty before running the upload
    if os.path.exists(SANDBOX_DB_PATH):
        try:
            os.remove(SANDBOX_DB_PATH)
        except Exception as e:
            return False, f"Failed to reset sandbox database: {str(e)}"

    conn = None
    try:
        conn = sqlite3.connect(SANDBOX_DB_PATH)
        cursor = conn.cursor()
        
        # Execute script (allows multiple statements)
        cursor.executescript(sql_ddl)
        conn.commit()
        return True, None
    except Exception as e:
        # If execution fails, restore the default database to prevent broken state
        if os.path.exists(SANDBOX_DB_PATH):
            try:
                os.remove(SANDBOX_DB_PATH)
            except Exception:
                pass
        import shutil
        if os.path.exists(TEMPLATE_DB_PATH):
            shutil.copy(TEMPLATE_DB_PATH, SANDBOX_DB_PATH)
        return False, f"Failed to execute schema DDL: {str(e)}"
    finally:
        if conn:
            conn.close()


def create_schema_from_json(schema_json: Dict[str, Any]) -> Tuple[bool, str | None]:
    """
    Builds a SQLite database schema from a JSON schema representation.
    """
    ddl_statements = []
    
    tables = schema_json.get("tables", [])
    if not tables:
        return False, "Invalid JSON schema: No 'tables' field found."

    for table in tables:
        table_name = table.get("name") or table.get("tableName")
        if not table_name:
            return False, "Invalid JSON schema: Table missing name."
            
        columns = table.get("columns", [])
        col_defs = []
        foreign_keys = []

        for col in columns:
            col_name = col.get("name")
            col_type = col.get("type") or col.get("dataType") or "TEXT"
            if not col_name:
                return False, f"Invalid JSON schema in table '{table_name}': Column missing name."
            
            definition = f"{col_name} {col_type}"
            
            # Constraints
            if col.get("primary_key") or col.get("isPrimaryKey"):
                definition += " PRIMARY KEY"
            if col.get("not_null") or col.get("notNull"):
                definition += " NOT NULL"
                
            col_defs.append(definition)

            # Foreign Keys
            fk_target = col.get("foreign_key_target") or col.get("foreignKeyTarget")
            if fk_target and "." in fk_target:
                target_table, target_col = fk_target.split(".", 1)
                foreign_keys.append(
                    f"FOREIGN KEY ({col_name}) REFERENCES {target_table} ({target_col})"
                )

        if not col_defs:
            return False, f"Invalid JSON schema: Table '{table_name}' has no columns."

        all_defs = col_defs + foreign_keys
        ddl = f"CREATE TABLE {table_name} (\n  " + ",\n  ".join(all_defs) + "\n);"
        ddl_statements.append(ddl)

    full_ddl = "\n\n".join(ddl_statements)
    return execute_ddl_on_sandbox(full_ddl)


def inspect_schema(db_path: str = SANDBOX_DB_PATH) -> Dict[str, Any]:
    """
    Dynamically inspects the SQLite database file and extracts the schema metadata.
    Returns:
        {
            "tables": [
                {
                    "name": "table_name",
                    "columns": [{"name": "col_name", "type": "col_type", "primary_key": bool}],
                    "foreign_keys": [{"column": "col", "ref_table": "ref_tbl", "ref_column": "ref_col"}]
                }
            ]
        }
    """
    if not os.path.exists(db_path):
        init_databases()

    tables_metadata = []
    
    try:
        # Connect in read-only mode to inspect
        conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
        cursor = conn.cursor()
        
        # Get all tables
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%';")
        tables = [row[0] for row in cursor.fetchall()]

        for table in tables:
            # Columns
            cursor.execute(f"PRAGMA table_info({table});")
            cols_info = cursor.fetchall()
            columns = []
            for col in cols_info:
                columns.append({
                    "name": col[1],
                    "type": col[2],
                    "primary_key": bool(col[5])
                })

            # Foreign Keys
            cursor.execute(f"PRAGMA foreign_key_list({table});")
            fk_info = cursor.fetchall()
            foreign_keys = []
            for fk in fk_info:
                foreign_keys.append({
                    "column": fk[3],
                    "ref_table": fk[2],
                    "ref_column": fk[4]
                })

            tables_metadata.append({
                "name": table,
                "columns": columns,
                "foreign_keys": foreign_keys
            })
            
        conn.close()
    except Exception as e:
        print(f"Error during schema inspection: {e}")
        
    return {"tables": tables_metadata}


def execute_sandbox_query(
    sql_query: str, 
    page: int = 1, 
    page_size: int = 20, 
    timeout_seconds: float = 10.0
) -> Dict[str, Any]:
    """
    Executes a SELECT query inside the SQLite sandbox.
    Wraps it in pagination and enforces a strict execution timeout.
    """
    init_databases()

    result = {
        "columns": [],
        "rows": [],
        "total_rows": 0,
        "page": page,
        "page_size": page_size,
        "execution_time_ms": 0,
        "error": None
    }

    start_time = time.perf_counter()
    conn = None
    timer = None

    try:
        # Connect strictly in read-only mode
        conn = sqlite3.connect(f"file:{SANDBOX_DB_PATH}?mode=ro", uri=True)
        
        # Setup timeout interrupt timer
        timer = threading.Timer(timeout_seconds, conn.interrupt)
        timer.start()
        
        cursor = conn.cursor()

        # Parse and rewrite queries using sqlglot for correct CTE handling and pagination
        import sqlglot
        from sqlglot import expressions as exp
        
        parsed = sqlglot.parse_one(sql_query.strip(), read="sqlite")
        cte = parsed.args.get("with_")
        
        # 1. Run COUNT query to find total size of the dataset
        inner_query = parsed.copy()
        if cte:
            inner_query.set("with_", None)
        count_stmt = exp.select("COUNT(*)").from_(inner_query.subquery())
        if cte:
            count_stmt.set("with_", cte)
        count_query = count_stmt.sql(dialect="sqlite")
        
        cursor.execute(count_query)
        result["total_rows"] = cursor.fetchone()[0]

        # 2. Run paginated query
        offset = (page - 1) * page_size
        paginated_stmt = exp.select("*").from_(inner_query.subquery()).limit(page_size).offset(offset)
        if cte:
            paginated_stmt.set("with_", cte)
        paginated_query = paginated_stmt.sql(dialect="sqlite")
        
        cursor.execute(paginated_query)
        
        # Fetch columns and rows
        result["columns"] = [desc[0] for desc in cursor.description] if cursor.description else []
        result["rows"] = cursor.fetchall()

    except sqlite3.OperationalError as e:
        if "interrupt" in str(e).lower() or "callback" in str(e).lower():
            result["error"] = f"Execution timed out. Query exceeded limit of {timeout_seconds} seconds."
        else:
            result["error"] = str(e)
    except Exception as e:
        result["error"] = str(e)
    finally:
        if timer:
            timer.cancel()
        if conn:
            conn.close()
        
        # Calculate execution time
        end_time = time.perf_counter()
        result["execution_time_ms"] = int((end_time - start_time) * 1000)

    return result


# --- Saved Queries and History Database Helpers ---

def get_query_history(limit: int = 50) -> List[Dict[str, Any]]:
    """
    Retrieves recent queries from query_history.
    """
    init_databases()
    conn = sqlite3.connect(INTERNAL_DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, prompt, sql_query, execution_time_ms, status, error, created_at FROM query_history ORDER BY id DESC LIMIT ?",
        (limit,)
    )
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]


def add_query_history(prompt: str, sql_query: str, execution_time_ms: int, status: str, error: str | None = None):
    """
    Logs a query attempt to history.
    """
    init_databases()
    conn = sqlite3.connect(INTERNAL_DB_PATH)
    cursor = conn.cursor()
    created_at = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
    cursor.execute(
        "INSERT INTO query_history (prompt, sql_query, execution_time_ms, status, error, created_at) VALUES (?, ?, ?, ?, ?, ?)",
        (prompt, sql_query, execution_time_ms, status, error, created_at)
    )
    conn.commit()
    conn.close()


def get_saved_queries() -> List[Dict[str, Any]]:
    """
    Retrieves user's saved/favorite queries.
    """
    init_databases()
    conn = sqlite3.connect(INTERNAL_DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT id, name, prompt, sql_query, created_at FROM saved_queries ORDER BY id DESC")
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]


def save_query(name: str, prompt: str, sql_query: str) -> Dict[str, Any]:
    """
    Saves a query to favorites.
    """
    init_databases()
    conn = sqlite3.connect(INTERNAL_DB_PATH)
    cursor = conn.cursor()
    created_at = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
    cursor.execute(
        "INSERT INTO saved_queries (name, prompt, sql_query, created_at) VALUES (?, ?, ?, ?)",
        (name, prompt, sql_query, created_at)
    )
    new_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return {
        "id": new_id,
        "name": name,
        "prompt": prompt,
        "sql_query": sql_query,
        "created_at": created_at
    }


def delete_saved_query(query_id: int) -> bool:
    """
    Removes a query from favorites.
    """
    init_databases()
    conn = sqlite3.connect(INTERNAL_DB_PATH)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM saved_queries WHERE id = ?", (query_id,))
    deleted = cursor.rowcount > 0
    conn.commit()
    conn.close()
    return deleted
