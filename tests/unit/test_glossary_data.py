import json

import numpy as np
import pytest
import soundfile as sf

from fieldvoice.data_tools.asr_manifest import validate_manifest
from fieldvoice.data_tools.glossary import dump_lines, grouped_splits, load_terms, prepare
from fieldvoice.translation.terminology import Terminology


def mini_source(tmp_path):
    terms = [
        dict(
            id=f"T{i}",
            term=f"용어{i}",
            aliases=["공유별칭"] if i < 2 else [],
            standard_term=f"표준{i}",
            domain="건설업",
            sub_category="재료",
            definition="시험용 설명",
            labor_context="절대학습금지 법률문맥",
        )
        for i in range(12)
    ]
    source, policy = tmp_path / "source.json", tmp_path / "policy.json"
    source.write_text(
        json.dumps({"metadata": {"total_count": 12, "domains": ["건설업"]}, "terms": terms}),
        encoding="utf-8",
    )
    policy.write_text('{"notes": {}, "references": {}}', encoding="utf-8")
    return source, policy


def test_reproducible_export_and_no_legal_training_target(tmp_path):
    source, policy = mini_source(tmp_path)
    first, second = tmp_path / "one", tmp_path / "two"
    report = prepare(source, policy, first)
    prepare(source, policy, second)
    assert report["actual_count"] == 12
    assert report["training_ready_count"] == report["audio_count"] == 0
    for path in first.iterdir():
        assert path.read_bytes() == (second / path.name).read_bytes()
    candidates = (first / "term_qa_candidates.jsonl").read_text(encoding="utf-8")
    assert "절대학습금지" not in candidates
    assert all(not json.loads(line)["training_ready"] for line in candidates.splitlines())
    _, terms = load_terms(source)
    groups, _ = grouped_splits(terms)
    assert groups["T0"] == groups["T1"]
    assert grouped_splits(list(reversed(terms)))[0] == groups


def test_duplicate_id_and_count_mismatch_rejected(tmp_path):
    source, _ = mini_source(tmp_path)
    data = json.loads(source.read_text())
    data["terms"][1]["id"] = data["terms"][0]["id"]
    source.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="Duplicate"):
        load_terms(source)
    data["terms"][1]["id"] = "other"
    data["metadata"]["total_count"] = 13
    source.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="total_count"):
        load_terms(source)


@pytest.mark.parametrize("text", ["공구리를 3개 옮기지 마세요.", "6루베와 3헤베를 확인하세요."])
def test_reference_preserves_original_numbers_and_negation(text):
    glossary = Terminology()
    assert glossary.correct(text) == (text, [])
    reference = glossary.for_text(text)
    assert reference
    assert "labor_context" not in json.dumps(reference)
    assert len(glossary.stt_hint()) <= 500


@pytest.mark.parametrize(
    "text", ["TBM 가동", "한 개를 옮기세요", "호이스트 정지", "공구리회사", "기스톤"]
)
def test_ambiguous_aliases_and_substrings_not_injected(text):
    glossary = Terminology()
    assert glossary.correct(text) == (text, [])
    assert not any(t["term"] in glossary.for_text(text) for t in glossary.references)


def test_asr_template_reports_missing_audio_not_ready(tmp_path):
    source, policy = mini_source(tmp_path)
    prepare(source, policy, tmp_path / "prepared")
    report = validate_manifest(tmp_path / "prepared/asr_recording_template.jsonl", tmp_path)
    assert report["ready"] is False
    assert report["audio_files_checked"] == 0
    assert all("missing_audio" in row["errors"] for row in report["issues"])


def test_asr_validation_detects_split_leakage_duplicate_and_escape(tmp_path):
    rows = []
    for i, split in enumerate(("train", "validation", "test")):
        samples = 0.1 * np.sin(2 * np.pi * (300 + i * 100) * np.arange(16000) / 16000)
        sf.write(tmp_path / f"{i}.wav", samples, 16000, subtype="PCM_16")
        rows.append(
            dict(
                id=str(i),
                audio=f"{i}.wav",
                transcript="시험 문장",
                speaker_id=f"speaker{i}",
                recording_session_id=f"session{i}",
                group_id=f"group{i}",
                split=split,
                consent=True,
                expert_reviewed=True,
                origin="human_recording",
            )
        )
    manifest = tmp_path / "manifest.jsonl"
    dump_lines(manifest, rows)
    assert validate_manifest(manifest, tmp_path)["ready"] is True
    rows[1].update(speaker_id="speaker0", audio="0.wav")
    rows[2]["audio"] = "../outside.wav"
    dump_lines(manifest, rows)
    report = validate_manifest(manifest, tmp_path)
    errors = {e for row in report["issues"] for e in row["errors"]}
    assert not report["ready"]
    assert {"speaker_id_split_leakage", "duplicate_audio", "audio_outside_root"} <= errors
