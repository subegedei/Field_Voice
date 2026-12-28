"""Build a clean laptop handoff ZIP from the current FieldVoice source."""

from __future__ import annotations

import argparse
import hashlib
from pathlib import Path
from tempfile import NamedTemporaryFile
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
BUNDLE = "FieldVoice_Demo"
MODEL = Path("models/whisper-small-fieldvoice-work-targeted155-ct2-int8")
MODEL_SHA256 = "7a07ad0c2ae31160c5943eea99de16d44e2016c3b90dae8b54393d881a8e1bbf"
MODEL_FILES = (
    "model.bin",
    "config.json",
    "preprocessor_config.json",
    "tokenizer.json",
    "vocabulary.json",
    "provenance.json",
)
SAMPLE_FILES = ("베트남어.wav", "태국어.wav", "네팔어.wav")
PROJECT_FILES = (
    ".env.example",
    ".python-version",
    "pyproject.toml",
    "uv.lock",
    "docs/DEMO_HANDOFF.md",
    "scripts/run_laptop.cmd",
    "scripts/import_laptop_settings.ps1",
    "scripts/transcribe_wav.py",
    "scripts/check_audio_devices.py",
    "fixtures/instructions.json",
    "fixtures/mock_translations.json",
    "fixtures/prepared_translations.example.json",
    "fixtures/audio/mock_instruction.wav",
    "fixtures/audio/mock_instruction.mock.json",
)


def sha256(path: Path) -> str:
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def bundle_files(samples: Path | None, model_dir: Path, smoke_wav: Path | None) -> dict[Path, Path]:
    included = {Path(name): ROOT / name for name in PROJECT_FILES}
    for folder, suffixes in (
        (ROOT / "src" / "fieldvoice", {".py"}),
        (ROOT / "config", {".yaml", ".json"}),
    ):
        for path in sorted(folder.rglob("*")):
            if path.is_file() and path.suffix in suffixes:
                included[path.relative_to(ROOT)] = path
    included.update({MODEL / name: model_dir / name for name in MODEL_FILES})
    if samples is not None:
        included.update({Path("sample_audio") / name: samples / name for name in SAMPLE_FILES})
    if smoke_wav is not None:
        included[Path("sample_audio/ko_public_smoke.wav")] = smoke_wav
    return included


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--samples", type=Path, help="Folder with the three demo WAV files")
    parser.add_argument("--model-dir", type=Path, default=ROOT / MODEL)
    parser.add_argument("--smoke-wav", type=Path, help="Public Korean WAV for offline STT")
    args = parser.parse_args()
    if args.output.exists():
        parser.error(f"Output already exists: {args.output}")
    inputs = bundle_files(args.samples, args.model_dir, args.smoke_wav)
    missing = [str(source) for source in inputs.values() if not source.is_file()]
    if missing:
        parser.error("Missing bundle inputs: " + ", ".join(missing))
    checksums = {destination: sha256(source) for destination, source in inputs.items()}
    if checksums[MODEL / "model.bin"] != MODEL_SHA256:
        parser.error("Unexpected targeted155 model.bin SHA-256")
    manifest = "".join(
        f"{digest}  {destination.as_posix()}\n" for destination, digest in sorted(checksums.items())
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=args.output.parent, suffix=".zip", delete=False) as temporary:
        temp_path = Path(temporary.name)
    try:
        with ZipFile(temp_path, "w", compression=ZIP_DEFLATED, compresslevel=3) as archive:
            for destination, source in sorted(inputs.items()):
                archive.write(source, (Path(BUNDLE) / destination).as_posix())
            archive.writestr(f"{BUNDLE}/SHA256SUMS.txt", manifest)
        with ZipFile(temp_path) as archive:
            if bad := archive.testzip():
                raise RuntimeError(f"Failed ZIP integrity check: {bad}")
        temp_path.replace(args.output)
    finally:
        temp_path.unlink(missing_ok=True)
    print(f"{len(inputs) + 1} files: {args.output.resolve()}")


if __name__ == "__main__":
    main()
