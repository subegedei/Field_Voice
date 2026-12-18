"""Bounded, offline comparison of supplied ASR text. Never runs a model."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import unicodedata
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class Comparison(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    id: str = Field(pattern=r"^[A-Za-z0-9_-]{1,64}$")
    reference: str = Field(min_length=1, max_length=512)
    baseline: str = Field(max_length=512)
    candidate: str = Field(max_length=512)
    expected_terms: list[str] = Field(default_factory=list, max_length=20)
    origin: Literal["synthetic_fixture", "human_provided"]

    @model_validator(mode="after")
    def meaningful(self) -> Comparison:
        if not self.reference.strip():
            raise ValueError("Reference cannot be whitespace")
        if len({nfc(t) for t in self.expected_terms}) != len(self.expected_terms):
            raise ValueError("Duplicate expected terms")
        if any(not t.strip() or len(t) > 64 for t in self.expected_terms):
            raise ValueError("Invalid expected term")
        for term in self.expected_terms:
            if not term_count(self.reference, term):
                raise ValueError("Expected term must occur literally in reference")
        return self


def nfc(text: str) -> str:
    return unicodedata.normalize("NFC", text)


def term_count(text: str, term: str) -> int:
    pattern = (
        r"(?<![가-힣A-Za-z])" + re.escape(nfc(term)) + r"(?=$|[\s\d.,!?;:'\"()\[\]]|"
        r"(?:은|는|이|가|을|를|의|에|에서|으로|로|와|과|도|만)(?=$|[\s.,!?]))"
    )
    return len(re.findall(pattern, nfc(text)))


def distance(reference: list | str, prediction: list | str) -> int:
    """Levenshtein total with linear memory. Callers enforce a total work budget."""
    if len(reference) < len(prediction):
        reference, prediction = prediction, reference
    previous = list(range(len(prediction) + 1))
    for i, a in enumerate(reference, 1):
        current = [i]
        for j, b in enumerate(prediction, 1):
            current.append(min(current[-1] + 1, previous[j] + 1, previous[j - 1] + (a != b)))
        previous = current
    return previous[-1]


def tokens(text: str) -> tuple[str, list[str]]:
    normalized = nfc(text)
    return re.sub(r"\s", "", normalized), normalized.split()


def verify_manifest(rows: list[Comparison], path: Path, pinned_sha256: str) -> str:
    if path.stat().st_size > 2_000_000:
        raise ValueError("Reference manifest exceeds 2 MB")
    raw = path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if not re.fullmatch(r"[0-9a-f]{64}", pinned_sha256) or digest != pinned_sha256:
        raise ValueError("Reference manifest hash mismatch")
    lines = [line for line in raw.decode("utf-8-sig").splitlines() if line.strip()]
    if not 1 <= len(lines) <= 1000:
        raise ValueError("Reference manifest requires 1..1000 rows")
    gold = {}
    try:
        for line in lines:
            value = json.loads(line)
            if not isinstance(value, dict) or set(value) - {
                "id",
                "reference",
                "expected_terms",
                "origin",
            }:
                raise ValueError("Invalid manifest fields")
            item = Comparison.model_validate({**value, "baseline": "", "candidate": ""})
            if item.id in gold:
                raise ValueError("Duplicate manifest IDs")
            gold[item.id] = item
    except ValueError:
        raise ValueError("Invalid reference manifest schema") from None
    if set(gold) != {row.id for row in rows}:
        raise ValueError("Missing or extra evaluation IDs")
    for row in rows:
        item = gold[row.id]
        if (row.reference, row.expected_terms, row.origin) != (
            item.reference,
            item.expected_terms,
            item.origin,
        ):
            raise ValueError("Reference, terms or origin differ from locked manifest")
    return digest


def evaluate(
    source: Path, reference_manifest: Path | None = None, manifest_sha256: str | None = None
) -> dict:
    if source.stat().st_size > 2_000_000:
        raise ValueError("Comparison file exceeds 2 MB")
    raw = source.read_bytes()
    lines = [line for line in raw.decode("utf-8-sig").splitlines() if line.strip()]
    if not 1 <= len(lines) <= 1000:
        raise ValueError("Comparison requires 1..1000 rows")
    # Do not propagate validation messages containing private input values.
    try:
        rows = [Comparison.model_validate_json(line) for line in lines]
    except ValueError:
        raise ValueError(
            "Invalid comparison row/schema; check required fields and term spans"
        ) from None
    if len({row.id for row in rows}) != len(rows):
        raise ValueError("Duplicate comparison IDs")
    if (reference_manifest is None) != (manifest_sha256 is None):
        raise ValueError("Reference manifest and pinned SHA256 must be supplied together")
    manifest_digest = (
        verify_manifest(rows, reference_manifest, manifest_sha256)
        if reference_manifest is not None and manifest_sha256 is not None
        else None
    )
    work = 0
    for row in rows:
        chars, words = tokens(row.reference)
        for value in (row.baseline, row.candidate):
            pc, pw = tokens(value)
            work += len(chars) * len(pc) + len(words) * len(pw)
    if work > 5_000_000:
        raise ValueError("Edit distance work budget exceeds 5000000 cells; split the input")
    totals = {
        model: dict(
            char_errors=0,
            reference_chars=0,
            word_errors=0,
            reference_words=0,
            exact_rows=0,
            number_sequence_mismatches=0,
            matched_term_occurrences=0,
            expected_term_occurrences=0,
        )
        for model in ("baseline", "candidate")
    }
    per_row = []
    for index, row in enumerate(rows, 1):
        rc, rw = tokens(row.reference)
        detail = {"row_number": index}
        for model in totals:
            value = getattr(row, model)
            pc, pw = tokens(value)
            errors = dict(
                char_errors=distance(rc, pc),
                reference_chars=len(rc),
                word_errors=distance(rw, pw),
                reference_words=len(rw),
                exact_rows=int(nfc(row.reference) == nfc(value)),
                number_sequence_mismatches=int(
                    re.findall(r"\d+(?:[.,]\d+)*", row.reference)
                    != re.findall(r"\d+(?:[.,]\d+)*", value)
                ),
                matched_term_occurrences=sum(
                    min(term_count(row.reference, t), term_count(value, t))
                    for t in row.expected_terms
                ),
                expected_term_occurrences=sum(
                    term_count(row.reference, t) for t in row.expected_terms
                ),
            )
            for key, count in errors.items():
                totals[model][key] += count
            detail[model] = errors
        per_row.append(detail)
    for result in totals.values():
        result["cer"] = result["char_errors"] / result["reference_chars"]
        result["wer_whitespace"] = result["word_errors"] / result["reference_words"]
        result["term_surface_recall"] = (
            result["matched_term_occurrences"] / result["expected_term_occurrences"]
            if result["expected_term_occurrences"]
            else None
        )
    return {
        "schema_version": 1,
        "rows": len(rows),
        "source_sha256": hashlib.sha256(raw).hexdigest(),
        "reference_manifest_sha256": manifest_digest,
        "evaluation_coverage_verified": manifest_digest is not None,
        "evidence_origins": sorted({row.origin for row in rows}),
        "model_execution_performed": False,
        "training_performed": False,
        "remote_requests": 0,
        "raw_text_included": False,
        "edit_distance_cells": work,
        "normalization": (
            "NFC; CER excludes whitespace; WER splits whitespace; case/punctuation kept"
        ),
        "results": totals,
        "candidate_minus_baseline": {
            metric: totals["candidate"][metric] - totals["baseline"][metric]
            for metric in ("cer", "wer_whitespace", "number_sequence_mismatches")
        },
        "per_row": per_row,
        "not_verified": [
            "model identity",
            "reference accuracy",
            "term meaning and synonyms",
            "spoken number equivalence",
            "negation/direction/units semantics",
            "field safety",
            "statistical significance",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--manifest", type=Path)
    parser.add_argument("--manifest-sha256")
    args = parser.parse_args()
    try:
        if args.source.resolve() == args.report.resolve():
            raise ValueError("Report cannot overwrite input")
        if args.manifest and args.manifest.resolve() == args.report.resolve():
            raise ValueError("Report cannot overwrite reference manifest")
        report = evaluate(args.source, args.manifest, args.manifest_sha256)
        args.report.parent.mkdir(parents=True, exist_ok=True)
        with args.report.open("x", encoding="utf-8") as handle:
            handle.write(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    except (ValueError, OSError):
        parser.exit(2, "Evaluation failed: check input schema, limits and a new report path.\n")
    print(
        json.dumps(
            {"rows": report["rows"], "model_execution_performed": False, "raw_text_included": False}
        )
    )


if __name__ == "__main__":
    main()
