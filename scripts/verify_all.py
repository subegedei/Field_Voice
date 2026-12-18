"""Run bounded offline software checks and preserve each failure. No real devices/AI."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]


def run_checks(output: Path, rounds: int = 20) -> dict:
    if not 1 <= rounds <= 50:
        raise ValueError("Rounds must be between 1 and 50")
    output = output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    python = sys.executable
    manifest = ROOT / "fixtures/evaluation/critical_manifest.jsonl"
    pin = (manifest.with_suffix(".sha256")).read_text(encoding="ascii").strip()
    commands = [
        ("readiness", [python, "-m", "fieldvoice", "--doctor", "--mode", "full_mock"], 30),
        ("lint", [python, "-m", "ruff", "check", "src", "tests", "scripts"], 30),
        ("format", [python, "-m", "ruff", "format", "--check", "src", "tests", "scripts"], 30),
        (
            "tests",
            [
                python,
                "-m",
                "pytest",
                "-q",
                "-m",
                "not hardware",
                f"--basetemp={output / 'pytest-temp'}",
                f"--junitxml={output / 'tests.xml'}",
            ],
            180,
        ),
        ("gui", [python, "scripts/gui_smoke.py", "--output", str(output / "gui.png")], 30),
        ("benchmark", [python, "scripts/benchmark.py", "--output", str(output / "benchmark")], 120),
        (
            "soak",
            [
                python,
                "scripts/soak_mock.py",
                "--output",
                str(output / "soak"),
                "--rounds",
                str(rounds),
            ],
            60 * rounds + 30,
        ),
        (
            "evaluation",
            [
                python,
                "-m",
                "fieldvoice.data_tools.evaluate_asr",
                str(ROOT / "fixtures/evaluation/critical_comparison.jsonl"),
                "--manifest",
                str(manifest),
                "--manifest-sha256",
                pin,
                "--report",
                str(output / "evaluation.json"),
            ],
            30,
        ),
    ]
    env = {**os.environ, "PYTHONUTF8": "1", "QT_QPA_PLATFORM": "offscreen"}
    results = []
    for name, command, timeout in commands:
        started = time.perf_counter()
        code, error = None, None
        log = output / f"{name}.log"
        try:
            with log.open("x", encoding="utf-8") as handle:
                process = subprocess.Popen(
                    command, cwd=ROOT, env=env, stdout=handle, stderr=subprocess.STDOUT
                )
                try:
                    code = process.wait(timeout=timeout)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=10)
                    error = "TimeoutExpired"
        except OSError as exc:
            error = type(exc).__name__
        results.append(
            {
                "check": name,
                "exit_code": code,
                "error_class": error,
                "passed": code == 0 and error is None,
                "seconds": time.perf_counter() - started,
                "log": log.name,
            }
        )
        print(f"{name}: {'PASS' if results[-1]['passed'] else 'FAIL'}", flush=True)
        # Preserve partial results even if a later check is interrupted.
        report = {
            "passed": all(r["passed"] for r in results) and len(results) == len(commands),
            "checks": results,
            "hardware_used": False,
            "remote_requests": 0,
            "scope": "offline_software_checks_not_real_provider_or_hardware_quality",
        }
        (output / "verification.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output", type=Path, default=ROOT / "outputs" / f"verify_{uuid4().hex[:12]}"
    )
    parser.add_argument("--rounds", type=int, default=20)
    args = parser.parse_args()
    report = run_checks(args.output, args.rounds)
    print(f"Report folder: {args.output.resolve()}")
    raise SystemExit(0 if report["passed"] else 1)
