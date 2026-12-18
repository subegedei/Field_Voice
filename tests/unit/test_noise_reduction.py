import hashlib

import numpy as np
import pytest
import soundfile as sf

from fieldvoice.audio.compare import compare_audio
from fieldvoice.audio.noise_reduction import preprocess_wav, reduce_noise
from fieldvoice.core.exceptions import FieldVoiceError
from fieldvoice.core.settings import AudioConfig, NoiseReductionConfig


@pytest.mark.parametrize("length", [1, 17, 511, 512, 513, 16000])
def test_overlap_add_preserves_boundaries_when_gain_is_one(length):
    samples = np.random.default_rng(22).normal(0, 0.05, length).astype(np.float32)
    result = reduce_noise(samples, NoiseReductionConfig(enabled=True, minimum_gain=1))
    assert result.shape == samples.shape
    np.testing.assert_allclose(result, samples, atol=1e-7)


def test_disabled_preprocessing_preserves_samples_and_silence_stays_finite():
    samples = np.array([0.2, -0.1, 0], dtype=np.float32)
    np.testing.assert_array_equal(reduce_noise(samples, NoiseReductionConfig()), samples)
    np.testing.assert_array_equal(
        reduce_noise(np.zeros(16000), NoiseReductionConfig(enabled=True)), np.zeros(16000)
    )


def test_stationary_synthetic_noise_is_reduced_without_changing_length():
    rng = np.random.default_rng(73)
    clean = np.zeros(32000, dtype=np.float32)
    clean[8000:24000] = 0.2 * np.sin(2 * np.pi * 600 * np.arange(16000) / 16000)
    noisy = clean + rng.normal(0, 0.025, len(clean))
    result = reduce_noise(noisy, NoiseReductionConfig(enabled=True))
    assert len(result) == len(clean) and np.isfinite(result).all()
    assert np.mean((result - clean) ** 2) < np.mean((noisy - clean) ** 2)
    assert np.mean(result[10000:20000] ** 2) > 0.01


def test_wav_comparison_preserves_source_and_has_no_remote_or_playback(tmp_path):
    source = tmp_path / "source.wav"
    sf.write(source, np.zeros((16000, 2)), 48000, subtype="PCM_16")
    before_hash = hashlib.sha256(source.read_bytes()).hexdigest()
    report = compare_audio(source, tmp_path, AudioConfig())
    assert report["remote_requests"] == 0 and not report["playback"]
    assert report["results"][0]["frames"] == report["results"][1]["frames"]
    assert all(result["sample_rate"] == 16000 for result in report["results"])
    assert hashlib.sha256(source.read_bytes()).hexdigest() == before_hash
    with pytest.raises(FieldVoiceError, match="overwrite"):
        preprocess_wav(source, source, NoiseReductionConfig(enabled=True))
    with pytest.raises(FieldVoiceError, match="Normalize"):
        preprocess_wav(source, tmp_path / "invalid.wav", NoiseReductionConfig(enabled=True))
