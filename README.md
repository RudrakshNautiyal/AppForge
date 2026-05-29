# AppForge — Natural Language → App Config Compiler

> A 4-stage compiler pipeline that converts natural language app descriptions into validated, execution-ready JSON configurations (UI schema · API schema · DB schema · Auth rules).

**Live Demo:** [your-url-here]  
**Built for:** AI Engineer Internship Demo Task

---

## Architecture

```
User Prompt
    │
    ▼
┌─────────────────────────────────────────────────────────────────┐
│  Stage 1: Intent Extraction                                     │
│  Parses raw text → structured intent JSON                       │
│  (features, entities, roles, payment, integrations, ambiguities)│
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│  Stage 2: System Design                                         │
│  Intent → app architecture                                      │
│  (data models, API surface, permission matrix, business rules)  │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│  Stage 3: Schema Generation                                     │
│  Produces four schemas simultaneously:                          │
│  • UI config (pages, components, layouts, data bindings)        │
│  • API config (endpoints, methods, request/response schemas)    │
│  • DB schema (tables, columns, indexes, foreign keys)           │
│  • Auth rules (roles, JWT config, route guards)                 │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│  Stage 4: Refinement + Validation + Auto-Repair                 │
│  Cross-layer consistency check:                                 │
│  • API fields ↔ DB columns                                      │
│  • UI data_sources ↔ real API paths                             │
│  • Roles ↔ auth_schema.roles                                    │
│  Surgically repairs issues (no blind retry)                     │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
              Final Config JSON (execution-ready)
```

---

## Key Design Decisions

### Why multi-stage?
Each stage has a single responsibility. This makes failures localised — if Stage 3 hallucinates a field, Stage 4 catches and repairs it without re-running Stages 1-2. This mirrors how compilers work (lexer → parser → semantic analysis → codegen).

### Validation + Auto-Repair (not blind retry)
The validator (`pipeline/validator.py`) runs ~15 specific checks:
- Missing DB timestamps → inject them
- Invalid HTTP methods → coerce to GET
- Undeclared roles → add to auth_schema
- UI data_source pointing to non-existent endpoint → find closest match
- Missing primary keys → add uuid `id` column

Repair is surgical: only broken parts are fixed, the rest of the config is preserved.

### Determinism
- Temperature=0.1 for generation stages, 0.0 for refinement
- Strict JSON-only output contracts enforced at each stage
- Pydantic response models on the API level
- JSON parse → strip markdown fences → regex fallback extraction

### Failure Handling
- Vague prompts: make assumptions, document them in `assumptions[]`
- Conflicting requirements: resolve with priority rules, document in `assumptions[]`
- Invalid JSON from LLM: strip fences → regex extract → raise with context
- Rate limits: exponential backoff with 3 retries

---

## Project Structure

```
appforge/
├── backend/
│   ├── main.py                  # FastAPI app, routes, pipeline orchestration
│   ├── requirements.txt
│   └── pipeline/
│       ├── llm.py               # Gemini API wrapper with retry
│       ├── stage1_intent.py     # Intent extraction
│       ├── stage2_design.py     # System design generation
│       ├── stage3_schema.py     # UI/API/DB/Auth schema generation
│       ├── stage4_refine.py     # Cross-layer refinement
│       ├── validator.py         # Validation + auto-repair engine
│       └── metrics.py           # Request metrics tracker
├── frontend/
│   ├── src/
│   │   ├── App.jsx              # Main app shell
│   │   ├── index.css            # Global styles
│   │   └── components/
│   │       ├── PipelineView.jsx # Live pipeline stage visualization
│   │       ├── JsonOutput.jsx   # JSON viewer with copy/download
│   │       ├── MetricsPanel.jsx # Live session metrics
│   │       └── ExamplePrompts.jsx
│   └── package.json
└── eval/
    └── eval_runner.py           # 20-prompt evaluation framework
```

---

## Quick Start

### 1. Clone & setup

```bash
git clone https://github.com/your-username/appforge
cd appforge
```

### 2. Backend

```bash
cd backend
pip install -r requirements.txt
```

Add your Gemini API key directly in `backend/pipeline/llm.py`:
```python
genai.configure(api_key="AIza...your key here")
```

Get your free key at [aistudio.google.com/apikey](https://aistudio.google.com/apikey)

```bash
uvicorn main:app --reload --port 8000
```

### 3. Frontend

```bash
cd frontend
npm install
npm run build
# Frontend is now served by FastAPI at http://localhost:8000
```

### 4. Open

Visit `http://localhost:8000` — enter a prompt, see the pipeline run.

---

## API

### `POST /generate`

```json
{
  "prompt": "Build a CRM with login, contacts, dashboard, and Stripe payments."
}
```

Response:
```json
{
  "success": true,
  "stages": { "intent": {...}, "design": {...}, "schemas": {...}, "refined": {...} },
  "final_config": {
    "app_name": "...",
    "ui_schema": {...},
    "api_schema": {...},
    "db_schema": {...},
    "auth_schema": {...}
  },
  "assumptions": ["JWT auth assumed since login required", "..."],
  "metrics": { "latency_seconds": 12.3, "retries": 1 },
  "errors": []
}
```

### `GET /metrics` — Session-level aggregated metrics  
### `GET /docs` — Swagger UI  
### `GET /health` — Health check

---

## Evaluation

Run the full 20-prompt evaluation suite (10 real + 10 edge cases):

```bash
cd eval
python eval_runner.py --api http://localhost:8000
```

Outputs a timestamped `eval_results_*.json` with:
- Success rate
- Avg latency per request
- Avg repair attempts
- Per-prompt results with failure types

**Edge cases tested:**
- Vague: `"Build me an app."`
- Conflicting: `"No login but role-based access"`
- Non-English input (Hindi)
- Overspecified (30+ features)
- Single-word (`"Twitter"`)
- Legacy migration from Excel schema

---

## Cost vs Quality Tradeoffs

| Setting | Latency | Cost | Quality |
|---|---|---|---|
| temperature=0.1 (gen stages) | ~10-15s | Free tier | High consistency |
| temperature=0.0 (refinement) | ~5-8s | Free tier | Deterministic fixes |
| max_tokens per stage | Tuned per stage | Controlled | No truncation |

**Model:** Gemini 2.0 Flash — chosen for large context window, fast response, and generous free tier (1500 req/day).

---

## Deployment (Render)

1. Create a **Web Service** on Render
2. Build command: `cd frontend && npm install && npm run build && cd ../backend && pip install -r requirements.txt`
3. Start command: `cd backend && uvicorn main:app --host 0.0.0.0 --port $PORT`
4. Add `GEMINI_API_KEY` in Environment Variables

## Author
Rudraksh Nautiyal - B.Tech CSE 
