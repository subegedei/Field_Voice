"""Reproducible local glossary preparation. Never starts training or remote requests."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field


class Term(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    id: str = Field(min_length=1, max_length=64)
    term: str = Field(min_length=1, max_length=200)
    aliases: list[str] = Field(max_length=100)
    standard_term: str = Field(min_length=1, max_length=500)
    domain: str = Field(min_length=1, max_length=100)
    sub_category: str = Field(min_length=1, max_length=100)
    definition: str = Field(min_length=1, max_length=3000)
    labor_context: str = Field(max_length=5000)


def key(value: str) -> str:
    return re.sub(r"\s+", "", unicodedata.normalize("NFC", value)).casefold()


def load_terms(source: Path) -> tuple[dict, list[Term]]:
    if source.stat().st_size > 5_000_000:
        raise ValueError("Glossary exceeds 5 MB")
    data = json.loads(source.read_text(encoding="utf-8-sig"))
    if not 1 <= len(data["terms"]) <= 10_000:
        raise ValueError("Glossary requires 1..10000 terms")
    terms = [Term.model_validate(t) for t in data["terms"]]
    if len({t.id for t in terms}) != len(terms):
        raise ValueError("Duplicate term IDs")
    if data["metadata"]["total_count"] != len(terms):
        raise ValueError("Declared total_count differs from actual count")
    for term in terms:
        if any(not a.strip() for a in term.aliases):
            raise ValueError(f"Empty alias in {term.id}")
    return data["metadata"], terms


def surfaces(term: Term) -> set[str]:
    values = [term.term, *term.aliases, *re.split(r"[,/]", term.standard_term)]
    return {key(v) for v in values if v.strip()}


def grouped_splits(terms: list[Term]) -> tuple[dict[str, tuple[str, str]], dict[str, list[str]]]:
    """Connected components prevent shared surface/standard terms crossing splits."""
    parent = {t.id: t.id for t in terms}

    def find(item: str) -> str:
        while parent[item] != item:
            parent[item] = parent[parent[item]]
            item = parent[item]
        return item

    owners: dict[str, list[str]] = defaultdict(list)
    for term in terms:
        for surface in surfaces(term):
            owners[surface].append(term.id)
    for ids in owners.values():
        for other in ids[1:]:
            a, b = find(ids[0]), find(other)
            parent[max(a, b)] = min(a, b)
    result = {}
    for term in terms:
        group = find(term.id)
        bucket = int(hashlib.sha256(("fieldvoice-v1:" + group).encode()).hexdigest()[:8], 16) % 10
        result[term.id] = (
            group,
            "test" if bucket == 0 else "validation" if bucket == 1 else "train",
        )
    return result, {s: sorted(ids) for s, ids in sorted(owners.items()) if len(ids) > 1}


def dump_json(path: Path, value: object) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def dump_lines(path: Path, rows: list[dict]) -> None:
    path.write_text(
        "".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in rows),
        encoding="utf-8",
    )


def prepare(source: Path, policy_path: Path, output: Path) -> dict:
    metadata, terms = load_terms(source)
    policy = json.loads(policy_path.read_text(encoding="utf-8"))
    ids = {t.id for t in terms}
    if set(policy["notes"]) - ids or set(policy["references"]) - ids:
        raise ValueError("Policy refers to unknown IDs")
    groups, collisions = grouped_splits(terms)
    sha = hashlib.sha256(source.read_bytes()).hexdigest()
    records, candidates, recordings, references, review = [], [], [], [], []
    for term in sorted(terms, key=lambda t: t.id):
        group, split = groups[term.id]
        notes = list(policy["notes"].get(term.id, []))
        if "/" in term.term:
            notes.append("복수 표제: 개별 개념으로 분리 검토")
        if any(key(a) in collisions for a in [term.term, *term.aliases]):
            notes.append("공유 표면형/표준어 충돌: 문맥 확인 필요")
        if any(len(key(a)) <= 2 for a in term.aliases):
            notes.append("짧거나 일반적인 별칭: 부분문자열 치환 금지")
        reference = policy["references"].get(term.id)
        record = {
            **term.model_dump(),
            "source_sha256": sha,
            "source_kind": "user_authored_unverified_glossary",
            "group_id": group,
            "split": split,
            "issues": notes,
            "review_status": "lexical_mapping_checked" if reference else "needs_expert_review",
            "training_ready": False,
            "labor_context_training_allowed": False,
            "checked_mapping": reference,
        }
        records.append(record)
        # Original legal/employment assertions never become an answer target.
        candidates.append(
            {
                "id": term.id,
                "group_id": group,
                "split": split,
                "source_sha256": sha,
                "synthetic": True,
                "review_status": "needs_expert_review",
                "training_ready": False,
                "messages": [
                    {
                        "role": "system",
                        "content": (
                            "현장 용어의 사전적 의미를 설명한다. 법률 판단을 추가하지 않는다."
                        ),
                    },
                    {
                        "role": "user",
                        "content": f"{term.domain}에서 '{term.term}'의 사전적 의미는?",
                    },
                    {"role": "assistant", "content": term.standard_term + ": " + term.definition},
                ],
            }
        )
        recordings.append(
            {
                "id": term.id,
                "term_ids": [term.id],
                "group_id": group,
                "suggested_reading": term.term,
                "audio": None,
                "transcript": None,
                "speaker_id": None,
                "recording_session_id": None,
                "consent": False,
                "expert_reviewed": False,
                "origin": "human_recording_required",
                "split": None,
            }
        )
        if reference:
            references.append({"id": term.id, "term": term.term, **reference})
        review.append(
            {
                "id": term.id,
                "term": term.term,
                "standard_term": term.standard_term,
                "review_status": record["review_status"],
                "issues": " / ".join(notes),
                "group_id": group,
                "split": split,
                "labor_context": "학습 제외, 법률/노무 검토 전",
                "training_ready": False,
            }
        )
    output.mkdir(parents=True, exist_ok=True)
    dump_lines(output / "normalized.jsonl", records)
    dump_lines(output / "term_qa_candidates.jsonl", candidates)
    for split in ("train", "validation", "test"):
        dump_lines(
            output / f"{split}_candidates.jsonl", [c for c in candidates if c["split"] == split]
        )
    dump_lines(output / "asr_recording_template.jsonl", recordings)
    with (output / "review.csv").open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(review[0]))
        writer.writeheader()
        writer.writerows(review)
    runtime = {"version": 1, "source_sha256": sha, "auto_replace": False, "entries": references}
    dump_json(output / "runtime_reference.json", runtime)
    normalization = []
    for term in references:
        group, split = groups[term["id"]]
        normalization.append(
            {
                "id": term["id"],
                "group_id": group,
                "split": split,
                "source_sha256": sha,
                "sources": term["sources"],
                "task": "field_term_to_standard",
                "synthetic": True,
                "training_ready": False,
                "review_status": "needs_example_review",
                "messages": [
                    {"role": "system", "content": "현장 표현에 대응하는 표준 표현만 출력한다."},
                    {"role": "user", "content": term["term"]},
                    {"role": "assistant", "content": term["standard"]},
                ],
            }
        )
    dump_lines(output / "normalization_candidates.jsonl", normalization)
    summary = {
        "source_file": source.name,
        "source_sha256": sha,
        "policy_sha256": hashlib.sha256(policy_path.read_bytes()).hexdigest(),
        "source_metadata": metadata,
        "actual_count": len(terms),
        "alias_count": sum(len(t.aliases) for t in terms),
        "entries_with_issues": sum(bool(r["issues"]) for r in records),
        "domain_counts": dict(Counter(t.domain for t in terms)),
        "undeclared_domains": sorted({t.domain for t in terms} - set(metadata["domains"])),
        "shared_surfaces": collisions,
        "groups": len({group for group, _ in groups.values()}),
        "candidate_split_counts": dict(Counter(c["split"] for c in candidates)),
        "runtime_reference_count": len(references),
        "training_ready_count": 0,
        "audio_count": 0,
        "remote_requests": 0,
        "training_performed": False,
        "license": "User authored; no public redistribution license supplied",
        "expert_review": "not_completed",
        "split_purpose": "text_candidates_only",
    }
    dump_json(output / "summary.json", summary)
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source", type=Path, default=Path("data/glossary/raw/labor_inspector_field_glossary.json")
    )
    parser.add_argument("--policy", type=Path, default=Path("data/glossary/review_policy.json"))
    parser.add_argument("--output", type=Path, default=Path("data/glossary/prepared"))
    args = parser.parse_args()
    print(json.dumps(prepare(args.source, args.policy, args.output), ensure_ascii=False, indent=2))
