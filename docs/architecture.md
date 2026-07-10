# System Architecture

This document describes the architectural layout, modules, data flow, and file layout of the **AI-Powered SQL Query Builder & Data Explorer**.

---

## 1. High-Level Architecture Diagram

The system operates on a decoupled client-server architecture with a sandboxed data layer:

```
                  ┌──────────────────────────────┐
                  │      React Dashboard UI      │
                  │  (Tables, Prompt, SQL, Grid) │
                  └──────────────┬───────────────┘
                                 │ HTTP REST Requests
                                 ▼
                  ┌──────────────────────────────┐
                  │      FastAPI Web Server      │
                  │   (main.py / uvicorn:8000)   │
                  └──────┬───────────────┬───────┘
                         │               │
      1. Dynamic Schema  │               │ 2. Generate SQL Request
      Metadata           ▼               ▼
   ┌───────────────────────────┐   ┌───────────────────────────┐
   │    DB Executor Engine     │   │   Gemini LLM Service      │
   │    (db_executor.py)       │   │   (llm_service.py)        │
   └─────────────┬─────────────┘   └─────────────┬─────────────┘
                 │                               │
                 │ 3. Execute SELECT             │ 4. Structured JSON Response
                 ▼                               ▼
   ┌───────────────────────────┐   ┌───────────────────────────┐
   │     SQLite Database       │   │        sqlglot AST        │
   │      (sandbox.db)         │   │      Safety Checker       │
   │    [Read-Only Mode]       │   │    (sql_validator.py)     │
   └───────────────────────────┘   └───────────────────────────┘
```

---

## 2. Directory Layout

The workspace is organized as a clean monorepo:

```
ai-sql-data-explorer/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py                 # FastAPI endpoints & startup events
│   │   ├── config.py               # Env configuration & settings
│   │   ├── models/
│   │   │   └── schemas.py          # Pydantic schema schemas
│   │   └── services/
│   │       ├── __init__.py
│   │       ├── sample_data.py      # Programmatic e-commerce generator
│   │       ├── sql_validator.py    # AST safety parsing using sqlglot
│   │       ├── db_executor.py      # SQLite connection & sandbox executor
│   │       └── llm_service.py      # System prompts & Gemini client API
│   ├── tests/
│   │   └── test_security.py        # Safety and timeout unit tests
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── SchemaBrowser.jsx   # Collapsible schema sidebar & uploads
│   │   │   ├── PromptConsole.jsx   # Natural language input panel
│   │   │   ├── SQLEditor.jsx       # User-in-the-loop SQL edit field
│   │   │   ├── ResultsTable.jsx    # Table grid with pagination & resize
│   │   │   └── QueryHistory.jsx    # Execution logs & bookmarked queries
│   │   ├── App.jsx                 # Global state coordinator
│   │   ├── main.jsx                # DOM mounter
│   │   └── index.css               # CSS styles & glassmorphic presets
│   ├── index.html
│   ├── package.json
│   ├── tailwind.config.js
│   ├── postcss.config.js
│   ├── Vite.config.js
│   └── Dockerfile
├── data/
│   ├── sandbox.db                  # Active session SQLite database (sandboxed)
│   ├── sandbox_ecommerce.db        # Default template e-commerce database
│   └── app_internal.db             # App query logs & saved favorites database
├── docs/
│   ├── approach.md
│   ├── architecture.md
│   ├── tradeoffs.md
│   └── prompts.md
└── docker-compose.yml              # Monorepo container configuration
```

---

## 3. Core Modules & Component Roles

### Backend Core Services

1. **`sql_validator.py`**:
   - Parses incoming SQL string with `sqlglot.parse(sql, read="sqlite")`.
   - Iterates through syntax nodes with `expression.walk()`.
   - Rejects statements that don't start with `Select` or `Union` (and CTEs containing them).
   - Rejects nodes matching modifying structures (`Insert`, `Update`, `Delete`, `Drop`, `Alter`, etc.) or execution-control statements (`Command`).

2. **`db_executor.py`**:
   - **Inspection**: Runs `sqlite_master` queries and `PRAGMA table_info` tables metadata structures on-the-fly.
   - **Sandboxing**: Runs query executions using a read-only SQLite string `file:sandbox.db?mode=ro`.
   - **Pagination**: Uses `sqlglot` to parse user queries, extract the CTE, wrap the inner SELECT as a subquery, and append standard `LIMIT` and `OFFSET` clauses.
   - **Timeout**: Enforces a strict 10.0-second limit by launching a thread timer calling `conn.interrupt()`.

3. **`llm_service.py`**:
   - Compiles database tables and keys into structured prompt text.
   - Calls the Gemini API using `system_instruction` settings.
   - Restricts responses strictly to a JSON Schema with `sql`, `explanation`, and `error` keys using `response_mime_type="application/json"`.

4. **`main.py`**:
   - Exposes REST routes.
   - Directs file stream uploads (.sql DDL scripts or JSON descriptors) to the database parser to recreate tables in `sandbox.db`.
