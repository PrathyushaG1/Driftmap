"""Build and supervise the production FastAPI + Next.js process pair."""
from __future__ import annotations

import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
from urllib.error import URLError
from urllib.request import urlopen


ROOT = Path(__file__).resolve().parents[1]
FRONTEND = ROOT / "frontend"


def frontend_needs_build(frontend: Path, backend_url: str) -> bool:
    build_id = frontend / ".next" / "BUILD_ID"
    fingerprint = frontend / ".next" / "driftmap-backend-url"
    if not build_id.exists() or not fingerprint.exists():
        return True
    if fingerprint.read_text(encoding="utf-8").strip() != backend_url:
        return True

    build_time = build_id.stat().st_mtime
    source_roots = [frontend / "app", frontend / "components", frontend / "lib"]
    source_files = [
        frontend / "package.json",
        frontend / "package-lock.json",
        frontend / "next.config.ts",
        frontend / "tsconfig.json",
    ]
    for source_root in source_roots:
        if source_root.exists():
            source_files.extend(path for path in source_root.rglob("*") if path.is_file())
    return any(path.exists() and path.stat().st_mtime > build_time for path in source_files)


def ensure_frontend_build(frontend: Path, backend_url: str, environment: dict[str, str]) -> None:
    npm = shutil.which("npm")
    if npm is None:
        raise RuntimeError("npm is required to build the frontend")
    if not (frontend / "node_modules" / "next").exists():
        subprocess.run([npm, "ci", "--include=dev"], cwd=frontend, env=environment, check=True)
    if frontend_needs_build(frontend, backend_url):
        subprocess.run([npm, "run", "build"], cwd=frontend, env=environment, check=True)
        fingerprint = frontend / ".next" / "driftmap-backend-url"
        fingerprint.write_text(backend_url, encoding="utf-8")


def wait_for_health(url: str, timeout_seconds: float = 30) -> None:
    deadline = time.monotonic() + timeout_seconds
    while time.monotonic() < deadline:
        try:
            with urlopen(url, timeout=2) as response:  # noqa: S310 - local health endpoint
                if response.status == 200:
                    return
        except (URLError, TimeoutError, OSError):
            time.sleep(0.25)
    raise RuntimeError(f"Backend did not become ready within {timeout_seconds:.0f}s")


def terminate(process: subprocess.Popen[bytes] | None) -> None:
    if process is None or process.poll() is not None:
        return
    process.terminate()
    try:
        process.wait(timeout=5)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait(timeout=5)


def monitor_pair(
    api: subprocess.Popen[bytes],
    web: subprocess.Popen[bytes],
    *,
    interval: float = 0.5,
) -> int:
    while True:
        api_status = api.poll()
        web_status = web.poll()
        if api_status is not None:
            raise RuntimeError(f"Backend exited unexpectedly with status {api_status}")
        if web_status is not None:
            return web_status
        time.sleep(interval)


def main() -> int:
    api_port = int(os.getenv("API_PORT", "8000"))
    web_port = int(os.getenv("PORT", "8501"))
    web_host = os.getenv("HOST", "0.0.0.0")
    backend_url = os.getenv("DRIFTMAP_BACKEND_URL", f"http://127.0.0.1:{api_port}").rstrip("/")
    environment = os.environ.copy()
    environment["DRIFTMAP_BACKEND_URL"] = backend_url

    ensure_frontend_build(FRONTEND, backend_url, environment)

    api: subprocess.Popen[bytes] | None = None
    web: subprocess.Popen[bytes] | None = None
    try:
        api = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "src.api.app:app", "--host", "127.0.0.1", "--port", str(api_port)],
            cwd=ROOT,
            env=environment,
        )
        wait_for_health(f"http://127.0.0.1:{api_port}/api/health")

        npm = shutil.which("npm")
        if npm is None:
            raise RuntimeError("npm is required to start the frontend")
        web = subprocess.Popen(
            [npm, "run", "start", "--", "--hostname", web_host, "--port", str(web_port)],
            cwd=FRONTEND,
            env=environment,
        )

        return monitor_pair(api, web)
    except KeyboardInterrupt:
        return 130
    finally:
        terminate(web)
        terminate(api)


if __name__ == "__main__":
    raise SystemExit(main())
