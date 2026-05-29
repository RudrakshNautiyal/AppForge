"""
Stage 4 — Refinement Layer
Cross-layer consistency pass:
  - DB tables must match API endpoints
  - API fields must match DB columns
  - UI data_sources must map to real API paths
  - Auth guards must match defined roles
  - Business rules from Stage 2 must be reflected
"""

import json
import re
from .llm import call_llm

REFINE_SYSTEM_PROMPT = """You are the Refinement module of an app-compiler pipeline.

Your job: receive schemas from previous stages + original intent/design,
detect ALL inconsistencies, and produce a single coherent, corrected config.

Common issues to fix:
- API endpoint references DB table that doesn't exist → create the table
- UI component data_source points to non-existent endpoint → fix path
- Role mentioned in permissions but missing from auth_schema.roles → add it
- DB foreign key references non-existent table → fix or remove
- Missing created_at/updated_at on tables → add them
- API request body field names that don't match DB column names → reconcile
- Payment endpoints missing if payment_required was true in intent

Output ONLY the corrected, unified JSON with this schema:
{
  "app_name": "string",
  "app_type": "string",
  "version": "1.0.0",
  "generated_at": "ISO timestamp",
  "ui_schema": { ... },
  "api_schema": { ... },
  "db_schema": { ... },
  "auth_schema": { ... },
  "business_rules": ["..."],
  "assumptions": ["..."]
}

Output ONLY the JSON object, no markdown, no commentary."""


async def refine_and_validate(schemas: dict, intent: dict, design: dict) -> dict:
    import datetime

    user_msg = (
        f"Refine and reconcile these schemas.\n\n"
        f"ORIGINAL INTENT:\n{json.dumps(intent, indent=2)}\n\n"
        f"SYSTEM DESIGN:\n{json.dumps(design, indent=2)}\n\n"
        f"GENERATED SCHEMAS:\n{json.dumps(schemas, indent=2)}"
    )

    raw = await call_llm(
        system=REFINE_SYSTEM_PROMPT,
        user=user_msg,
        temperature=0.0,   # Deterministic for refinement
        max_tokens=4500,
    )

    result = safe_parse_json(raw)

    # Inject metadata
    result["app_name"] = result.get("app_name") or intent.get("app_name", "GeneratedApp")
    result["app_type"] = result.get("app_type") or intent.get("app_type", "saas")
    result["version"] = "1.0.0"
    result["generated_at"] = datetime.datetime.utcnow().isoformat() + "Z"
    result["assumptions"] = (
        result.get("assumptions", []) + intent.get("assumptions", [])
    )
    result["_stage"] = "refinement"
    return result


def safe_parse_json(raw: str) -> dict:
    cleaned = re.sub(r"```(?:json)?|```", "", raw).strip()
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", cleaned, re.DOTALL)
        if match:
            return json.loads(match.group())
        raise ValueError(f"Stage 4 failed to produce valid JSON: {raw[:300]}")
