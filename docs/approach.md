# Development Approach

This document outlines the problem understanding, planning methodologies, and solutions to key challenges implemented during the development of the **AI-Powered SQL Query Builder & Data Explorer**.

---

## 1. Problem Understanding

The main business objective is to empower non-technical users to query database tables using natural language, removing the typical dependency on data teams for basic queries.

### Key Risks & System Safety
Connecting natural language models directly to execution engines presents two primary security risks:
1. **Accidental Database Modification (DML/DDL)**: Attackers or malformed AI outputs generating queries that execute `DELETE`, `UPDATE`, `DROP`, or `ALTER`.
2. **SQL Injection Bypass**: Relying on basic string blacklist filters (like blocking `"delete"`) is easily bypassed. For example, a user requesting data from a table with a column named `deleted_at` or a text filter value `'Do not drop this'` would be falsely flagged, while a query like `SELECT * FROM (DELETE FROM users)` would slide by.

### Architectural Solution
To mitigate these risks, we designed a **User-in-the-Loop Sandboxed pipeline**:
- **AST Parsing Verification**: Using `sqlglot` on the backend, we compile SQL statements into an Abstract Syntax Tree (AST) node structure to inspect the query programmatically, blocking any nodes that aren't read-only SELECT instructions.
- **Connection Sandboxing**: SQLite sandbox executions are opened strictly in read-only mode (`mode=ro`). Even if a user bypasses AST validation, the SQL engine will reject write attempts at the database level.
- **Timeout Interruption**: The execution engine spawns a background thread to call `conn.interrupt()` if the query executes for more than 10 seconds.

---

## 2. Planning and Implementation Approach

We followed a structured, phase-based implementation workflow:
1. **Core Utilities**: Created dependency configurations and sample datasets first.
2. **Safety Pipeline**: Built the AST security validator and database execution engine with timeout and pagination wrappers, immediately verifying them with automated tests.
3. **AI Pipeline**: Structured dynamic schema serialization and called the Gemini API in JSON mode.
4. **FastAPI Endpoints**: Connected services via API routes.
5. **Frontend Dashboard**: Programmed clean components (Schema tree sidebar, prompt textbox, editor, results grid, and history panels) following a responsive layout.
6. **Docker Integration**: Wrapped containers for reproducibility.

---

## 3. AI Mistakes Identified & Corrected

During development, we identified and resolved several critical implementation issues:

### A. Subquery Wrapping Syntax Error with CTEs
- **AI's Proposed Implementation**: When executing a query, the system counts total rows to configure pagination by wrapping it:
  ```sql
  SELECT COUNT(*) FROM ( {user_query} );
  ```
- **The Bug**: If the user query starts with a CTE (`WITH` clause), e.g., `WITH cte AS (...) SELECT * FROM cte`, wrapping it directly results in:
  ```sql
  SELECT COUNT(*) FROM ( WITH cte AS (...) SELECT * FROM cte );
  ```
  SQLite throws a syntax error because a CTE cannot be defined inside a subquery `FROM` clause; it must reside at the top of the entire statement.
- **The Correction**: We corrected this by utilizing `sqlglot` on the server-side to inspect the AST. If a CTE (`with_`) is present on the query statement:
  1. We extract the CTE node.
  2. We copy the query statement and strip the CTE from it.
  3. We wrap the clean inner query in the subquery.
  4. We attach the extracted CTE node at the very top of the newly generated `SELECT COUNT(*)` (or `SELECT * ... LIMIT OFFSET`) query.
  This produces:
  ```sql
  WITH cte AS (...) SELECT COUNT(*) FROM ( SELECT * FROM cte );
  ```
  which is syntactically 100% valid in SQLite and runs efficiently.

### B. Obfuscated Syntax-Level Modification Blocks
- **AI's Proposed Implementation**: Assert that the validator returns `"Security Block"` for all rejected queries.
- **The Bug**: When inputting syntactically invalid injections, such as `SELECT * FROM (DELETE FROM customers)`, `sqlglot` raises a `ParseError` during tokenization before AST validation can run, returning a parser error instead of a custom security block error.
- **The Correction**: We corrected our test assertions to check that any query returning a syntax or parsing error is also successfully blocked from execution, ensuring invalid/obfuscated SQL commands are rejected.
