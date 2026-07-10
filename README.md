# AI-Powered SQL Query Builder & Data Explorer

An interactive, responsive dashboard that lets business users translate natural language questions into safe, executable SQLite SQL queries.

This application implements a **User-in-the-Loop** model. The database query is generated, safely validated via Abstract Syntax Tree (AST) analysis, and shown to the user. The user can review, edit, and trigger execution within a sandboxed read-only database connection.

---

## Features

- **Dynamic Schema Upload**: Upload a DDL schema file (`.sql`) or a JSON file defining tables/columns.
- **Collapsible Schema Sidebar**: Explore available tables, columns, data types, and foreign key relations.
- **AI SQL Generation**: Translate questions to SQL queries using Gemini AI.
- **Editable SQL Code**: Users can edit generated queries before execution (User-in-the-Loop).
- **Sandboxed Execution**: Runs queries on a read-only SQLite session (`file:sandbox.db?mode=ro`) with a strict 10-second timeout limit.
- **Results Table Grid**: Interactive data visualization featuring **drag-to-resize columns**, client-side sorting, offset pagination, and **CSV downloads**.
- **Favorites & History**: Save bookmarked queries and review previous query executions.

---

## Project Structure

```
├── backend/
│   ├── app/
│   │   ├── main.py                 # FastAPI Web API
│   │   ├── config.py               # Env Configuration
│   │   ├── models/schemas.py       # Pydantic schemas
│   │   └── services/
│   │       ├── sql_validator.py    # AST Security parsing (sqlglot)
│   │       ├── db_executor.py      # SQLite connection & sandbox executor
│   │       ├── llm_service.py      # Gemini API prompt pipeline
│   │       └── sample_data.py      # E-commerce mock database generator
│   └── tests/
│       └── test_security.py        # Automated safety and execution unit tests
├── frontend/
│   ├── src/
│   │   ├── components/             # React components
│   │   │   ├── SchemaBrowser.jsx
│   │   │   ├── PromptConsole.jsx
│   │   │   ├── SQLEditor.jsx
│   │   │   ├── ResultsTable.jsx
│   │   │   └── QueryHistory.jsx
│   │   ├── App.jsx                 # Dashboard coordinator
│   │   ├── index.css               # Core styling & glassmorphic presets
│   │   └── main.jsx
│   └── Dockerfile
├── docs/                           # Detailed documentation
│   ├── approach.md
│   ├── architecture.md
│   ├── tradeoffs.md
│   └── prompts.md
├── data/                           # Relational SQLite files (auto-generated)
├── docker-compose.yml              # Monorepos orchestrator
└── README.md                       # This instruction guide
```

---

## Setup & Running Instructions

### Prerequisites
- Python 3.10+
- Node.js v18+ & npm
- Gemini API Key (get one from [Google AI Studio](https://aistudio.google.com/))

---

### Option A: Local Development Setup (Quickest)

#### 1. Setup the Backend
Open a terminal in the `backend/` directory:
```bash
# Create python virtual environment
python -m venv .venv

# Activate the virtual environment
# On Windows PowerShell:
.venv\Scripts\Activate.ps1
# On Linux/macOS:
source .venv/bin/activate

# Upgrade pip and install dependencies
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Set your Gemini API Key in your shell or create a `.env` file in the `backend/` directory:
```bash
# On Windows PowerShell:
$env:GEMINI_API_KEY="your-api-key-here"

# On Linux/macOS:
export GEMINI_API_KEY="your-api-key-here"
```

Start the FastAPI application:
```bash
python -m backend.app.main
```
The backend API documentation will be available at `http://localhost:8000/docs`. On startup, it automatically creates a template SQLite database (`data/sandbox_ecommerce.db`) and sets up a sandbox environment.

#### 2. Setup the Frontend
Open a new terminal in the `frontend/` directory:
```bash
# Install dependencies
npm install

# Run the Vite development server
npm run dev
```
The React dashboard application will load at `http://localhost:5173`.

---

### Option B: Docker Compose Deployment

To run both services fully containerized, configure your environment and boot with Docker Compose:

1. In the root workspace directory, set your environment key:
   - On Windows:
     ```powershell
     $env:GEMINI_API_KEY="your-api-key-here"
     ```
   - On Linux/macOS:
     ```bash
     export GEMINI_API_KEY="your-api-key-here"
     ```

2. Spin up the container services:
   ```bash
   docker-compose up --build
   ```

- The **React Dashboard UI** will be served at `http://localhost:5173`.
- The **FastAPI Backend API** will run at `http://localhost:8000`.
- The `./data` folder on the host is bound as a volume to persist query logs and sandbox uploads.

---

## Running Automated Tests

A suite of automated tests verifies safety checks, AST validation, execution parameters, and timeout limits.

To run these tests:
1. Ensure the backend virtualenv is activated.
2. In the root project directory, run:
```bash
python -m pytest backend/tests/
```

The tests cover:
- Passing of correct `SELECT` statements (joins, subqueries, unions, CTEs).
- Rejection of modifying statements (`UPDATE`, `DELETE`, `DROP`, `INSERT`, `ALTER`, `TRUNCATE`).
- Rejection of statement-chaining (semicolons) and nested DML statements.
- Interruption of infinite-loop queries (using recursive CTEs) by the timeout controller.
