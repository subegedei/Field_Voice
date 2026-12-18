from __future__ import annotations

import argparse
import asyncio

from fieldvoice.bootstrap import build_pipeline
from fieldvoice.core.settings import load_settings


async def demo(number: int) -> None:
    settings = load_settings(mode="full_mock")
    settings.queue.max_concurrent_translations = 9
    pipeline = build_pipeline(settings)
    try:
        await pipeline.start()
        if number == 1:
            await pipeline.submit(text="안전모를 착용해 주세요.")
        elif number == 2:
            pipeline.translator.delays = {"first": 0.3, "second": 0.1, "third": 0.02}
            for text in ("first", "second", "third"):
                await pipeline.submit(text=text)
        else:
            pipeline.outputs["VIRTUAL_SPEAKER_02"].fault = "during"
            await pipeline.submit(text="작업을 중지하고 관리자에게 연락해 주세요.")
        await pipeline.wait_idle()
        for e in pipeline.log.events:
            if e["event_type"] in {
                "translation_completed",
                "reorder_buffer_wait",
                "playback_started",
                "playback_completed",
                "device_playback_failed",
            }:
                print(e["event_type"], e["sequence_id"], e["language"], e["device_id"], e["status"])
        print(f"MOCK demo {number}: {pipeline.session}")
    finally:
        await pipeline.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("number", type=int, choices=[1, 2, 3], default=1, nargs="?")
    asyncio.run(demo(parser.parse_args().number))
