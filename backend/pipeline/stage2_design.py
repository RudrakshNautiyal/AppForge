"""
Stage 2 — System Design Layer
Takes structured intent → generates app architecture.
Defines: data models, API surface, role permissions, navigation flows.
"""

import json
import re
from .llm import call_llm

DESIGN_SYSTEM_PROMPT = """You are the System Design module of an app-compiler pipeline.

Input: A structured intent JSON from Stage 1.
Output: A complete app architecture JSON.

Output ONLY valid JSON with this exact schema:
{
  "data_models": [
    {
      "name": "ModelName",
      "fields": [
        { "name": "field_name", "type": "string|integer|boolean|datetime|float|uuid|text|json", "required": true, "unique": false, "default": null }
      ],
      "relations": [
        { "type": "belongs_to|has_many|many_to_many", "model": "OtherModel", "via": "field_or_table" }
      ]
    }
  ],
  "api_endpoints": [
    {
      "path": "/api/resource",
      "method": "GET|POST|PUT|DELETE|PATCH",
      "description": "what it does",
      "auth_required": true,
      "roles_allowed": ["role1"],
      "request_body": {},
      "response_schema": {},
      "query_params": []
    }
  ],
  "navigation": [
    { "page": "PageName", "path": "/route", "roles": ["role1"], "components": ["ComponentName"] }
  ],
  "permission_matrix": {
    "RoleName": {
      "ModelName": ["create", "read", "update", "delete"]
    }
  },
  "business_rules": [
    "string description of each business logic rule"
  ]
}

Rules:
- Every entity from intent must become a data model
- Every feature must map to at least one API endpoint
- All roles must appear in permission_matrix
- Output ONLY the JSON object, no markdown, no commentary"""


async def generate_system_design(intent: dict) -> dict:
    user_msg = f"Generate system design for this intent:\n\n{json.dumps(intent, indent=2)}"

    raw = await call_llm(
        system=DESIGN_SYSTEM_PROMPT,
        user=user_msg,
        temperature=0.1,
        max_tokens=3000,
    )

    result = safe_parse_json(raw)
    result["_stage"] = "system_design"
    return result


def safe_parse_json(raw: str) -> dict:
    cleaned = re.sub(r"```(?:json)?|```", "", raw).strip()
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", cleaned, re.DOTALL)
        if match:
            return json.loads(match.group())
        raise ValueError(f"Stage 2 failed to produce valid JSON: {raw[:300]}")
