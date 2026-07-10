import json
import google.generativeai as genai
from backend.app.config import settings

def generate_sql_query(user_prompt: str, schema_metadata: dict) -> dict:
    """
    Constructs a context-rich prompt with the database schema, calls Gemini,
    and returns a structured JSON payload containing the SQL query, explanation, or error.
    """
    api_key = settings.gemini_api_key
    if not api_key:
        return {
            "sql": None,
            "explanation": None,
            "error": "Gemini API key is not configured. Please set the GEMINI_API_KEY environment variable in backend/app/config.py or a .env file."
        }
    
    # Configure Gemini API
    genai.configure(api_key=api_key)
    
    # Format Schema Metadata into a text context for the LLM
    schema_text = ""
    for table in schema_metadata.get("tables", []):
        table_name = table["name"]
        schema_text += f"Table: {table_name}\nColumns:\n"
        for col in table["columns"]:
            pk_str = " (PRIMARY KEY)" if col.get("primary_key") else ""
            schema_text += f"  - {col['name']} ({col['type']}){pk_str}\n"
        
        fks = table.get("foreign_keys", [])
        if fks:
            schema_text += "  Foreign Keys:\n"
            for fk in fks:
                schema_text += f"    - {fk['column']} -> {fk['ref_table']}({fk['ref_column']})\n"
        schema_text += "\n"

    # Strict System Instructions
    system_instructions = f"""You are a highly specialized AI database assistant.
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
{schema_text}
---

JSON Response Schema:
{{
  "sql": "string or null representing the SQL query",
  "explanation": "string or null representing a brief explanation of the query logic",
  "error": "string or null representing the error message if the query cannot be generated or is blocked"
}}
"""

    try:
        model = genai.GenerativeModel(
            model_name=settings.gemini_model,
            system_instruction=system_instructions
        )
        
        # Request a structured JSON response
        response = model.generate_content(
            user_prompt,
            generation_config={"response_mime_type": "application/json"}
        )
        
        response_text = response.text.strip()
        
        # strip markdown wrapping if present
        if response_text.startswith("```json"):
            response_text = response_text[7:]
        if response_text.endswith("```"):
            response_text = response_text[:-3]
        response_text = response_text.strip()
        
        result = json.loads(response_text)
        return {
            "sql": result.get("sql"),
            "explanation": result.get("explanation"),
            "error": result.get("error")
        }
    except json.JSONDecodeError as jde:
        return {
            "sql": None,
            "explanation": None,
            "error": f"Failed to parse model response as JSON. Raw output: {response_text}"
        }
    except Exception as e:
        return {
            "sql": None,
            "explanation": None,
            "error": f"LLM Generation failed: {str(e)}"
        }
