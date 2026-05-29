"""
Validation + Auto-Repair Engine
The core reliability layer — checks cross-layer consistency and surgically repairs issues.
Does NOT blindly retry — repairs only the broken parts.
"""

from typing import Any
import copy


REQUIRED_TOP_KEYS = ["ui_schema", "api_schema", "db_schema", "auth_schema"]
VALID_HTTP_METHODS = {"GET", "POST", "PUT", "DELETE", "PATCH"}
VALID_DB_TYPES = {
    "uuid", "varchar", "text", "integer", "boolean", "timestamp",
    "float", "jsonb", "json", "date", "bigint", "serial"
}


def validate_and_repair(config: dict) -> dict:
    """
    Main entry point — runs all checks and returns:
    {
      valid: bool,
      errors: [list of issues found],
      repaired: dict (the fixed config),
      repairs_made: [list of repairs applied]
    }
    """
    errors = []
    repairs = []
    cfg = copy.deepcopy(config)

    # ── 1. Top-level keys ────────────────────────────────────────
    for key in REQUIRED_TOP_KEYS:
        if key not in cfg:
            cfg[key] = _default_section(key)
            errors.append(f"Missing top-level key: {key}")
            repairs.append(f"Injected default for missing section: {key}")

    # ── 2. DB schema checks ──────────────────────────────────────
    db_table_names = set()
    tables = cfg.get("db_schema", {}).get("tables", [])
    for i, table in enumerate(tables):
        name = table.get("name")
        if not name:
            errors.append(f"DB table at index {i} has no name")
            continue
        db_table_names.add(name)

        # Ensure id column exists
        col_names = [c.get("name") for c in table.get("columns", [])]
        if "id" not in col_names:
            table["columns"].insert(0, {
                "name": "id", "type": "uuid",
                "primary_key": True, "auto_generate": True
            })
            repairs.append(f"Added missing 'id' column to table '{name}'")

        # Ensure timestamps
        for ts in ("created_at", "updated_at"):
            if ts not in col_names:
                table["columns"].append({
                    "name": ts, "type": "timestamp",
                    "nullable": False, "default": "now()"
                })
                repairs.append(f"Added missing '{ts}' to table '{name}'")

        # Validate column types
        for col in table.get("columns", []):
            ctype = col.get("type", "").lower()
            if ctype and ctype not in VALID_DB_TYPES:
                col["type"] = "varchar"
                errors.append(f"Invalid DB type '{ctype}' in {name}.{col.get('name')} — coerced to varchar")
                repairs.append(f"Coerced invalid type '{ctype}' → 'varchar' in {name}.{col.get('name')}")

        # Validate foreign keys
        for fk in table.get("foreign_keys", []):
            ref = fk.get("references_table")
            if ref and ref not in db_table_names and ref not in [t.get("name") for t in tables]:
                errors.append(f"FK in '{name}' references unknown table '{ref}'")
                # Don't remove — might be defined later; just flag

    # ── 3. API schema checks ──────────────────────────────────────
    api_paths = set()
    endpoints = cfg.get("api_schema", {}).get("endpoints", [])
    for i, ep in enumerate(endpoints):
        method = ep.get("method", "").upper()
        path = ep.get("path", "")
        if not path:
            errors.append(f"API endpoint at index {i} has no path")
            continue
        if method not in VALID_HTTP_METHODS:
            ep["method"] = "GET"
            errors.append(f"Invalid HTTP method '{method}' on {path} — defaulted to GET")
            repairs.append(f"Fixed invalid method '{method}' → GET on {path}")
        api_paths.add(path)
        # Ensure endpoint has id
        if not ep.get("id"):
            ep["id"] = f"ep_{i}_{path.replace('/', '_').strip('_')}"
            repairs.append(f"Generated missing id for endpoint {path}")

    # Ensure auth config exists
    if not cfg.get("api_schema", {}).get("auth"):
        cfg["api_schema"]["auth"] = {
            "type": "jwt", "token_expiry": "24h", "refresh_token": True
        }
        repairs.append("Injected default JWT auth config into api_schema")

    # ── 4. Auth schema checks ─────────────────────────────────────
    auth = cfg.get("auth_schema", {})
    defined_roles = set(auth.get("roles", []))

    # Collect all roles referenced across config
    referenced_roles = set()
    for ep in endpoints:
        for r in ep.get("roles", []):
            referenced_roles.add(r)
    for page in cfg.get("ui_schema", {}).get("pages", []):
        for r in page.get("roles", []):
            referenced_roles.add(r)

    missing_roles = referenced_roles - defined_roles
    if missing_roles:
        auth.setdefault("roles", [])
        for role in missing_roles:
            auth["roles"].append(role)
            repairs.append(f"Added missing role '{role}' to auth_schema.roles")
            errors.append(f"Role '{role}' used in endpoints/pages but not declared in auth_schema")

    # ── 5. UI schema checks ───────────────────────────────────────
    pages = cfg.get("ui_schema", {}).get("pages", [])
    for page in pages:
        if not page.get("id"):
            page["id"] = page.get("name", "unnamed").lower().replace(" ", "_")
            repairs.append(f"Generated id for page: {page.get('name')}")
        if not page.get("route"):
            page["route"] = "/" + page.get("name", "page").lower().replace(" ", "-")
            repairs.append(f"Generated route for page: {page.get('name')}")

        for comp in page.get("components", []):
            ds = comp.get("data_source")
            if ds and ds not in api_paths and api_paths:
                # Find closest matching path
                closest = _find_closest_path(ds, api_paths)
                if closest:
                    comp["data_source"] = closest
                    repairs.append(
                        f"Corrected data_source '{ds}' → '{closest}' in component '{comp.get('id', '')}'"
                    )
                    errors.append(f"UI component referenced non-existent API path '{ds}'")

    # ── Final verdict ─────────────────────────────────────────────
    valid = len(errors) == 0

    return {
        "valid": valid,
        "errors": errors,
        "repairs_made": repairs,
        "repaired": cfg,
    }


def _find_closest_path(target: str, paths: set) -> str | None:
    """Find the API path most similar to target (simple substring match)."""
    target_parts = set(target.strip("/").split("/"))
    best, best_score = None, 0
    for p in paths:
        p_parts = set(p.strip("/").split("/"))
        score = len(target_parts & p_parts)
        if score > best_score:
            best_score = score
            best = p
    return best


def _default_section(key: str) -> dict:
    defaults = {
        "ui_schema": {"theme": {"primary_color": "#3B82F6", "font": "Inter", "mode": "light"}, "pages": []},
        "api_schema": {"base_url": "/api/v1", "auth": {"type": "jwt", "token_expiry": "24h"}, "endpoints": []},
        "db_schema": {"engine": "postgresql", "tables": []},
        "auth_schema": {"provider": "custom_jwt", "roles": [], "guards": []},
    }
    return defaults.get(key, {})
