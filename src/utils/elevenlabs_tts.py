"""ElevenLabs integration with an always-available spoken-text fallback."""
from __future__ import annotations

import json
import os
from pathlib import Path
import time
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class ElevenLabsTTS:
    VOICE_ID = "pNInz6obpgDQGcFmaJgB"

    def __init__(self, api_key: str | None = None, output_dir: str | Path | None = None):
        self.api_key = api_key or os.getenv("ELEVENLABS_API_KEY")
        self.output_dir = Path(output_dir) if output_dir else Path(__file__).resolve().parents[2] / "audio_output"

    def speak(self, text: str) -> str | None:
        if not self.api_key:
            return None
        self.output_dir.mkdir(parents=True, exist_ok=True)
        output = self.output_dir / f"impact_report_{int(time.time() * 1000)}.mp3"
        payload = json.dumps({
            "text": text,
            "model_id": "eleven_multilingual_v2",
            "voice_settings": {"stability": 0.55, "similarity_boost": 0.75},
        }).encode()
        request = Request(
            f"https://api.elevenlabs.io/v1/text-to-speech/{self.VOICE_ID}", data=payload, method="POST",
            headers={"Accept": "audio/mpeg", "Content-Type": "application/json", "xi-api-key": self.api_key},
        )
        try:
            with urlopen(request, timeout=30) as response:
                output.write_bytes(response.read())
            return str(output)
        except (HTTPError, URLError, TimeoutError, OSError):
            return None

    @staticmethod
    def spoken_report(change: str, affected: int, risks: list[dict[str, Any]], penalty: float, flags: list[dict[str, Any]]) -> str:
        parts = [f"Impact analysis complete for: {change}.", f"{affected} downstream systems are affected."]
        likely = sum(risk.get("risk_level") == "breach_likely" for risk in risks)
        if likely:
            parts.append(f"Critical: {likely} likely SLA breach{'es' if likely != 1 else ''} identified.")
        if penalty:
            parts.append(f"Total penalty exposure is ${penalty:,.0f}.")
        if flags:
            frameworks = sorted({flag["framework_key"] for flag in flags})
            parts.append(f"Compliance review is required for {', '.join(frameworks)}.")
        parts.append("Recommended next steps: notify affected teams, confirm approvals, and prepare a tested rollback plan before proceeding.")
        return " ".join(parts)
