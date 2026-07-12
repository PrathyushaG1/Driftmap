# ◈ DRIFTMAP

> **See every drift before it becomes a disaster.**

DRIFTMAP is an end-to-end Enterprise Change Impact Engine. Five cooperating agents replace the manual Engineering Change Management review: one sentence becomes a dependency blast radius, contractual exposure, compliance controls, a written report, and an optional spoken briefing.

## What works

- **Orchestrator** classifies intent, chooses an analysis plan, delegates, and quality-checks results.
- **Discovery** traverses a validated graph of **52 services and 134 dependencies**.
- **SLA Guardian** identifies contractual risks, dollar exposure, mitigations, and approval levels.
- **Compliance** maps changes to GDPR, SOC 2, PCI-DSS, and HIPAA controls.
- **Reporter** produces Markdown and spoken briefing text; ElevenLabs MP3 requires configuration and explicit consent for each run.
- **Observability** writes a JSONL trace and run metadata with step, latency, token, and estimated cost data.
- **Management console** supports change input, demo scenarios, detailed results, trace inspection, and session history.
- **Evaluation** contains 10 named scenarios; the checked-in evaluator writes machine-readable evidence.

## Architecture

```text
User / Streamlit console
          │
          ▼
  Orchestrator Agent
     ├── Discovery Agent ── dependency graph
     ├── SLA Guardian ───── contractual registry   ┐ parallel
     ├── Compliance Agent ─ regulatory controls    ┘
     └── Reporter Agent ─── Markdown + speech + optional MP3
          │
          ├── JSONL trace + metadata
          └── dashboard / run history
```

Curated enterprise policies in `src/data/change-patterns.json` make common changes deterministic and explainable. Generic changes traverse both callers and runtime dependencies. Unresolved services fail closed with a **manual validation required** decision instead of a false approval.

## Quick start

Requires Python 3.11 or 3.12 and [uv](https://docs.astral.sh/uv/). The repository pins Python 3.11 for reliable Streamlit testing on Windows.

```bash
uv sync --dev
uv run streamlit run src/dashboard/app.py
```

Open <http://localhost:8501>, keep **Deprecate Payments API v1**, and select **Analyze impact**.

### Deployment access control

Set an access token before exposing the dashboard outside a trusted local network:

```bash
export DRIFTMAP_ACCESS_TOKEN='replace-with-a-long-random-token'
uv run streamlit run src/dashboard/app.py
```

When configured, the dashboard reveals no topology or reports until the token is entered. Place production deployments behind TLS and an identity-aware proxy as an additional boundary.

### Optional voice audio

Spoken report text always works. To synthesize MP3 audio:

```bash
export ELEVENLABS_API_KEY='your-key'
```

The integration uses ElevenLabs' multilingual v2 model and fails safely to text if the key or service is unavailable. Audio is off by default even when a key exists; the operator must opt in for each analysis because its summary is sent to ElevenLabs.

## Verification

```bash
# Full automated suite (engine + 10 eval contracts + dashboard result contract)
uv run pytest -q

# Static quality gate
uv run ruff check src tests scripts verification.py

# Golden demo path
uv run python verification.py

# Named eval suite with evidence artifact
uv run python scripts/run_eval.py
```

Evaluation evidence is written to `proof/eval-results.json`. Runtime traces are written to `logs/run_<id>.jsonl` with matching metadata files.

## Golden scenario contract

`Deprecate Payments API v1` returns:

- 9 affected systems
- 2 SLA risks
- $15,000 penalty exposure
- 1 PCI-DSS compliance flag
- written and spoken reports
- a 10-step observable agent trace

## Project layout

```text
src/
  agents/       orchestrator + four specialists
  dashboard/    Streamlit management console
  data/         graph, registries, controls, policies, eval set
  utils/        shared context, graph, logs, costs, voice
scripts/        evaluation runner
proof/          generated evaluation evidence
tests/          unit, acceptance, eval, and dashboard tests
verification.py golden-path smoke test
```

## Cost semantics

This prototype's analysis is deterministic and invokes no LLM API. The dashboard reports **estimated equivalent model cost** for scoring/observability and labels that basis explicitly. ElevenLabs is the only optional paid network call.

## Demo flow

1. Enter **Deprecate Payments API v1**.
2. Show the five-agent execution status and 9-system blast radius.
3. Open the spoken briefing; play audio when ElevenLabs is configured.
4. Show SLA exposure, PCI control, and the agent trace.
5. Run **Change password policy to 16 characters** to demonstrate a distinct compliance-heavy route.
