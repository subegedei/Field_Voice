"""Compare local targeted155 CPU and CUDA STT using a hash-pinned WAV manifest."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

import ctranslate2
import faster_whisper
import numpy as np
from faster_whisper import WhisperModel

from fieldvoice.core.settings import STTConfig
from fieldvoice.data_tools.evaluate_asr import distance
from fieldvoice.stt.whisper_provider import WhisperProvider
from fieldvoice.translation.terminology import Terminology

MODEL_SHA256 = "7a07ad0c2ae31160c5943eea99de16d44e2016c3b90dae8b54393d881a8e1bbf"
BACKENDS = {
    "cpu": ("cpu", "int8"),
    "cuda": ("cuda", "default"),
    "cuda-int8-fp16": ("cuda", "int8_float16"),
}


def sha256(path):
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def normalize(text):
    return "".join(char for char in text.casefold() if char.isalnum())


def inputs(manifest):
    root = manifest.resolve().parent
    rows = json.loads(manifest.read_text(encoding="utf-8"))
    if not 1 <= len(rows) <= 64 or len({row["id"] for row in rows}) != len(rows):
        raise ValueError("Expected 1 to 64 unique evaluation IDs")
    for row in rows:
        wav = (root / row["file"]).resolve()
        if not wav.is_relative_to(root) or wav.suffix.lower() != ".wav":
            raise ValueError(f"Invalid WAV path for {row['id']}")
        if sha256(wav) != row["sha256"] or not normalize(row["reference"]):
            raise ValueError(f"WAV hash or reference mismatch for {row['id']}")
        row["wav"] = wav
    return rows


def gpu_info(index):
    query = "index,name,uuid,driver_version,memory.total"
    values = subprocess.check_output(
        ["nvidia-smi", "-i", str(index), f"--query-gpu={query}", "--format=csv,noheader,nounits"],
        text=True,
        timeout=5,
    )
    gpu_index, name, uuid, driver, total = next(
        csv.reader(values.splitlines(), skipinitialspace=True)
    )
    return dict(index=int(gpu_index), name=name, uuid=uuid, driver=driver, total_mib=int(total))


def sample_vram(process, samples, ready):
    assert process.stdout is not None
    for line in process.stdout:
        value = line.strip()
        if value.isdecimal():
            samples.append(int(value))
            ready.set()


def stats(values):
    return dict(
        count=len(values),
        median_s=float(np.median(values)),
        p95_s=float(np.percentile(values, 95)),
    )


def measure(args, rows):
    device, compute = BACKENDS[args.worker]
    provider = WhisperProvider(
        STTConfig(model=str(args.model), device=device, local_files_only=True, vad=True),
        Terminology().stt_hint(),
    )
    start = time.perf_counter()
    provider.model = WhisperModel(
        str(args.model), device=device, compute_type=compute, local_files_only=True
    )
    model_load_s = time.perf_counter() - start
    if provider.model.model.device != device:
        raise RuntimeError(f"Expected {device}, got {provider.model.model.device}")

    def transcribe(row):
        start = time.perf_counter()
        text = provider._transcribe(row["wav"])
        if not text:
            raise RuntimeError(f"Empty transcription for {row['id']}")
        return text, time.perf_counter() - start

    cold_text, first_s = transcribe(rows[0])
    results = []
    for row in rows:
        results.append(dict(id=row["id"], set=row["set"], reference=row["reference"], runs=[]))
    for _ in range(args.rounds):
        for row, result in zip(rows, results, strict=True):
            text, seconds = transcribe(row)
            result["runs"].append(dict(text=text, seconds=seconds))

    return {
        "device": device,
        "compute_type": provider.model.model.compute_type,
        "model_load_s": model_load_s,
        "first": dict(id=rows[0]["id"], text=cold_text, seconds=first_s),
        "warm_same_clip": stats([run["seconds"] for run in results[0]["runs"]]),
        "warm_all": stats([run["seconds"] for row in results for run in row["runs"]]),
        "rows": results,
    }, provider


def worker(args):
    rows = inputs(args.manifest)
    samples = []
    ready = threading.Event()
    command = [
        "nvidia-smi",
        "-i",
        str(args.gpu_index),
        "--query-gpu=memory.used",
        "--format=csv,noheader,nounits",
        "--loop-ms=100",
    ]
    with subprocess.Popen(command, stdout=subprocess.PIPE, text=True, encoding="ascii") as sampler:
        reader = threading.Thread(target=sample_vram, args=(sampler, samples, ready), daemon=True)
        reader.start()
        try:
            if not ready.wait(5):
                raise RuntimeError("No VRAM samples received from nvidia-smi")
            time.sleep(0.5)
            baseline = tuple(samples)
            result, provider = measure(args, rows)
            time.sleep(0.2)
            active = tuple(samples[len(baseline) :])
            if not active or sampler.poll() is not None:
                raise RuntimeError("VRAM sampling stopped during benchmark")
            result["vram"] = dict(
                baseline_mib=float(np.median(baseline)),
                peak_mib=max(active),
                peak_above_baseline_mib=max(active) - float(np.median(baseline)),
                baseline_samples=len(baseline),
                active_samples=len(active),
            )
            del provider
        finally:
            if sampler.poll() is None:
                sampler.terminate()
            sampler.wait(timeout=5)
            reader.join(timeout=5)
    with args.output.open("x", encoding="utf-8") as target:
        json.dump(result, target, ensure_ascii=False, indent=2)


def summarize(report):
    cpu = report["backends"]["cpu"]
    for backend in report["backends"].values():
        changes = []
        totals = {}
        unstable_ids = []
        for expected, actual in zip(cpu["rows"], backend["rows"], strict=True):
            assert expected["id"] == actual["id"]
            ref = normalize(actual["reference"])
            cpu_text = expected["runs"][0]["text"]
            actual_text = actual["runs"][0]["text"]
            subtotal = totals.setdefault(actual["set"], {"chars": 0, "edits": 0})
            subtotal["chars"] += len(ref)
            subtotal["edits"] += distance(ref, normalize(actual_text))
            if cpu_text != actual_text:
                changes.append(
                    dict(
                        id=actual["id"],
                        normalized_equal=(normalize(cpu_text) == normalize(actual_text)),
                        cpu=cpu_text,
                        actual=actual_text,
                    )
                )
            if len({run["text"] for run in actual["runs"]}) > 1:
                unstable_ids.append(actual["id"])
        backend["cer_by_set"] = totals
        backend["differences_from_cpu"] = changes
        backend["unstable_repeat_ids"] = unstable_ids
        backend["first_matches_warm"] = (
            backend["first"]["text"] == backend["rows"][0]["runs"][0]["text"]
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--rounds", type=int, choices=range(1, 6), default=3)
    parser.add_argument("--gpu-index", type=int, default=0)
    parser.add_argument("--cuda-dll-dir", type=Path)
    parser.add_argument("--include-cuda-int8-fp16", action="store_true")
    parser.add_argument("--worker", choices=BACKENDS, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.worker:
        worker(args)
        return

    if sha256(args.model / "model.bin") != MODEL_SHA256:
        parser.error("model.bin SHA-256 does not match targeted155")
    inputs(args.manifest)
    gpu = gpu_info(args.gpu_index)
    env = os.environ.copy()
    env["CUDA_VISIBLE_DEVICES"] = gpu["uuid"]
    if args.cuda_dll_dir is not None:
        for dll in ("cublas64_12.dll", "cudnn64_9.dll"):
            if not (args.cuda_dll_dir / dll).is_file():
                parser.error(f"Missing {dll} in --cuda-dll-dir")
        env["PATH"] = str(args.cuda_dll_dir.resolve()) + os.pathsep + env["PATH"]

    args.output.mkdir(parents=True, exist_ok=False)
    report = dict(
        gpu=gpu,
        python=sys.version.split()[0],
        ctranslate2=ctranslate2.__version__,
        faster_whisper=faster_whisper.__version__,
        rounds=args.rounds,
        model_sha256=MODEL_SHA256,
        manifest_sha256=sha256(args.manifest),
        backends={},
    )
    backends = ("cpu", "cuda", "cuda-int8-fp16") if args.include_cuda_int8_fp16 else ("cpu", "cuda")
    for backend in backends:
        print(f"Measuring {backend} in a fresh process", flush=True)
        result_path = args.output / f"{backend}.json"
        subprocess.run(
            [
                sys.executable,
                __file__,
                "--worker",
                backend,
                "--model",
                str(args.model),
                "--manifest",
                str(args.manifest),
                "--output",
                str(result_path),
                "--gpu-index",
                str(args.gpu_index),
                "--rounds",
                str(args.rounds),
            ],
            env=env,
            check=True,
            timeout=900,
        )
        report["backends"][backend] = json.loads(result_path.read_text(encoding="utf-8"))
    summarize(report)
    with (args.output / "comparison.json").open("x", encoding="utf-8") as target:
        json.dump(report, target, ensure_ascii=False, indent=2)
    print(args.output / "comparison.json")


if __name__ == "__main__":
    main()
