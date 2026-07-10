# Technical Decisions & Trade-offs

This document outlines key technical decisions made during the design of the **AI-Powered SQL Query Builder & Data Explorer** and discusses the associated trade-offs.

---

## 1. Backend: Python (FastAPI + SQLGlot) vs. Node.js (Express + SQL Parser)

- **Decision**: We chose Python with FastAPI and SQLGlot.
- **Reasoning**:
  - **AST Safety Parsing**: While Node.js has SQL parser libraries, Python’s `sqlglot` is a highly mature, dialect-aware parser capable of parsing complex SQL (CTEs, subqueries, unions) into an Abstract Syntax Tree (AST). It provides convenient traversal tools (`walk()`) and robust serialization back to SQL for various dialects.
  - **Auto-Validation**: FastAPI automatically handles request/response JSON validation via Pydantic, which significantly reduces boilerplate and prevents malformed payloads from reaching database drivers.
- **Trade-off**: Python applications generally have slightly slower HTTP response latency compared to Node.js under extreme concurrency. However, for a lightweight local analytics query builder, the cognitive and safety benefits of AST parsing and FastAPI's automated validation outweigh the raw request throughput benefits of Node.js.

---

## 2. Database Sandboxing: SQLite (`mode=ro`) vs. PostgreSQL Sandbox Container

- **Decision**: We chose SQLite for the query sandbox environment.
- **Reasoning**:
  - **Simplicity and Portability**: SQLite requires no running database server process, configuration, or credentials. It is stored as a single file on the host machine.
  - **Read-Only Lock**: SQLite natively supports opening database connection handles strictly in read-only mode via URI modifiers (`file:sandbox.db?mode=ro`). This is a bulletproof defense against write queries.
  - **Interruption Capability**: Spawning a thread to call `conn.interrupt()` is lightweight and reliably kills long-running queries within milliseconds.
- **Trade-off**: SQLite is serverless and does not support full multi-user transaction separation or heavy concurrent writes. However, since the database is read-only for users exploring data, concurrent write bottlenecks are irrelevant, and session isolation is easily maintained by copy-cloning sandbox databases.

---

## 3. AST Analysis vs. Regex Blacklist Checking

- **Decision**: We chose structural AST analysis with `sqlglot` as the safety validation layer.
- **Reasoning**:
  - **Regex Limitations**: Regex blacklists (e.g. blocking `"DELETE"`) are prone to false positives (blocking valid column names or user text inputs) and false negatives (failing to detect obfuscated injection attacks or nested commands).
  - **AST Completeness**: An AST tree represents the actual code block logic. By verifying that the root node is strictly a read-only query operation, we guarantee that no modification code can run.
- **Trade-off**: AST parsing is computationally more expensive than running a regex matcher and raises a syntax parse error if the query has syntax errors. We accepted this because:
  1. A query with syntax errors will fail execution anyway.
  2. Safety is the highest priority.

---

## 4. Query Pagination: AST-Based Wrapping vs. Simple SQL Appending

- **Decision**: We wrap queries inside a subquery: `SELECT * FROM ( {user_query} ) LIMIT {limit} OFFSET {offset}` using AST node manipulation.
- **Reasoning**:
  - **Why not string appending?** Appending `" LIMIT 20 OFFSET 0"` to the end of a user query breaks if the query already has a trailing semicolon, or contains complex union structures where the limit only applies to the last select block.
  - **Subquery wrapping**: Safely wraps any select query.
  - **CTE support**: Simple wrapping breaks on CTEs (e.g. `SELECT * FROM (WITH ...)` is invalid). By manipulating the AST using `sqlglot`, we pull the CTE out and attach it at the root of the paginated/count statements, ensuring syntactic correctness.
- **Trade-off**: AST manipulation is more complex than simple string concatenation. However, it is the only way to support CTE queries reliably.
