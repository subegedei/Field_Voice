"""Reproducible conversion of the explicitly selected dialect model, without training."""

from __future__ import annotations

import hashlib
import importlib.metadata
import json
import shutil
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

MODEL_ID = "kimyh716/whisper-small-dialect-ko"
MODEL_REVISION = "67dae5a056f9ca381d36a5030f305ac83ab3bb95"
MODEL_FOLDER = "whisper-small-dialect-ko-ct2-int8"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(8 * 1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def export_feature_extractor(source: Path) -> Path:
    """Source uses Transformers 5's nested processor config; CT2 needs the flat config."""
    data = json.loads((source / "processor_config.json").read_text(encoding="utf-8"))
    feature = data.get("feature_extractor")
    if (
        not isinstance(feature, dict)
        or feature.get("feature_extractor_type") != "WhisperFeatureExtractor"
    ):
        raise ValueError("Unsupported source feature extractor")
    if feature.get("sampling_rate") != 16000 or feature.get("feature_size") != 80:
        raise ValueError("Unexpected dialect model audio feature dimensions")
    destination = source / "preprocessor_config.json"
    destination.write_text(json.dumps(feature, ensure_ascii=False, indent=2), encoding="utf-8")
    return destination


def prepare_model(root: Path) -> Path:
    from ctranslate2.converters import TransformersConverter
    from huggingface_hub import HfApi, snapshot_download

    root = root.resolve()
    destination = root / MODEL_FOLDER
    if destination.exists():
        raise FileExistsError("Converted model already exists; no files were overwritten")
    source = root / "source" / "whisper-small-dialect-ko"
    info = HfApi(token=False).model_info(MODEL_ID, revision=MODEL_REVISION, files_metadata=True)
    if info.sha != MODEL_REVISION:
        raise ValueError("Source metadata did not match the pinned revision")
    expected = next(
        item.lfs.sha256 for item in info.siblings if item.rfilename == "model.safetensors"
    )
    print(f"Downloading {MODEL_ID}@{MODEL_REVISION}", flush=True)
    snapshot_download(
        MODEL_ID,
        revision=MODEL_REVISION,
        local_dir=source,
        token=False,
        allow_patterns=["*.json", "model.safetensors", "README.md"],
    )
    weights = source / "model.safetensors"
    if sha256(weights) != expected:
        raise ValueError("Downloaded weights failed their source SHA256 check")
    export_feature_extractor(source)
    stage = root / f"conversion_{uuid4().hex}"
    print("Converting to CPU INT8 CTranslate2 (no training)", flush=True)

    class DialectConverter(TransformersConverter):
        def load_tokenizer(self, tokenizer_class, model_name_or_path, **kwargs):
            # Transformers 5 saved a list here; Transformers 4 expects a named-token dict.
            # Reclassify existing special tokens without changing any token ID.
            metadata = json.loads((source / "tokenizer_config.json").read_text(encoding="utf-8"))
            tokens = metadata.get("extra_special_tokens", [])
            if not isinstance(tokens, list) or not all(isinstance(token, str) for token in tokens):
                raise ValueError("Unexpected source tokenizer special-token format")
            kwargs.update(
                extra_special_tokens={}, additional_special_tokens=tokens, local_files_only=True
            )
            tokenizer = tokenizer_class.from_pretrained(model_name_or_path, **kwargs)
            raw = json.loads((source / "tokenizer.json").read_text(encoding="utf-8"))
            vocabulary = dict(raw["model"]["vocab"])
            vocabulary.update({token["content"]: token["id"] for token in raw["added_tokens"]})
            if tokenizer.get_vocab() != vocabulary:
                raise ValueError("Tokenizer compatibility conversion changed token IDs")
            return tokenizer

    converter = DialectConverter(
        str(source), copy_files=["tokenizer.json", "preprocessor_config.json"]
    )
    converter.convert(str(stage), quantization="int8")
    required = [
        "model.bin",
        "config.json",
        "tokenizer.json",
        "preprocessor_config.json",
        "vocabulary.json",
    ]
    if any(not (stage / name).is_file() for name in required):
        raise ValueError("Converted model is missing required runtime files")
    shutil.copyfile(source / "README.md", stage / "SOURCE_MODEL_CARD.md")
    provenance = {
        "source_model": MODEL_ID,
        "source_revision": MODEL_REVISION,
        "source_url": f"https://huggingface.co/{MODEL_ID}/tree/{MODEL_REVISION}",
        "source_weights_sha256": expected,
        "converted_at": datetime.now(UTC).isoformat(),
        "quantization": "int8",
        "training_performed": False,
        "preprocessor": "Exported feature_extractor from pinned source processor_config.json",
        "tokenizer_compatibility": "Transformers 5 special-token list mapped to Transformers 4 "
        "additional_special_tokens; complete vocabulary IDs verified",
        "versions": {
            name: importlib.metadata.version(name)
            for name in ("transformers", "torch", "ctranslate2", "faster-whisper")
        },
        "runtime_files": {
            name: {"sha256": sha256(stage / name), "size_bytes": (stage / name).stat().st_size}
            for name in required
        },
    }
    (stage / "provenance.json").write_text(
        json.dumps(provenance, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    stage.rename(destination)
    print(f"Converted model: {destination}", flush=True)
    return destination
