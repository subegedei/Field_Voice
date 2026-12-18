from __future__ import annotations

from contextlib import asynccontextmanager

import pytest

from fieldvoice.bootstrap import build_pipeline
from fieldvoice.core.settings import load_settings


@pytest.fixture
def settings():
    config = load_settings(mode="full_mock")
    config.simulation.playback_mode = "instant"
    config.simulation.delay_seconds = 0
    config.simulation.tone_seconds = 0.025
    config.retry.initial_delay_seconds = 0
    return config


@pytest.fixture
def pipeline_factory(settings, tmp_path):
    count = 0

    @asynccontextmanager
    async def factory(config=None):
        nonlocal count
        count += 1
        pipeline = build_pipeline(config or settings, tmp_path / f"session_{count}")
        await pipeline.start()
        try:
            yield pipeline
        finally:
            await pipeline.close(drain=False)

    return factory
