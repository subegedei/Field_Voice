import importlib.util
import json
import subprocess
from pathlib import Path

import pytest


@pytest.mark.parametrize("failure", ["exit", "timeout"])
def test_runner_records_failure_and_continues_without_launching_tools(
    tmp_path, monkeypatch, failure
):
    path = Path(__file__).resolve().parents[2] / "scripts/verify_all.py"
    spec = importlib.util.spec_from_file_location("verification_runner_under_test", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    pin = tmp_path / "fixtures/evaluation/critical_manifest.sha256"
    pin.parent.mkdir(parents=True)
    pin.write_text("0" * 64)
    monkeypatch.setattr(module, "ROOT", tmp_path)
    created = []

    class Process:
        def __init__(self, command, **kwargs):
            self.index, self.waits, self.killed = len(created), 0, False
            created.append(self)

        def wait(self, timeout):
            self.waits += 1
            if self.index == 0 and failure == "timeout" and self.waits == 1:
                raise subprocess.TimeoutExpired("fake", timeout)
            return 2 if self.index == 0 and failure == "exit" else 0

        def kill(self):
            self.killed = True

    monkeypatch.setattr(module.subprocess, "Popen", Process)
    output = tmp_path / "results"
    report = module.run_checks(output, rounds=1)
    assert len(created) == len(report["checks"]) == 8
    assert report["passed"] is False
    assert all(r["passed"] for r in report["checks"][1:])
    if failure == "timeout":
        assert created[0].killed
        assert report["checks"][0]["error_class"] == "TimeoutExpired"
    assert json.loads((output / "verification.json").read_text())["passed"] is False
