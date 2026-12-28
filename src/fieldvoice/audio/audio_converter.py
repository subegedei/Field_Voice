from __future__ import annotations

import math
import wave
from pathlib import Path

import numpy as np
import soundfile as sf

from fieldvoice.core.exceptions import FieldVoiceError


def read_wav(path: Path, max_seconds: float = 30) -> tuple[np.ndarray, int]:
    try:
        info = sf.info(str(path))
        if info.format != "WAV" or info.frames == 0 or info.duration > max_seconds:
            raise ValueError("Expected a nonempty WAV within recording length limit")
        if info.channels > 8 or info.samplerate > 192000:
            raise ValueError("Unsupported WAV channel count or sample rate")
        data, rate = sf.read(str(path), dtype="float32", always_2d=True)
        if not np.isfinite(data).all():
            raise ValueError("Non-finite audio samples")
        return data, rate
    except (OSError, RuntimeError, ValueError) as exc:
        raise FieldVoiceError(f"Invalid WAV: {path.name} ({type(exc).__name__})") from exc


def convert(data: np.ndarray, source_rate: int, target_rate: int, channels: int = 1) -> np.ndarray:
    mono = data.mean(axis=1) if data.ndim == 2 else data
    if source_rate != target_rate:
        # Windowed-sinc anti-alias filter before downsampling; NumPy-only dependency.
        if target_rate < source_rate:
            cutoff = 0.47 * target_rate / source_rate
            x = np.arange(-48, 49)
            kernel = 2 * cutoff * np.sinc(2 * cutoff * x) * np.hamming(len(x))
            kernel /= kernel.sum()
            mono = np.convolve(mono, kernel, mode="same")
        length = max(1, round(len(mono) * target_rate / source_rate))
        mono = np.interp(
            np.arange(length) * source_rate / target_rate, np.arange(len(mono)), mono
        ).astype(np.float32)
    return np.repeat(mono[:, None], channels, axis=1).astype(np.float32)


def normalize_wav(source: Path, destination: Path, max_seconds: float = 30) -> Path:
    data, rate = read_wav(source, max_seconds)
    destination.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(destination), convert(data, rate, 16000), 16000, subtype="PCM_16")
    return destination


def write_tone(path: Path, frequency: float, duration: float, pattern: int = 1) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    rate = 16000
    t = np.arange(round(rate * duration)) / rate
    envelope = np.minimum(1, np.minimum(t / 0.01, (duration - t) / 0.01))
    pulses = (np.floor(t / duration * (1 + pattern % 4)) % 2 == 0).astype(float)
    samples = 0.15 * np.sin(2 * math.pi * frequency * t) * envelope * pulses
    sf.write(str(path), samples, rate, subtype="PCM_16")
    return path


def speaker_check_tone(path: Path, number: int) -> Path:
    if number not in (1, 2, 3):
        raise ValueError("Expected speaker 1, 2 or 3")
    rate = 16000
    t = np.arange(4800) / rate
    beep = 0.09 * np.sin(2 * math.pi * (350 + number * 130) * t) * np.hanning(len(t))
    # Give idle Bluetooth links time to wake before the first pulse.
    data = np.concatenate([np.zeros(rate), np.tile(np.pad(beep, (0, 3200)), number)])
    path.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(path), data, rate, subtype="PCM_16")
    return path


def wav_duration(path: Path) -> float:
    try:
        with wave.open(str(path), "rb") as audio:
            if audio.getnframes() == 0 or audio.getsampwidth() != 2:
                raise ValueError("Expected nonempty PCM16 WAV")
            return audio.getnframes() / audio.getframerate()
    except (wave.Error, EOFError, OSError, ValueError) as exc:
        raise FieldVoiceError("Invalid playback WAV") from exc
