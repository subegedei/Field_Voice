import numpy as np
import soundfile as sf

from fieldvoice.core.models import Status
from fieldvoice.core.settings import ROOT


async def test_full_mock_remains_fixture_based_with_noise_option(settings, pipeline_factory):
    settings.audio.noise_reduction.enabled = True
    async with pipeline_factory() as p:
        item = await p.submit(audio_path=ROOT / "fixtures/audio/mock_instruction.wav")
        await p.wait_idle(5)
        assert item.status == Status.COMPLETED
        assert any(e["event_type"] == "noise_reduction_skipped" for e in p.log.events)


async def test_filtered_wav_reaches_stt_and_failure_releases_next_sequence(
    settings, pipeline_factory, monkeypatch, tmp_path
):
    settings.audio.noise_reduction.enabled = True
    source = tmp_path / "speech.wav"
    sf.write(source, np.zeros(16000), 16000)
    async with pipeline_factory() as p:
        # Keep local fake providers: only enable the actual preprocessing branch.
        p.settings.app.mode = "software_demo"
        paths = []

        async def transcribe(path):
            paths.append(path)
            assert path.name.endswith("_denoised.wav")
            return "안전모를 착용해 주세요."

        p.stt.transcribe = transcribe
        first = await p.submit(audio_path=source)
        await p.wait_idle(5)
        assert first.status == Status.COMPLETED and paths
        assert any(e["event_type"] == "noise_reduction_completed" for e in p.log.events)

        def fail(*args):
            raise ValueError("preprocess failure")

        monkeypatch.setattr("fieldvoice.pipeline.orchestrator.preprocess_wav", fail)
        failed = await p.submit(audio_path=source)
        next_item = await p.submit(text="안전모를 착용해 주세요.")
        await p.wait_idle(5)
        assert failed.status == Status.FAILED
        assert next_item.status == Status.COMPLETED
    assert not list((p.session / "inputs").glob("*.wav"))
    assert source.is_file()
