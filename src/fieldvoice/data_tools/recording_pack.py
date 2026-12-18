"""Generate reading prompts and blank metadata; never record or transcribe audio."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path

from fieldvoice.data_tools.glossary import dump_json, dump_lines, grouped_splits, load_terms


def create_pack(source: Path, policy_path: Path, output: Path) -> dict:
    _, terms = load_terms(source)
    if len(terms) > 1000:
        raise ValueError("Recording pack limited to 1000 terms")
    policy = json.loads(policy_path.read_text(encoding="utf-8"))
    groups, _ = grouped_splits(terms)
    prompts, manifest = [], []
    for term in sorted(terms, key=lambda t: t.id):
        readings = [f"오늘 확인할 현장 표현은 '{term.term}'입니다."]
        if term.id in policy["references"]:
            readings += [
                f"'{term.term}'라는 말을 다시 확인해 주세요.",
                f"'{term.term}'라는 말을 듣지 못했습니다.",
            ]
        for index, reading in enumerate(readings, 1):
            item_id = f"{term.id}_{index:02d}"
            prompts.append(
                {
                    "id": item_id,
                    "term_id": term.id,
                    "domain": term.domain,
                    "reading_prompt": reading,
                    "synthetic_prompt": True,
                    "expert_review_required": True,
                    "term_note": " / ".join(policy["notes"].get(term.id, [])),
                }
            )
            manifest.append(
                {
                    "id": item_id,
                    "term_ids": [term.id],
                    "group_id": groups[term.id][0],
                    "suggested_reading": reading,
                    "prompt_is_not_transcript": True,
                    "synthetic_prompt": True,
                    "audio": None,
                    "transcript": None,
                    "speaker_id": None,
                    "recording_session_id": None,
                    "split": None,
                    "consent": False,
                    "expert_reviewed": False,
                    "origin": "human_recording_required",
                    "dialect": None,
                    "noise_condition": None,
                    "microphone": None,
                }
            )
    output.mkdir(parents=True, exist_ok=False)
    dump_lines(output / "prompts.jsonl", prompts)
    dump_lines(output / "recordings.jsonl", manifest)
    with (output / "reading_sheet.csv").open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(prompts[0]))
        writer.writeheader()
        writer.writerows(prompts)
    summary = {
        "terms": len(terms),
        "prompts": len(prompts),
        "recorded_audio": 0,
        "source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
        "training_ready": False,
        "synthetic_prompts": True,
        "recording_performed": False,
        "remote_requests": 0,
    }
    dump_json(output / "summary.json", summary)
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source", type=Path, default=Path("data/glossary/raw/labor_inspector_field_glossary.json")
    )
    parser.add_argument("--policy", type=Path, default=Path("data/glossary/review_policy.json"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(create_pack(args.source, args.policy, args.output), ensure_ascii=False))
