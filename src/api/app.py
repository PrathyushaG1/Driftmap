"""FastAPI transport for the DRIFTMAP agent engine."""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Annotated, Any

from fastapi import FastAPI, HTTPException, Query
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from src.agents.orchestrator import OrchestratorAgent
from src.api.store import RunRepository
from src.utils.graph_loader import get_graph


ROOT = Path(__file__).resolve().parents[2]


class AnalyzeRequest(BaseModel):
    change_description: Annotated[str, Field(min_length=1, max_length=2000)]
    allow_external_tts: bool = False


class RunList(BaseModel):
    runs: list[dict[str, Any]]


def create_app(
    *,
    log_dir: str | Path | None = None,
    result_dir: str | Path | None = None,
) -> FastAPI:
    logs = Path(log_dir) if log_dir else ROOT / "logs" / "api"
    results = Path(result_dir) if result_dir else ROOT / "logs" / "results"
    repository = RunRepository(results)
    engine = OrchestratorAgent(log_dir=logs)
    app = FastAPI(title="DRIFTMAP API", version="0.2.0", docs_url="/api/docs", openapi_url="/api/openapi.json")

    allowed_origins = [origin.strip() for origin in os.getenv("DRIFTMAP_CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000,http://localhost:8501,http://127.0.0.1:8501").split(",") if origin.strip()]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=allowed_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type"],
    )

    @app.get("/api/health")
    def health() -> dict[str, Any]:
        stats = get_graph().statistics()
        return {
            "status": "ok",
            "service": "driftmap-api",
            "graph": {"services": stats["total_services"], "dependencies": stats["total_dependencies"]},
        }

    @app.get("/api/catalog")
    def catalog() -> dict[str, Any]:
        stats = get_graph().statistics()
        evals = json.loads((ROOT / "src" / "data" / "eval-set.json").read_text(encoding="utf-8"))["eval_scenarios"]
        return {
            "graph": {"services": stats["total_services"], "dependencies": stats["total_dependencies"], "teams": stats["teams"]},
            "agents": ["Orchestrator", "Discovery", "SLA Guardian", "Compliance", "Reporter"],
            "scenarios": [{"id": item["id"], "name": item["name"], "input": item["input"]} for item in evals],
        }

    @app.post("/api/analyze")
    async def analyze(request: AnalyzeRequest) -> dict[str, Any]:
        result = await run_in_threadpool(
            engine.process_change,
            request.change_description,
            repository.list(5),
            allow_external_tts=request.allow_external_tts,
        )
        if result["status"] != "success":
            raise HTTPException(status_code=500, detail=result.get("error", "Analysis failed"))
        repository.save(result)
        return result

    @app.get("/api/runs", response_model=RunList)
    def runs(limit: Annotated[int, Query(ge=1, le=100)] = 20) -> dict[str, Any]:
        return {"runs": repository.list(limit)}

    @app.get("/api/runs/{run_id}")
    def run_detail(run_id: str) -> dict[str, Any]:
        result = repository.get(run_id)
        if result is None:
            raise HTTPException(status_code=404, detail="Run not found")
        return result

    return app


app = create_app()
