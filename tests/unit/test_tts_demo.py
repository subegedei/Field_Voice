import asyncio
import hashlib
import json
from types import SimpleNamespace

import pytest

from fieldvoice.audio.audio_converter import write_tone
from fieldvoice.core.exceptions import FieldVoiceError, TransientProviderError
from fieldvoice.diagnostics import readiness
from fieldvoice.tts.demo import PreparedTranslations, prepared_text, run_tts_demo


def test_prepared_fixture_origin_is_explicit():
    data, origin = prepared_text(None, None)
    assert origin == "fixture_unreviewed"
    assert set(data.translations) == {"vi", "th", "ne"}


def test_unknown_korean_is_never_silently_mock_translated():
    with pytest.raises(FieldVoiceError, match="does not translate"):
        prepared_text("새로운 임의의 작업 지시", None)


@pytest.mark.parametrize(
    "source,translations",
    [
        (" ", {"vi": "text"}),
        ("source", {"vi": " "}),
        ("source", {}),
        ("source", {"vi": "a" * 4001}),
    ],
)
def test_prepared_text_rejects_invalid_content(source, translations):
    with pytest.raises(ValueError):
        PreparedTranslations(source_text=source, translations=translations)


def test_user_supplied_translations_match_source(tmp_path):
    path = tmp_path / "prepared.json"
    path.write_text(
        json.dumps({"source_text": "지시", "translations": {"vi": "text"}}), encoding="utf-8"
    )
    data, origin = prepared_text("지시", path)
    assert origin == "user_supplied_not_independently_verified"
    assert data.translations == {"vi": "text"}
    with pytest.raises(FieldVoiceError, match="must match"):
        prepared_text("다른 지시", path)


@pytest.fixture
def fake_tts(monkeypatch):
    class Provider:
        failures = set()
        calls = []

        def __init__(self, voices, rates):
            self.voices = voices

        async def synthesize(self, text, language, destination):
            self.calls.append((text, language))
            if language in self.failures:
                raise TransientProviderError("Injected service failure")
            return await asyncio.to_thread(write_tone, destination, 440, 0.1)

    monkeypatch.setattr("fieldvoice.tts.demo.EdgeTTSProvider", Provider)
    return Provider


async def test_tts_export_records_provenance_format_and_hash(settings, tmp_path, fake_tts):
    settings.app.output_root = tmp_path
    report = await run_tts_demo(settings)
    assert report["automatic_translation_performed"] is False
    assert report["quality_review"] == "not_verified"
    assert report["physical_playback"] == "not_performed"
    from pathlib import Path

    session = Path(report["session_path"])
    for result in report["results"]:
        assert result["status"] == "COMPLETED"
        assert result["sample_rate"] == 16000 and result["channels"] == 1
        assert (
            result["sha256"] == hashlib.sha256((session / result["file"]).read_bytes()).hexdigest()
        )
    assert len(fake_tts.calls) == 3
    assert json.loads((session / "manifest.json").read_text(encoding="utf-8")) == report


async def test_tts_export_isolates_language_failure(settings, tmp_path, fake_tts):
    settings.app.output_root = tmp_path
    fake_tts.failures = {"th"}
    report = await run_tts_demo(settings)
    statuses = {r["language"]: r["status"] for r in report["results"]}
    assert statuses == {"vi": "COMPLETED", "th": "FAILED", "ne": "COMPLETED"}


async def test_repeated_tts_export_has_unique_sessions(settings, tmp_path, fake_tts):
    settings.app.output_root = tmp_path
    first = await run_tts_demo(settings)
    second = await run_tts_demo(settings)
    assert first["session_path"] != second["session_path"]


async def test_unconfigured_language_rejected_before_any_service_call(settings, tmp_path, fake_tts):
    settings.app.output_root = tmp_path / "should_not_exist"
    path = tmp_path / "prepared.json"
    path.write_text(
        json.dumps({"source_text": "지시", "translations": {"../bad": "text"}}), encoding="utf-8"
    )
    with pytest.raises(FieldVoiceError, match="unconfigured"):
        await run_tts_demo(settings, translations_path=path)
    assert not fake_tts.calls and not settings.app.output_root.exists()


def test_doctor_reports_missing_configuration_without_secrets(settings, monkeypatch):
    settings.app.mode = "software_demo"
    settings.stt.local_files_only = False
    monkeypatch.setattr("fieldvoice.diagnostics.importlib.util.find_spec", lambda _: object())
    monkeypatch.setattr(
        "fieldvoice.diagnostics.Environment",
        lambda: SimpleNamespace(openai_api_key="", translation_model=""),
    )
    result = readiness(settings)
    assert not result["ready_for_attempt"]
    assert len(result["problems"]) == 2
    assert readiness(settings, tts_only=True)["ready_for_attempt"]
    monkeypatch.setattr(
        "fieldvoice.diagnostics.Environment",
        lambda: SimpleNamespace(
            openai_api_key="SECRET_DO_NOT_PRINT", translation_model="private-model"
        ),
    )
    result = readiness(settings)
    assert result["ready_for_attempt"]
    assert "SECRET_DO_NOT_PRINT" not in json.dumps(result)
    assert "private-model" not in json.dumps(result)


def test_doctor_missing_package_is_actionable(settings, monkeypatch):
    monkeypatch.setattr(
        "fieldvoice.diagnostics.importlib.util.find_spec",
        lambda name: None if name == "edge_tts" else object(),
    )
    result = readiness(settings, tts_only=True)
    assert result["missing_packages"] == ["edge_tts"]
    assert not result["ready_for_attempt"]
