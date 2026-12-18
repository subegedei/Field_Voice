"""Creates a synthetic tone and an explicit text mapping, NOT a Korean speech recording."""

import hashlib
import json
from pathlib import Path

from fieldvoice.audio.audio_converter import write_tone

if __name__ == "__main__":
    path = write_tone(Path("fixtures/audio/mock_instruction.wav"), 440, 0.5)
    path.with_suffix(".mock.json").write_text(
        json.dumps(
            {
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                "text": "안전모를 착용해 주세요.",
                "synthetic_tone_not_human_speech": True,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    print(path)
