"""Optional bounded-memory spectral subtraction, without learned model weights.

Lowest-energy frames estimate stationary background noise; they are not known
silence. Real speech intelligibility must be compared with the unprocessed WAV.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import soundfile as sf

from fieldvoice.audio.audio_converter import read_wav
from fieldvoice.core.exceptions import FieldVoiceError
from fieldvoice.core.settings import NoiseReductionConfig


def reduce_noise(samples: np.ndarray, config: NoiseReductionConfig) -> np.ndarray:
    if samples.ndim != 1 or samples.size == 0 or not np.isfinite(samples).all():
        raise FieldVoiceError("Noise reduction requires finite nonempty mono samples")
    if not config.enabled or config.strength == 0:
        return samples.astype(np.float32, copy=True)
    frame_size, hop, chunk_size = 512, 256, 256
    padded = np.pad(samples, (hop, frame_size)).astype(np.float32)
    frames = np.lib.stride_tricks.sliding_window_view(padded, frame_size)[::hop]
    window = np.hanning(frame_size).astype(np.float32)
    energies = np.empty(len(frames), dtype=np.float32)
    for start in range(0, len(frames), chunk_size):
        chunk = frames[start : start + chunk_size]
        energies[start : start + len(chunk)] = np.mean(chunk * chunk, axis=1)
    count = min(32, max(1, len(frames) // 5))
    quiet = np.argpartition(energies, count - 1)[:count]
    noise_power = np.median(np.abs(np.fft.rfft(frames[quiet] * window, axis=1)) ** 2, axis=0)
    output = np.zeros(len(padded), dtype=np.float32)
    weight = np.zeros(len(padded), dtype=np.float32)
    offsets = np.arange(frame_size)
    for start in range(0, len(frames), chunk_size):
        chunk = frames[start : start + chunk_size]
        spectrum = np.fft.rfft(chunk * window, axis=1)
        power = np.abs(spectrum) ** 2
        gain = np.sqrt(
            np.clip(
                1 - config.strength * noise_power / np.maximum(power, 1e-12),
                config.minimum_gain**2,
                1,
            )
        )
        restored = np.fft.irfft(spectrum * gain, n=frame_size, axis=1) * window
        indices = (np.arange(start, start + len(chunk)) * hop)[:, None] + offsets
        np.add.at(output, indices, restored.astype(np.float32))
        np.add.at(weight, indices, np.broadcast_to(window * window, restored.shape))
    result = output[hop : hop + len(samples)] / np.maximum(weight[hop : hop + len(samples)], 1e-8)
    return np.clip(result, -1, 1).astype(np.float32)


def preprocess_wav(
    source: Path, destination: Path, config: NoiseReductionConfig, max_seconds: float = 30
) -> Path:
    if source.resolve() == destination.resolve():
        raise FieldVoiceError("Noise reduction cannot overwrite the source WAV")
    data, rate = read_wav(source, max_seconds)
    if rate != 16000 or data.shape[1] != 1:
        raise FieldVoiceError("Normalize WAV to 16 kHz mono before noise reduction")
    filtered = reduce_noise(data[:, 0], config)
    destination.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(destination), filtered, rate, subtype="PCM_16")
    return destination
