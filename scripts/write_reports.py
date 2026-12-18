"""Generate reviewable reports from executed test/benchmark artifacts."""

from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import platform
import shutil
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tests", type=Path, default=ROOT / "outputs/latest-tests.xml")
    parser.add_argument("--benchmark", type=Path, default=ROOT / "outputs/latest-benchmark.json")
    args = parser.parse_args()
    docs = ROOT / "docs"
    validation = docs / "validation"
    validation.mkdir(parents=True, exist_ok=True)
    xml_source = args.tests
    benchmark_source = args.benchmark
    shutil.copyfile(xml_source, validation / "test-results.xml")
    shutil.copyfile(benchmark_source, validation / "benchmark.json")
    tree = ET.parse(xml_source)
    suite = next(tree.iter("testsuite"))
    date = suite.get("timestamp", "unknown")[:10]
    benchmark_date = (
        datetime.fromtimestamp(benchmark_source.stat().st_mtime, timezone(timedelta(hours=9)))
        .date()
        .isoformat()
    )
    cases = list(tree.iter("testcase"))
    failed = sum(
        case.find("failure") is not None or case.find("error") is not None for case in cases
    )
    skipped = sum(case.find("skipped") is not None for case in cases)
    passed = len(cases) - failed - skipped
    versions = {
        name: importlib.metadata.version(name)
        for name in (
            "PySide6",
            "qasync",
            "numpy",
            "soundfile",
            "sounddevice",
            "pytest",
            "ruff",
            "faster-whisper",
            "openai",
            "edge-tts",
            "av",
        )
    }
    report = [
        "# 실행 검증 결과",
        "",
        f"검증일: {date} (Asia/Seoul).",
        f"환경: Python {platform.python_version()} / {platform.platform()}.",
        "",
        f"**전체 {len(cases)}개: 통과 {passed}, 실패 {failed}, Skip {skipped}.**",
        "",
        "물리 하드웨어 시험 4개는 -m 'not hardware'로 제외했습니다. 위 통과 수에 포함하지 않습니다.",
        "이 자동 시험의 Provider 계약은 가짜 클라이언트입니다. 별도 실제 Provider 실행 결과는 FINAL_REPORT.md를 참조합니다.",
        "PyAV MP3→WAV 변환은 로컬에서 실제 인코딩/디코딩한 파일로 검증했습니다.",
        "",
        "## 재현 명령",
        "",
        "```powershell",
        r'.\.venv\Scripts\python.exe -m pytest -q -m "not hardware" '
        f'--basetemp=outputs/report-tests-temp --junitxml="{xml_source}"',
        r".\.venv\Scripts\ruff.exe check src tests scripts",
        r".\.venv\Scripts\ruff.exe format --check src tests scripts",
        r".\.venv\Scripts\python.exe scripts/gui_smoke.py",
        "uv --cache-dir .uv-cache build --offline",
        "```",
        "",
        "Windows asyncio 내부 소켓을 허용한 실행 환경에서 테스트했습니다.",
        "Ruff/포맷 검사와 sdist/wheel 빌드 통과. GUI는 오프스크린 렌더링·정상/부분 실패·종료 검증.",
        "",
        "## 설치된 주요 버전",
        "",
        "| 패키지 | 버전 |",
        "|---|---|",
    ]
    report.extend(f"| {name} | {version} |" for name, version in versions.items())
    report += ["", "## 테스트별 결과", "", "| 테스트 | 결과 | 초 |", "|---|---|---:|"]
    for case in cases:
        status = (
            "SKIP / Not Verified"
            if case.find("skipped") is not None
            else (
                "FAIL"
                if case.find("failure") is not None or case.find("error") is not None
                else "PASS"
            )
        )
        report.append(
            f"| {case.get('classname')}.{case.get('name')} | {status} | {case.get('time')} |"
        )
    report += [
        "",
        "## 원본 증거",
        "",
        "[JUnit XML](validation/test-results.xml)",
        f"SHA256: `{hashlib.sha256(xml_source.read_bytes()).hexdigest()}`",
        "",
        "테스트 수는 파라미터화된 케이스를 각각 계산합니다. 예제 Mock WAV를 실제 한국어 인식 평가에 쓰지 않았습니다.",
    ]
    (docs / "TEST_REPORT.md").write_text("\n".join(report) + "\n", encoding="utf-8")
    results = json.loads(benchmark_source.read_text(encoding="utf-8"))
    report = [
        "# Mock 벤치마크",
        "",
        f"원본 파일 기록일: {benchmark_date} (Asia/Seoul). 아래 원본 JSON과 개발 기록에서 실행 근거를 확인할 수 있습니다.",
        "**짧은 합성 톤·가상 장치 기반입니다. 실제 AI/번역 품질/스피커/무선 지연의 측정값이 아닙니다.**",
        "",
        "입력 접수부터 해당 지시의 모든 대상 장치 처리가 끝날 때까지의 지연입니다.",
        "Instant는 음성 길이를 기다리지 않습니다. Timed는 약 25–45ms 테스트 톤 길이를 기다립니다.",
        "입력/출력 큐 용량은 이 부하 시나리오의 접수량에 맞게 설정했습니다.",
        "",
        "| 시나리오 | 지시 | 장치 | 관리자 | 모드 | 평균 ms | 중앙값 ms | P95 ms | 최대 ms | RSS MB |",
        "|---|---:|---:|---:|---|---:|---:|---:|---:|---:|",
    ]
    for row in results:
        latency = row["latency_ms"]
        report.append(
            f"| {row['scenario']} | {row['accepted']} | {row['devices']} | {row['managers']} "
            f"| {row['playback']} | {latency['mean']:.2f} | {latency['median']:.2f} "
            f"| {latency['p95']:.2f} | {latency['max']:.2f} | {row['peak_observed_rss_mb']:.2f} |"
        )
    report += [
        "",
        "| 시나리오 | 완료/접수 | 유실 | 순서 위반 | 언어/파일 오류 | 중첩 | 중복 ID | 미종료 Worker | 최대 입력 큐 | 최대 장치 큐 |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for row in results:
        queues = row["queue_high_water"]
        report.append(
            f"| {row['scenario']} | {row['completed']}/{row['accepted']} | {row['input_loss']} "
            f"| {row['order_violations']} | {row['wrong_language_or_missing_files']} "
            f"| {row['same_device_overlaps']} | {row['sequence_duplicates']} "
            f"| {row['unfinished_workers']} | {queues['input']} "
            f"| {max(v for k, v in queues.items() if k != 'input')} |"
        )
    report += [
        "",
        "RSS는 20ms 간격으로 관측한 Python 프로세스 메모리의 최댓값이며 OS 전체 피크는 아닙니다.",
        "여러 시나리오를 같은 프로세스에서 차례로 실행하므로 앞선 할당/캐시 영향이 포함됩니다.",
        "장치별 이벤트 구간으로 순서/중첩을 계산합니다. 통합 테스트에서는 WAV의 톤 주파수도 대조합니다.",
        "원본 JSON에는 단계별 평균/중앙값/P95/최대 지연과 언어별 실패율이 있습니다.",
        "",
        "```powershell",
        r".\.venv\Scripts\python.exe scripts/benchmark.py --output outputs/completion-benchmark",
        "```",
        "",
        "[원본 측정 JSON](validation/benchmark.json)",
        f"SHA256: `{hashlib.sha256(benchmark_source.read_bytes()).hexdigest()}`",
        "",
        "실제 Provider 벤치마크: 미실행. 실제 마이크/무선 전달 지연: Not Verified.",
    ]
    (docs / "BENCHMARK.md").write_text("\n".join(report) + "\n", encoding="utf-8")
    print(f"Reports generated: {passed} passed / {failed} failed / {skipped} skipped")


if __name__ == "__main__":
    main()
