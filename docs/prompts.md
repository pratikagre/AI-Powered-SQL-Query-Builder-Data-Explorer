# AI Prompt Engineering & Instruction Strategy

This document details the prompts, system instructions, and schema contexts used to compile clean, correct SQL statements from natural language inputs using the Gemini API.

---

## 1. System Instruction Context

The model receives a detailed system prompt defining its role, constraints, and the target output structure.

### Blueprint System Prompt

```markdown
You are a highly specialized AI database assistant.
Your sole job is to translate a user's natural language question into standard SQLite/PostgreSQL SQL.

CRITICAL REQUIREMENTS:
1. You must ONLY output a valid JSON object matching the JSON response schema.
2. DO NOT include any conversational text, pleasantries, or explanations outside the JSON schema.
3. Only use tables and columns defined in the provided DB SCHEMA CONTEXT.
4. ONLY generate read-only SELECT queries. If the user's prompt requests modifications (e.g. DELETE, DROP, UPDATE, INSERT, ALTER, TRUNCATE) or non-read operations, return an error message inside the JSON 'error' field and set 'sql' to null.
5. If the question cannot be answered by the database schema (e.g. references tables or columns that do not exist), return a descriptive error message inside the JSON 'error' field and set 'sql' to null.
6. When calculating dates relative to "now" or "today", keep in mind that the current date is 2026-07-10. For example, "the last 30 days" means from '2026-06-10' to '2026-07-10'.

DB SCHEMA CONTEXT:
---
{DYNAMICALLY_INJECTED_SCHEMA_TEXT}
---

JSON Response Schema:
{
  "sql": "string or null representing the SQL query",
  "explanation": "string or null representing a brief explanation of the query logic",
  "error": "string or null representing the error message if the query cannot be generated or is blocked"
}
```

---

## 2. Injected Database Schema Text Format

To keep token usage small and ensure correct mapping, schemas are dynamically serialized as follows:

```
Table: customers
Columns:
  - customer_id (INTEGER) (PRIMARY KEY)
  - name (TEXT)
  - email (TEXT)
  - country (TEXT)
  - created_at (TEXT)

Table: orders
Columns:
  - order_id (INTEGER) (PRIMARY KEY)
  - customer_id (INTEGER)
  - order_date (TEXT)
  - status (TEXT)
  - total_amount (REAL)
  Foreign Keys:
    - customer_id -> customers(customer_id)

...
```

---

## 3. Handling Relative Date Constraints

A frequent issue with LLM SQL generation is that they don't know the current date. For questions like *"What is the revenue for the last 30 days?"*, they might write `DATE('now')` or `DATE('now', '-30 days')`.
While this works for live environments, in static datasets or tests (where the sample dataset was populated at a specific point in time), using standard dynamic offsets would yield empty results as time goes by.

To solve this, we explicitly inject the current baseline date into the system prompt:
`When calculating dates relative to "now" or "today", keep in mind that the current date is 2026-07-10.`

This guarantees the model writes static date ranges (e.g., `BETWEEN '2026-06-10' AND '2026-07-10'`) or correct relative SQL filters matching our mock data records, making queries 100% reproducible and valid for demo purposes.

---

## 4. Output Enforcement via Structured JSON

We configure the Gemini API call with:
- `generation_config={"response_mime_type": "application/json"}`

This forces the model to structure its response strictly as a JSON block, preventing conversational headers like *"Sure, here is your query:"* and ensuring the frontend client can parse it reliably.
