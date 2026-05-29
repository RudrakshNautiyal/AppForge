"""
Stage 1 — Intent Extraction
Parses raw user prompt into a structured intermediate representation.
Identifies: features, entities, roles, auth needs, payment, integrations.
"""

import json
import re
from .llm import call_llm

INTENT_SYSTEM_PROMPT = """You are the Intent Extraction module of an app-compiler pipeline.

Your job: parse a natural language app description into a structured JSON intent object.

Output ONLY valid JSON with this exact schema:
{
  "app_name": "string — inferred app name",
  "app_type": "crm|ecommerce|saas|dashboard|social|marketplace|other",
  "core_features": ["list of atomic features"],
  "entities": [
    { "name": "EntityName", "description": "what it represents" }
  ],
  "user_roles": ["role1", "role2"],
  "auth_required": true,
  "payment_required": false,
  "pages": ["list of page names inferred from features"],
  "integrations": ["list of third-party services needed"],
  "assumptions": ["list of assumptions made for vague/missing inputs"],
  "ambiguities": ["list of unclear requirements that needed inference"]
}

Rules:
- If prompt is vague, make reasonable assumptions and document them in "assumptions"
- Never ask for clarification — infer and document
- Be exhaustive with entities and features
- Output ONLY the JSON object, no markdown, no commentary"""


async def extract_intent(prompt: str) -> dict:
    user_msg = f"Extract intent from this app description:\n\n{prompt}"

    raw = await call_llm(
        system=INTENT_SYSTEM_PROMPT,
        user=user_msg,
        temperature=0.1,
        max_tokens=1500,
    )

    result = safe_parse_json(raw)
    result["_stage"] = "intent_extraction"
    result["_raw_prompt"] = prompt
    return result


def safe_parse_json(raw: str) -> dict:
    # Strip markdown fences if present
    cleaned = re.sub(r"```(?:json)?|```", "", raw).strip()
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        # Attempt to extract JSON object from response
        match = re.search(r"\{.*\}", cleaned, re.DOTALL)
        if match:
            return json.loads(match.group())
        raise ValueError(f"Stage 1 failed to produce valid JSON: {raw[:300]}")
