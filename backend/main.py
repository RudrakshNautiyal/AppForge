import pathlib
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
import asyncio
import time

from pipeline.stage1_intent import extract_intent
from pipeline.stage2_design import generate_system_design
from pipeline.stage3_schema import generate_schemas
from pipeline.stage4_refine import refine_and_validate
from pipeline.validator import validate_and_repair
from pipeline.metrics import MetricsTracker

# ── Paths ────────────────────────────────────────────────────────
BASE_DIR = pathlib.Path(__file__).parent.resolve()
FRONTEND_DIST = (BASE_DIR / ".." / "frontend" / "dist").resolve()

# ── App ──────────────────────────────────────────────────────────
app = FastAPI(title="AppForge — NL to App Config Compiler", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

metrics = MetricsTracker()


# ── Schemas ──────────────────────────────────────────────────────
class GenerateRequest(BaseModel):
    prompt: str


class GenerateResponse(BaseModel):
    success: bool
    stages: dict
    final_config: dict
    assumptions: list[str]
    metrics: dict
    errors: list[str]


# ── API Routes ───────────────────────────────────────────────────
@app.post("/generate", response_model=GenerateResponse)
async def generate_config(request: GenerateRequest):
    prompt = request.prompt.strip()
    if not prompt:
        raise HTTPException(status_code=400, detail="Prompt cannot be empty")

    start_time = time.time()
    errors = []
    assumptions = []
    stages = {}
    retries = 0

    try:
        intent_result = await extract_intent(prompt)
        stages["intent"] = intent_result
        assumptions.extend(intent_result.get("assumptions", []))

        design_result = await generate_system_design(intent_result)
        stages["design"] = design_result

        schema_result = await generate_schemas(intent_result, design_result)
        stages["schemas"] = schema_result

        for attempt in range(3):
            refined = await refine_and_validate(schema_result, intent_result, design_result)
            validation = validate_and_repair(refined)

            if validation["valid"]:
                stages["refined"] = refined
                stages["validation"] = validation
                break
            else:
                retries += 1
                errors.extend(validation["errors"])
                schema_result = validation["repaired"]
                if attempt == 2:
                    stages["refined"] = refined
                    stages["validation"] = validation
                    errors.append("Max repair attempts reached — partial output returned")

        latency = round(time.time() - start_time, 2)
        metrics.record(prompt, success=not bool(errors), retries=retries,
                       latency=latency, failure_types=errors)

        return GenerateResponse(
            success=True,
            stages=stages,
            final_config=stages.get("refined", schema_result),
            assumptions=assumptions,
            metrics={"latency_seconds": latency, "retries": retries, "repair_attempts": retries},
            errors=errors,
        )

    except Exception as e:
        latency = round(time.time() - start_time, 2)
        metrics.record(prompt, success=False, retries=retries,
                       latency=latency, failure_types=[str(e)])
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/metrics")
def get_metrics():
    return metrics.summary()


@app.get("/health")
def health():
    return {"status": "ok"}


# ── Serve React Frontend ─────────────────────────────────────────
if FRONTEND_DIST.exists():
    # Serve static assets
    app.mount("/assets", StaticFiles(directory=str(FRONTEND_DIST / "assets")), name="assets")

    # Catch-all: serve index.html for every other route
    @app.get("/{full_path:path}")
    def serve_frontend(full_path: str = ""):
        return FileResponse(str(FRONTEND_DIST / "index.html"))

    # Root
    @app.get("/")
    def root():
        return FileResponse(str(FRONTEND_DIST / "index.html"))
else:
    @app.get("/")
    def root():
        return {"status": "AppForge running", "version": "1.0.0",
                "error": f"Frontend not found at {FRONTEND_DIST}"}
