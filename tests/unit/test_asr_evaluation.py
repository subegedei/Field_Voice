import hashlib
import json
import sys

import pytest

from fieldvoice.data_tools.evaluate_asr import distance, evaluate, main
from fieldvoice.data_tools.glossary import dump_lines


def row(**changes):
    return dict(
        id="example",
        reference="공구리 3루베를 옮기지 마세요.",
        baseline="공구리 4루베를 옮기세요.",
        candidate="공구리 3루베를 옮기지 마세요.",
        expected_terms=["공구리", "루베"],
        origin="synthetic_fixture",
        **changes,
    )


@pytest.mark.parametrize(
    "reference,prediction,expected",
    [
        ("", "abc", 3),
        ("abc", "", 3),
        ("abc", "abc", 0),
        ("kitten", "sitting", 3),
        (["a", "b"], ["a", "c", "b"], 1),
    ],
)
def test_known_levenshtein(reference, prediction, expected):
    assert distance(reference, prediction) == expected
    assert distance(prediction, reference) == expected


def test_scores_micro_average_and_never_exposes_text(tmp_path):
    source = tmp_path / "input.jsonl"
    rows = [
        row(),
        dict(
            id="second",
            reference="가 나",
            baseline="가 나 다 라 마",
            candidate="가 나",
            origin="synthetic_fixture",
        ),
    ]
    dump_lines(source, rows)
    report = evaluate(source)
    assert report["results"]["candidate"]["cer"] == 0
    baseline = report["results"]["baseline"]
    assert baseline["cer"] == baseline["char_errors"] / baseline["reference_chars"]
    assert baseline["number_sequence_mismatches"] == 1
    assert report["results"]["candidate"]["term_surface_recall"] == 1
    assert report["candidate_minus_baseline"]["cer"] < 0
    serialized = json.dumps(report, ensure_ascii=False)
    assert rows[0]["reference"] not in serialized
    assert "공구리" not in serialized
    assert report["evidence_origins"] == ["synthetic_fixture"]


def test_nfc_whitespace_empty_prediction_and_unbounded_error_rate(tmp_path):
    source = tmp_path / "input.jsonl"
    dump_lines(
        source,
        [
            dict(
                id="a",
                reference="가",
                baseline="가나다라",
                candidate="",
                origin="synthetic_fixture",
            )
        ],
    )
    report = evaluate(source)
    assert report["results"]["baseline"]["cer"] == 3
    assert report["results"]["candidate"]["cer"] == 1
    dump_lines(
        source,
        [
            dict(
                id="a",
                reference="가 나",
                baseline="가\t나",
                candidate="가나",
                origin="synthetic_fixture",
            )
        ],
    )
    report = evaluate(source)
    assert report["results"]["baseline"]["cer"] == 0
    assert report["results"]["candidate"]["wer_whitespace"] > 0


@pytest.mark.parametrize("mutation", ["duplicate", "missing", "empty", "substring", "origin"])
def test_incomplete_or_misleading_inputs_rejected(tmp_path, mutation):
    source = tmp_path / "input.jsonl"
    data = row()
    rows = [data]
    if mutation == "duplicate":
        rows.append(data)
    elif mutation == "missing":
        del data["candidate"]
    elif mutation == "empty":
        data["reference"] = "  "
    elif mutation == "substring":
        data.update(reference="기스톤", expected_terms=["기스"])
    else:
        data["origin"] = "model_quality_verified"
    dump_lines(source, rows)
    with pytest.raises(ValueError):
        evaluate(source)


def test_work_and_file_size_budgets(tmp_path):
    source = tmp_path / "input.jsonl"
    dump_lines(
        source,
        [
            dict(
                id=str(i),
                reference="가" * 512,
                baseline="나" * 512,
                candidate="다" * 512,
                origin="synthetic_fixture",
            )
            for i in range(10)
        ],
    )
    with pytest.raises(ValueError, match="work budget"):
        evaluate(source)
    source.write_bytes(b"x" * 2_000_001)
    with pytest.raises(ValueError, match="2 MB"):
        evaluate(source)


def test_cli_refuses_input_overwrite_and_existing_report(tmp_path, monkeypatch, capsys):
    source, report = tmp_path / "input.jsonl", tmp_path / "report.json"
    dump_lines(source, [row()])
    original = source.read_bytes()
    monkeypatch.setattr(sys, "argv", ["evaluate", str(source), "--report", str(source)])
    with pytest.raises(SystemExit) as error:
        main()
    assert error.value.code == 2 and source.read_bytes() == original
    monkeypatch.setattr(sys, "argv", ["evaluate", str(source), "--report", str(report)])
    main()
    assert json.loads(report.read_text())["raw_text_included"] is False
    with pytest.raises(SystemExit) as error:
        main()
    assert error.value.code == 2
    assert "공구리" not in capsys.readouterr().err


@pytest.mark.parametrize(
    "mutation", ["none", "missing", "extra", "reference", "terms", "origin", "hash"]
)
def test_locked_manifest_detects_omissions_and_changed_gold(tmp_path, mutation):
    source, manifest = tmp_path / "results.jsonl", tmp_path / "gold.jsonl"
    rows = [row()]
    gold = [{k: v for k, v in rows[0].items() if k not in {"baseline", "candidate"}}]
    dump_lines(manifest, gold)
    digest = hashlib.sha256(manifest.read_bytes()).hexdigest()
    if mutation == "missing":
        rows[0]["id"] = "wrong"
    elif mutation == "extra":
        rows.append({**row(), "id": "extra"})
    elif mutation == "reference":
        rows[0]["reference"] += " 다시"
    elif mutation == "terms":
        rows[0]["expected_terms"] = []
    elif mutation == "origin":
        rows[0]["origin"] = "human_provided"
    elif mutation == "hash":
        digest = "0" * 64
    dump_lines(source, rows)
    if mutation == "none":
        result = evaluate(source, manifest, digest)
        assert result["evaluation_coverage_verified"] is True
        assert result["reference_manifest_sha256"] == digest
    else:
        with pytest.raises(ValueError):
            evaluate(source, manifest, digest)


def test_manifest_and_pin_must_be_supplied_together(tmp_path):
    source = tmp_path / "results.jsonl"
    dump_lines(source, [row()])
    with pytest.raises(ValueError, match="together"):
        evaluate(source, manifest_sha256="0" * 64)
