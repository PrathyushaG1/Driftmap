"""Curated change policies with a generic graph-analysis fallback."""
from __future__ import annotations

import json
from pathlib import Path
import re
from typing import Any


class ChangeCatalog:
    def __init__(self, path: str | Path | None = None):
        path = Path(path) if path else Path(__file__).resolve().parents[1] / "data" / "change-patterns.json"
        self.patterns = json.loads(path.read_text(encoding="utf-8"))["patterns"]

    def match(self, description: str) -> dict[str, Any] | None:
        normalized = description.casefold()
        return next((item for item in self.patterns if any(re.search(rule, normalized) for rule in item["match"])), None)
