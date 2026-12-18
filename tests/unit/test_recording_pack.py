import json

import pytest

from fieldvoice.data_tools.recording_pack import create_pack


def test_reading_prompts_are_not_transcripts_and_existing_pack_is_preserved(tmp_path):
    source, policy, output = tmp_path / "raw.json", tmp_path / "policy.json", tmp_path / "pack"
    data = {
        "metadata": {"total_count": 1, "domains": ["건설업"]},
        "terms": [
            dict(
                id="T1",
                term="공구리",
                aliases=[],
                standard_term="콘크리트",
                domain="건설업",
                sub_category="자재",
                definition="시험용 정의",
                labor_context="학습 금지 내용",
            )
        ],
    }
    source.write_text(json.dumps(data), encoding="utf-8")
    policy.write_text('{"notes": {}, "references": {"T1": {}}}', encoding="utf-8")
    result = create_pack(source, policy, output)
    assert result["prompts"] == 3 and result["recorded_audio"] == 0
    rows = [
        json.loads(line)
        for line in (output / "recordings.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    assert len({r["id"] for r in rows}) == 3
    assert all(r["transcript"] is None and r["audio"] is None and not r["consent"] for r in rows)
    assert all(r["prompt_is_not_transcript"] for r in rows)
    assert "학습 금지 내용" not in (output / "prompts.jsonl").read_text(encoding="utf-8")
    with pytest.raises(FileExistsError):
        create_pack(source, policy, output)
