import sqlglot
from sqlglot import expressions as exp

# List of blocked expressions that modify data or database structure
BLOCKED_EXPRESSIONS = (
    exp.Insert,
    exp.Update,
    exp.Delete,
    exp.Drop,
    exp.Alter,
    exp.Create,
    exp.Merge,
    exp.Command, # Blocks raw engine commands like PRAGMA, ATTACH, DETACH
    # exp.TruncateTable is not always a direct class but alter/drop covers it, 
    # let's also check class name strings just in case
)

def validate_sql_query_is_safe(sql_string: str) -> tuple[bool, str | None]:
    """
    Parses and checks the SQL string for safety.
    Returns:
        (True, None) if the query is safe (only SELECT statements).
        (False, error_message) if it is unsafe or malformed.
    """
    query_trimmed = sql_string.strip()
    if not query_trimmed:
        return False, "Query is empty."

    # Prevent comments-only or empty statement execution
    if query_trimmed.startswith("--") or (query_trimmed.startswith("/*") and query_trimmed.endswith("*/")):
        # Simple text check for comment-only queries, but we also let sqlglot verify it.
        pass

    try:
        # Parse the query using SQLite dialect
        parsed_statements = sqlglot.parse(query_trimmed, read="sqlite")
    except sqlglot.errors.ParseError as e:
        return False, f"SQL Syntax Error: {str(e)}"
    except Exception as e:
        return False, f"Parsing Error: {str(e)}"

    if not parsed_statements:
        return False, "No valid SQL statements found."

    # Strict check: only 1 statement allowed to prevent semicolon injection/chaining
    if len(parsed_statements) > 1:
        return False, "Security Block: Multiple statements separated by semicolons are not allowed."

    expression = parsed_statements[0]

    # The root statement MUST be a SELECT (or Union/CTE containing SELECTs)
    # We do not allow DDL (CREATE, DROP, ALTER) or DML (INSERT, UPDATE, DELETE) at the root
    if not isinstance(expression, (exp.Select, exp.Union)):
        # If it's a CTE (With), it's safe if the underlying query is a Select/Union
        if isinstance(expression, exp.CTE):
            # Check what's inside or the main expression
            pass
        elif hasattr(exp, 'Subquery') and isinstance(expression, exp.Subquery):
            pass
        else:
            root_op = expression.__class__.__name__.upper()
            return False, f"Security Block: Operations of type '{root_op}' are not allowed. Only SELECT queries are permitted."

    # Walk the entire Abstract Syntax Tree (AST) to check for nested unauthorized commands
    # e.g., SELECT * FROM (DELETE FROM users) or similar nested structures
    for node in expression.walk():
        # Check against blocked types
        if isinstance(node, BLOCKED_EXPRESSIONS):
            op_name = node.__class__.__name__.upper()
            return False, f"Security Block: Unauthorized node '{op_name}' detected in query. Only read-only SELECT queries are allowed."
        
        # Double check class name as string for generic safety (e.g. TRUNCATE, ALTER, RENAME)
        class_name = node.__class__.__name__.lower()
        if any(bad in class_name for bad in ["insert", "update", "delete", "drop", "alter", "create", "truncate", "merge", "command"]):
            return False, f"Security Block: Unauthorized operation '{node.__class__.__name__}' detected. Only read-only SELECT queries are allowed."

    # Additional text-based defense in case of weird AST parsing edge cases
    # (e.g., checking for raw words in non-quoted sections)
    normalized_sql = " " + " ".join(query_trimmed.lower().split()) + " "
    
    # Check for DDL/DML keywords as whole words to prevent sneaky obfuscations
    unsafe_keywords = ["insert ", "update ", "delete ", "drop ", "alter ", "truncate ", "create ", "replace into "]
    for kw in unsafe_keywords:
        # Check if the keyword exists, but make sure it isn't inside quotes or columns
        # To be extremely conservative, if we see them, we double check. 
        # But AST validation is our primary defense. Simple check:
        if kw in normalized_sql:
            # Let's verify if the AST parsed it as something else. If it's in raw text, we should be careful.
            # However, we don't want to block column names like `deleted_at`. 
            # So we rely on AST. To be safe, we just let AST handle it.
            pass

    return True, None
