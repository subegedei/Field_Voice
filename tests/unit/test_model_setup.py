import hashlib
import json
import sys
from types import SimpleNamespace

import pytest

from fieldvoice.core.exceptions import PermanentProviderError
from fieldvoice.core.settings import STTConfig
from fieldvoice.diagnostics import readiness
from fieldvoice.stt.model_setup import (
    MODEL_FOLDER,
    MODEL_REVISION,
    export_feature_extractor,
    prepare_model,
    sha256,
)
from fieldvoice.stt.whisper_provider import WhisperProvider


def write_processor(path, **overrides):
    feature = {
        "feature_extractor_type": "WhisperFeatureExtractor",
        "sampling_rate": 16000,
        "feature_size": 80,
        **overrides,
    }
    (path / "processor_config.json").write_text(
        json.dumps({"feature_extractor": feature}), encoding="utf-8"
    )
    return feature


def test_nested_processor_export_preserves_source_features(tmp_path):
    feature = write_processor(tmp_path)
    exported = export_feature_extractor(tmp_path)
    assert json.loads(exported.read_text()) == feature
    assert "feature_extractor" in json.loads((tmp_path / "processor_config.json").read_text())


@pytest.mark.parametrize(
    "overrides",
    [{"sampling_rate": 44100}, {"feature_size": 128}, {"feature_extractor_type": "Unknown"}],
)
def test_processor_validation_rejects_incompatible_dimensions(tmp_path, overrides):
    write_processor(tmp_path, **overrides)
    with pytest.raises(ValueError):
        export_feature_extractor(tmp_path)


def test_conversion_hash_revision_and_no_overwrite(tmp_path, monkeypatch):
    source_bytes = b"fake-safetensors-for-offline-contract-test"
    expected = hashlib.sha256(source_bytes).hexdigest()
    calls = []

    class Api:
        def __init__(self, **kwargs):
            assert kwargs["token"] is False

        def model_info(self, model, **kwargs):
            assert kwargs["revision"] == MODEL_REVISION
            return SimpleNamespace(
                sha=MODEL_REVISION,
                siblings=[
                    SimpleNamespace(
                        rfilename="model.safetensors", lfs=SimpleNamespace(sha256=expected)
                    )
                ],
            )

    def download(model, **kwargs):
        assert kwargs["revision"] == MODEL_REVISION and kwargs["token"] is False
        assert "training_args.bin" not in kwargs["allow_patterns"]
        source = kwargs["local_dir"]
        source.mkdir(parents=True)
        (source / "model.safetensors").write_bytes(source_bytes)
        (source / "README.md").write_text("source model card")
        write_processor(source)
        (source / "tokenizer_config.json").write_text(
            json.dumps({"extra_special_tokens": ["<|ko|>"]}), encoding="utf-8"
        )
        (source / "tokenizer.json").write_text(
            json.dumps(
                {"model": {"vocab": {"word": 0}}, "added_tokens": [{"content": "<|ko|>", "id": 1}]}
            ),
            encoding="utf-8",
        )

    class Tokenizer:
        @classmethod
        def from_pretrained(cls, model, **kwargs):
            assert kwargs["extra_special_tokens"] == {}
            assert kwargs["additional_special_tokens"] == ["<|ko|>"]
            assert kwargs["local_files_only"] is True
            return SimpleNamespace(get_vocab=lambda: {"word": 0, "<|ko|>": 1})

    class Converter:
        def __init__(self, model, **kwargs):
            calls.append(kwargs)

        def convert(self, path, **kwargs):
            from pathlib import Path

            folder = Path(path)
            folder.mkdir(parents=True)
            self.load_tokenizer(Tokenizer, "offline-source")
            assert kwargs == {"quantization": "int8"}
            for name in (
                "model.bin",
                "config.json",
                "tokenizer.json",
                "preprocessor_config.json",
                "vocabulary.json",
            ):
                (folder / name).write_bytes(b"runtime")

    monkeypatch.setitem(
        sys.modules, "ctranslate2.converters", SimpleNamespace(TransformersConverter=Converter)
    )
    monkeypatch.setitem(
        sys.modules, "huggingface_hub", SimpleNamespace(HfApi=Api, snapshot_download=download)
    )
    monkeypatch.setattr("fieldvoice.stt.model_setup.importlib.metadata.version", lambda _: "test")
    destination = prepare_model(tmp_path)
    assert destination.name == MODEL_FOLDER
    provenance = json.loads((destination / "provenance.json").read_text())
    assert provenance["training_performed"] is False
    assert provenance["source_revision"] == MODEL_REVISION
    assert provenance["source_weights_sha256"] == expected
    assert provenance["runtime_files"]["model.bin"]["sha256"] == sha256(destination / "model.bin")
    assert len(calls) == 1
    with pytest.raises(FileExistsError):
        prepare_model(tmp_path)
    assert len(calls) == 1


async def test_missing_local_model_never_downloads_or_loads_base(tmp_path, monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("Missing local model must fail before any model load or download")

    monkeypatch.setitem(sys.modules, "faster_whisper", SimpleNamespace(WhisperModel=forbidden))
    provider = WhisperProvider(STTConfig(model=str(tmp_path / "absent"), local_files_only=True))
    with pytest.raises(PermanentProviderError, match="Local STT model"):
        await provider.transcribe(tmp_path / "unused.wav")


def test_doctor_reports_missing_local_runtime(settings, tmp_path):
    settings.app.mode = "software_demo"
    settings.stt = STTConfig(model=str(tmp_path / "absent"), local_files_only=True)
    report = readiness(settings)
    assert not report["ready_for_attempt"]
    assert any("Local STT model missing" in problem for problem in report["problems"])
