"""Build a clean laptop handoff ZIP from the current FieldVoice source."""

from __future__ import annotations

import argparse
from pathlib import Path
from tempfile import NamedTemporaryFile
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
BUNDLE = "FieldVoice_Demo"
MODEL = Path("models/whisper-small-fieldvoice-phone111-ct2-int8")
MODEL_FILES = (
    "model.bin",
    "config.json",
    "preprocessor_config.json",
    "tokenizer.json",
    "vocabulary.json",
)
SAMPLE_FILES = ("베트남어.wav", "태국어.wav", "네팔어.wav")
PROJECT_FILES = (
    ".env.example",
    ".python-version",
    "pyproject.toml",
    "uv.lock",
    "docs/DEMO_HANDOFF.md",
    "scripts/setup.ps1",
    "scripts/run_tuned.ps1",
    "scripts/check_audio_devices.py",
    "fixtures/instructions.json",
    "fixtures/mock_translations.json",
    "fixtures/prepared_translations.example.json",
    "fixtures/audio/mock_instruction.wav",
    "fixtures/audio/mock_instruction.mock.json",
)


def bundle_files(samples: Path | None) -> dict[Path, Path]:
    included = {Path(name): ROOT / name for name in PROJECT_FILES}
    for folder, suffixes in (
        (ROOT / "src" / "fieldvoice", {".py"}),
        (ROOT / "config", {".yaml", ".json"}),
    ):
        for path in sorted(folder.rglob("*")):
            if path.is_file() and path.suffix in suffixes:
                included[path.relative_to(ROOT)] = path
    included.update({MODEL / name: ROOT / MODEL / name for name in MODEL_FILES})
    if samples is not None:
        included.update({Path("sample_audio") / name: samples / name for name in SAMPLE_FILES})
    return included


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--samples", type=Path, help="Folder with the three demo WAV files")
    args = parser.parse_args()
    inputs = bundle_files(args.samples)
    missing = [str(source) for source in inputs.values() if not source.is_file()]
    if missing:
        parser.error("Missing bundle inputs: " + ", ".join(missing))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=args.output.parent, suffix=".zip", delete=False) as temporary:
        temp_path = Path(temporary.name)
    try:
        with ZipFile(temp_path, "w", compression=ZIP_DEFLATED, compresslevel=3) as archive:
            for destination, source in sorted(inputs.items()):
                archive.write(source, (Path(BUNDLE) / destination).as_posix())
        with ZipFile(temp_path) as archive:
            if bad := archive.testzip():
                raise RuntimeError(f"Failed ZIP integrity check: {bad}")
        temp_path.replace(args.output)
    finally:
        temp_path.unlink(missing_ok=True)
    print(f"{len(inputs)} files: {args.output.resolve()}")


if __name__ == "__main__":
    main()
