from pathlib import Path

import pytest

from scripts.serve import frontend_needs_build, monitor_pair


class FakeProcess:
    def __init__(self, states):
        self.states = iter(states)
        self.last = None

    def poll(self):
        self.last = next(self.states, self.last)
        return self.last


def test_frontend_build_required_without_build_id(tmp_path: Path):
    assert frontend_needs_build(tmp_path, "http://127.0.0.1:8000") is True


def test_frontend_build_reused_only_for_matching_backend_url(tmp_path: Path):
    next_dir = tmp_path / ".next"
    next_dir.mkdir()
    (next_dir / "BUILD_ID").write_text("build", encoding="utf-8")
    (next_dir / "driftmap-backend-url").write_text("http://127.0.0.1:8000", encoding="utf-8")

    assert frontend_needs_build(tmp_path, "http://127.0.0.1:8000") is False
    assert frontend_needs_build(tmp_path, "http://127.0.0.1:9000") is True


def test_supervisor_fails_when_backend_exits():
    with pytest.raises(RuntimeError, match="Backend exited unexpectedly"):
        monitor_pair(FakeProcess([None, 2]), FakeProcess([None, None]), interval=0)


def test_supervisor_returns_frontend_exit_status():
    assert monitor_pair(FakeProcess([None, None]), FakeProcess([None, 7]), interval=0) == 7
