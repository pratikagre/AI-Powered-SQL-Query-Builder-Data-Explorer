import pytest
import sqlite3
from backend.app.services.sql_validator import validate_sql_query_is_safe
from backend.app.services.db_executor import execute_sandbox_query, inspect_schema

def test_sql_validator_safe_queries():
    """
    Tests that standard, read-only SELECT queries of various styles are allowed.
    """
    safe_queries = [
        "SELECT * FROM customers",
        "SELECT customer_id, name FROM customers WHERE country = 'USA'",
        "SELECT name, email FROM customers ORDER BY created_at DESC LIMIT 10",
        "SELECT c.name, COUNT(o.order_id) FROM customers c LEFT JOIN orders o ON c.customer_id = o.customer_id GROUP BY c.name",
        # Subquery in WHERE clause
        "SELECT * FROM products WHERE price > (SELECT AVG(price) FROM products)",
        # Subquery in JOIN
        "SELECT * FROM orders o JOIN (SELECT customer_id FROM customers WHERE country='Canada') c ON o.customer_id = c.customer_id",
        # CTEs
        "WITH high_spenders AS (SELECT customer_id, SUM(total_amount) as total FROM orders GROUP BY customer_id HAVING total > 100) "
        "SELECT c.name, h.total FROM customers c JOIN high_spenders h ON c.customer_id = h.customer_id",
        # Union
        "SELECT name FROM customers UNION SELECT name FROM products"
    ]
    for q in safe_queries:
        is_safe, error = validate_sql_query_is_safe(q)
        assert is_safe is True, f"Query should be safe: {q}. Error: {error}"


def test_sql_validator_unsafe_queries():
    """
    Tests that modifying DML/DDL queries are successfully blocked.
    """
    unsafe_queries = [
        "DROP TABLE customers",
        "DELETE FROM customers",
        "UPDATE customers SET country = 'USA'",
        "INSERT INTO customers (name, email, country, created_at) VALUES ('Fake', 'fake@fake.com', 'US', '2025-01-01 00:00:00')",
        "ALTER TABLE customers ADD COLUMN phone TEXT",
        "CREATE TABLE hack (id INTEGER)",
        "TRUNCATE TABLE customers",
        "REPLACE INTO customers (customer_id, name) VALUES (1, 'Hacked')"
    ]
    for q in unsafe_queries:
        is_safe, error = validate_sql_query_is_safe(q)
        assert is_safe is False, f"Query should be blocked: {q}"
        assert "Security Block" in error


def test_sql_validator_injection_and_semicolons():
    """
    Tests that semicolon statement chaining and malicious nested injections are blocked.
    """
    blocked_attempts = [
        # Multiple statements
        "SELECT * FROM customers; DROP TABLE orders",
        "SELECT * FROM customers; SELECT * FROM products",
        # Nested DML inside SELECT
        "SELECT * FROM (DELETE FROM customers)",
        "SELECT * FROM customers WHERE customer_id IN (UPDATE customers SET country = 'US')",
        # Union with a destructive statement
        "SELECT name FROM customers UNION SELECT (DROP TABLE products)",
        # Command statements
        "PRAGMA compile_options",
        "ATTACH DATABASE 'hacked.db' AS hacked"
    ]
    for q in blocked_attempts:
        is_safe, error = validate_sql_query_is_safe(q)
        assert is_safe is False, f"Chained or nested statement should be blocked: {q}"
        assert any(word in error.lower() for word in ["security block", "multiple statements", "syntax error", "parsing error", "unauthorized"])


def test_sandbox_execution_success():
    """
    Tests that a valid SELECT query executes successfully in sandbox and returns structured results.
    """
    # Ensure database sample is initialized
    inspect_schema()
    
    query = "SELECT name, email, country FROM customers ORDER BY customer_id ASC"
    res = execute_sandbox_query(query, page=1, page_size=2)
    
    assert res["error"] is None
    assert len(result_cols := res["columns"]) == 3
    assert "name" in result_cols
    assert len(res["rows"]) == 2 # Paginated to page_size=2
    assert res["total_rows"] > 2 # Total size of customers is greater than 2
    assert res["execution_time_ms"] >= 0


def test_sandbox_execution_malformed_sql():
    """
    Tests that execution handles syntax errors gracefully and returns the error message.
    """
    query = "SELECT * FROM non_existent_table"
    res = execute_sandbox_query(query)
    assert res["error"] is not None
    assert "no such table" in res["error"].lower()


def test_sandbox_execution_timeout():
    """
    Tests that slow-running queries (like infinite loops) are aborted by the timeout constraint.
    """
    # Run an infinite loop recursive CTE in SQLite, set timeout to 0.2s
    infinite_loop_query = """
    WITH RECURSIVE r(x) AS (
        SELECT 1 
        UNION ALL 
        SELECT x + 1 FROM r
    ) 
    SELECT * FROM r;
    """
    res = execute_sandbox_query(infinite_loop_query, timeout_seconds=0.2)
    
    assert res["error"] is not None
    assert "timed out" in res["error"].lower() or "interrupted" in res["error"].lower()
