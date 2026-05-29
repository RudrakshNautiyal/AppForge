"""
Stage 3 — Schema Generation
Converts system design into final schemas:
  - UI config (pages, components, layouts, forms)
  - API config (full endpoint specs)
  - DB schema (tables, columns, indexes, relations)
  - Auth rules (roles, guards, JWT config)
"""

import json
import re
from .llm import call_llm

SCHEMA_SYSTEM_PROMPT = """You are the Schema Generation module of an app-compiler pipeline.

Input: Structured intent + system design JSONs from previous stages.
Output: Complete, execution-ready schema config in JSON.

Output ONLY valid JSON with this exact schema:
{
  "ui_schema": {
    "theme": { "primary_color": "#hex", "font": "fontname", "mode": "light|dark" },
    "pages": [
      {
        "id": "page_id",
        "name": "PageName",
        "route": "/path",
        "layout": "sidebar|topnav|blank|dashboard",
        "auth_required": true,
        "roles": ["role"],
        "components": [
          {
            "id": "comp_id",
            "type": "table|form|card|chart|stat|modal|navbar|sidebar|button|input|list",
            "label": "Human Label",
            "props": {},
            "data_source": "api_endpoint_path or null",
            "actions": []
          }
        ]
      }
    ]
  },
  "api_schema": {
    "base_url": "/api/v1",
    "auth": { "type": "jwt", "token_expiry": "24h", "refresh_token": true },
    "endpoints": [
      {
        "id": "endpoint_id",
        "path": "/resource",
        "method": "GET|POST|PUT|DELETE|PATCH",
        "description": "string",
        "auth_required": true,
        "roles": ["role"],
        "request": {
          "headers": {},
          "body": { "fields": [ { "name": "field", "type": "string", "required": true } ] },
          "query_params": []
        },
        "response": {
          "success_code": 200,
          "schema": {}
        },
        "validation_rules": []
      }
    ]
  },
  "db_schema": {
    "engine": "postgresql",
    "tables": [
      {
        "name": "table_name",
        "columns": [
          { "name": "id", "type": "uuid", "primary_key": true, "auto_generate": true },
          { "name": "column_name", "type": "varchar|text|integer|boolean|timestamp|float|jsonb", "nullable": false, "unique": false, "default": null, "index": false }
        ],
        "foreign_keys": [
          { "column": "col_name", "references_table": "other_table", "references_column": "id", "on_delete": "CASCADE|SET_NULL|RESTRICT" }
        ],
        "indexes": []
      }
    ]
  },
  "auth_schema": {
    "provider": "custom_jwt",
    "roles": ["role1", "role2"],
    "guards": [
      { "route": "/path", "roles": ["role"], "redirect_if_unauthorized": "/login" }
    ],
    "password_policy": { "min_length": 8, "require_special": true },
    "session": { "strategy": "jwt", "expiry": "24h" }
  }
}

Rules:
- Every DB table must have an id (uuid primary key) and timestamps (created_at, updated_at)
- Every API endpoint must map to a DB table operation
- Every UI component must have a data_source mapping to an API endpoint
- Output ONLY the JSON object, no markdown, no commentary"""


async def generate_schemas(intent: dict, design: dict) -> dict:
    user_msg = (
        f"Generate full schemas for:\n\nINTENT:\n{json.dumps(intent, indent=2)}"
        f"\n\nDESIGN:\n{json.dumps(design, indent=2)}"
    )

    raw = await call_llm(
        system=SCHEMA_SYSTEM_PROMPT,
        user=user_msg,
        temperature=0.1,
        max_tokens=4000,
    )

    result = safe_parse_json(raw)
    result["_stage"] = "schema_generation"
    return result


def safe_parse_json(raw: str) -> dict:
    cleaned = re.sub(r"```(?:json)?|```", "", raw).strip()
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", cleaned, re.DOTALL)
        if match:
            return json.loads(match.group())
        raise ValueError(f"Stage 3 failed to produce valid JSON: {raw[:300]}")
