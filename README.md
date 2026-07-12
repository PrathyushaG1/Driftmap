# ◈ DRIFTMAP

> **See every drift before it becomes a disaster.**

DRIFTMAP is an enterprise change-impact agency. A manager agent coordinates four specialists to turn one proposed change into a technical blast radius, contractual exposure, regulatory controls, accountable owners, and an executive briefing.

The product now ships as a **modern Next.js command center backed by a FastAPI service**. The original Streamlit interface has been removed.

## Product capabilities

- **Orchestrator** classifies change intent, builds the work plan, delegates, and applies a fail-closed decision gate.
- **Discovery** traverses callers and runtime dependencies across **52 services and 134 edges**.
- **SLA Guardian** uses the configured registry to calculate exposure and accountable approval level.
- **Compliance** maps changes to GDPR, SOC 2, PCI-DSS, and HIPAA controls without weakening source-framework severity.
- **Reporter** produces written and spoken-text briefings; ElevenLabs requires explicit per-run consent.
- **FastAPI** exposes typed analysis, catalog, health, and durable run-history endpoints.
- **Next.js 16** provides the responsive management UI, dependency map, risk workspace, trace timeline, history, and robust loading/error states.
- **JSONL observability** records agent handoffs, latency, token estimates, cost estimates, and quality-gate status.

## Architecture

```text
Browser
  │
  ▼
Next.js 16 UI (:8501)
  │ same-origin /api/backend/* proxy
  ▼
FastAPI (:8000)
  │
  ├── Orchestrator
  │    ├── Discovery ───────── dependency-graph.json
  │    ├── SLA Guardian ────── sla-registries.json
  │    ├── Compliance ──────── compliance-frameworks.json
  │    └── Reporter ────────── text + optional ElevenLabs MP3
  │
  ├── logs/api/*.jsonl
  └── logs/results/*.json ──── durable run history
```

The browser never needs the backend host directly. Next.js proxies API calls server-side through `/api/backend/*`, avoiding cross-origin drift between development, tunnel, and hosted deployments.

## Design system

`DESIGN.md` follows Google’s open DESIGN.md specification and is validated with `@google/design.md`. It defines:

- dark-native operations surfaces;
- Inter and JetBrains Mono typography;
- violet interaction color with semantic risk colors;
- WCAG-oriented contrast rules;
- responsive shell, metric, graph, decision, risk, and trace patterns;
- explicit operational do/don’t guidance.

Validate it with:

```bash
npx -y @google/design.md lint DESIGN.md
```

## Prerequisites

- Python 3.11 or 3.12
- [uv](https://docs.astral.sh/uv/)
- Node.js 20+
- npm 10+

## Install

```bash
uv sync --dev
cd frontend
npm install
npm run build
cd ..
```

## Run the complete product

The production supervisor installs/builds the frontend when needed, fingerprints the
backend proxy target, waits for FastAPI readiness, and terminates the web process if
either service exits:

```bash
bash scripts/start.sh
```

`uv run python scripts/serve.py` is the equivalent cross-platform command used by
the `Procfile`.

Open <http://localhost:8501>.

For separate development processes:

```bash
# terminal 1 — API
uv run uvicorn src.api.app:app --reload --host 127.0.0.1 --port 8000

# terminal 2 — Next.js
cd frontend
npm run dev -- --hostname 127.0.0.1 --port 8501
```

## API

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/api/health` | Service and graph health |
| `GET` | `/api/catalog` | Graph statistics, agents, demo scenarios |
| `POST` | `/api/analyze` | Execute the five-agent pipeline |
| `GET` | `/api/runs` | List durable analysis summaries |
| `GET` | `/api/runs/{run_id}` | Retrieve a complete prior run |
| `GET` | `/api/docs` | OpenAPI UI on the backend |

Example:

```bash
curl -X POST http://127.0.0.1:8000/api/analyze \
  -H 'Content-Type: application/json' \
  -d '{"change_description":"Deprecate Payments API v1"}'
```

Input is limited to 2,000 characters. Unresolved services return `manual_validation_required`; they never receive a false approval.

## Verification

```bash
# Python engine + API + 10 evaluation contracts
uv run pytest -q
uv run ruff check src tests scripts verification.py
uv run python verification.py
uv run python scripts/run_eval.py

# Next.js
cd frontend
npm run typecheck
npm run lint
npm test
npm run build
npm audit --omit=dev
```

Evaluation evidence is written to `proof/eval-results.json`.

## Golden scenario

`Deprecate Payments API v1` returns:

- 9 affected systems;
- 2 SLA risks;
- $15,000 modeled penalty exposure;
- 1 blocking PCI-DSS control;
- written and spoken-text reports;
- a 10-step observable agent trace.

## Environment

See `.env.example`.

- `DRIFTMAP_BACKEND_URL` — Next.js server-side proxy target.
- `DRIFTMAP_CORS_ORIGINS` — allowed direct-browser API origins.
- `ELEVENLABS_API_KEY` — optional; audio remains off unless the request explicitly allows external TTS.
- `API_PORT` / `PORT` — backend and frontend ports.

## Repository layout

```text
DESIGN.md                 Google DESIGN.md visual specification
frontend/                 Next.js 16 application
  app/                    App Router shell and global design system
  components/             Product console and dependency graph
  lib/                    Typed API client, contracts, presentation logic
src/
  agents/                 Manager and four specialists
  api/                    FastAPI application and durable run repository
  data/                   Graph, registries, controls, patterns, eval set
  utils/                  Shared context, logging, costs, graph, voice
scripts/start.sh          Starts API + production Next.js together
tests/                    Engine, governance, API, and evaluation tests
proof/eval-results.json   Reproducible evaluation evidence
```

## Security and data handling

- Unknown services fail closed.
- Approval routing comes from the SLA registry.
- Secret-like values are redacted before trace persistence.
- External voice synthesis is disabled by default and requires explicit consent.
- Put permanent internet deployments behind TLS and an identity-aware access layer.

## Cost semantics

The current analysis engine is deterministic and does not call an LLM API. Displayed model cost is an explicitly labeled equivalent estimate for observability and benchmark scoring. ElevenLabs is the only optional paid external call.
