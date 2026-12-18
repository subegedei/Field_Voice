"""Validate explicitly supplied, local ASR recordings; never train or upload."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import soundfile as sf


def validate_manifest(manifest: Path, audio_root: Path) -> dict:
    if manifest.stat().st_size > 10_000_000:
        raise ValueError("Manifest exceeds 10 MB")
    rows = [
        json.loads(line)
        for line in manifest.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    if not 1 <= len(rows) <= 10000:
        raise ValueError("Manifest requires 1..10000 rows")
    issues = []
    seen_ids, owners = set(), {}
    root = audio_root.resolve()
    audio_count = 0
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("Manifest rows must be objects")
        row_id = row.get("id")
        errors = []
        if not isinstance(row_id, str):
            raise ValueError("Manifest IDs must be strings")
        if not row_id.strip() or row_id in seen_ids:
            errors.append("missing_or_duplicate_id")
        seen_ids.add(row_id)
        for field in ("audio", "transcript", "speaker_id", "recording_session_id", "group_id"):
            if not isinstance(row.get(field), str) or not row[field].strip():
                errors.append("missing_" + field)
        if row.get("consent") is not True:
            errors.append("recording_consent_not_confirmed")
        if row.get("expert_reviewed") is not True:
            errors.append("transcript_not_reviewed")
        if row.get("origin") != "human_recording":
            errors.append("not_human_recording")
        split = row.get("split")
        if split is not None and not isinstance(split, str):
            raise ValueError("Split must be a string or null")
        if split not in {"train", "validation", "test"}:
            errors.append("missing_or_invalid_split")
        # All examples of the same speaker/session/term family stay in one split.
        for field in ("speaker_id", "recording_session_id", "group_id"):
            if isinstance(row.get(field), str) and split in {"train", "validation", "test"}:
                identity = (field, row[field])
                if identity in owners and owners[identity] != split:
                    errors.append(field + "_split_leakage")
                owners[identity] = split
        if isinstance(row.get("audio"), str) and row["audio"]:
            path = (root / row["audio"]).resolve()
            if not path.is_relative_to(root):
                errors.append("audio_outside_root")
            elif not path.is_file():
                errors.append("audio_missing")
            elif path.stat().st_size > 2_000_000:
                errors.append("audio_file_too_large")
            else:
                try:
                    info = sf.info(path)
                    if not (
                        info.format == "WAV"
                        and info.subtype == "PCM_16"
                        and info.samplerate == 16000
                        and info.channels == 1
                        and 0.3 <= info.duration <= 30
                    ):
                        errors.append("require_16khz_mono_pcm16_wav_0.3_to_30_seconds")
                    else:
                        samples, _ = sf.read(path, dtype="float32")
                        if not np.isfinite(samples).all() or np.sqrt(np.mean(samples**2)) < 0.003:
                            errors.append("silent_or_invalid_audio")
                        digest = hashlib.sha256(path.read_bytes()).hexdigest()
                        identity = ("audio_hash", digest)
                        if identity in owners:
                            errors.append("duplicate_audio")
                        owners[identity] = split
                        audio_count += 1
                except (RuntimeError, OSError, ValueError):
                    errors.append("unreadable_audio")
        if errors:
            issues.append({"id": row_id, "errors": errors})
    counts = {s: sum(r.get("split") == s for r in rows) for s in ("train", "validation", "test")}
    return {
        "ready": not issues and all(counts.values()),
        "rows": len(rows),
        "audio_files_checked": audio_count,
        "split_counts": counts,
        "issues": issues,
        "training_performed": False,
        "remote_requests": 0,
        "readiness_scope": "format_and_metadata_only_not_training_quality",
        "not_verified": ["transcript matches audio", "consent authenticity", "corpus adequacy"],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--audio-root", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    report = validate_manifest(args.manifest, args.audio_root)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps({k: v for k, v in report.items() if k != "issues"}, ensure_ascii=False))
    raise SystemExit(0 if report["ready"] else 2)
