from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path

from fieldvoice.bootstrap import build_pipeline
from fieldvoice.core.exceptions import FieldVoiceError
from fieldvoice.core.settings import ROOT, load_settings
from fieldvoice.monitoring.metrics import summarize


async def run_headless(args: argparse.Namespace) -> int:
    settings = load_settings(args.config, args.mode)
    if args.instant:
        settings.simulation.playback_mode = "instant"
    if args.output:
        settings.app.output_root = args.output
    if args.retain_content:
        settings.app.retain_content = True
    pipeline = build_pipeline(settings)
    accepted = []
    try:
        await pipeline.start()
        if args.demo:
            texts = json.loads((ROOT / "fixtures/instructions.json").read_text(encoding="utf-8"))
            for text in texts:
                accepted.append(await pipeline.submit(text=text))
        elif args.wav:
            accepted.append(await pipeline.submit(audio_path=args.wav))
        else:
            accepted.append(await pipeline.submit(text=args.text or "안전모를 착용해 주세요."))
        await pipeline.wait_idle()
        for item in accepted:
            print(f"#{item.sequence_id} {item.status} | {item.corrected_text or ''}")
            for lang, result in item.languages.items():
                print(
                    f"  {lang}: {result.status} | {result.translated_text or result.error_message}"
                )
        if settings.app.mode == "full_mock":
            print("MOCK: 예제 번역 / 테스트 톤 / 가상 출력. 실제 번역·발화·장치 검증 아님.")
    finally:
        await pipeline.close()
        closer = getattr(pipeline.translator, "close", None)
        if closer:
            await closer()
    metrics = summarize(
        pipeline.session,
        accepted,
        pipeline.queue_high_water,
        sum(not t.done() for t in pipeline.tasks),
    )
    print(f"Session: {pipeline.session.resolve()}")
    print(json.dumps(metrics, ensure_ascii=False, indent=2))
    return 0 if metrics["completed"] == metrics["accepted"] else 1


def main() -> None:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description="FieldVoice 다국어 업무 지시")
    parser.add_argument("--mode", choices=["full_mock", "software_demo", "hardware_demo"])
    parser.add_argument("--config", type=Path)
    parser.add_argument("--headless", action="store_true")
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--text")
    source.add_argument("--wav", type=Path)
    source.add_argument("--demo", action="store_true")
    parser.add_argument("--instant", action="store_true")
    parser.add_argument("--output", type=Path)
    action = parser.add_mutually_exclusive_group()
    action.add_argument(
        "--tts-demo",
        action="store_true",
        help="Generate real speech from prepared example/user translations",
    )
    action.add_argument(
        "--doctor", action="store_true", help="Check local readiness without requests"
    )
    action.add_argument(
        "--compare-audio",
        type=Path,
        help="Write before/after noise reduction WAV files locally, without AI or playback",
    )
    parser.add_argument(
        "--translations", type=Path, help="UTF-8 prepared translations JSON for TTS demo"
    )
    parser.add_argument(
        "--retain-content",
        action="store_true",
        help="Retain real audio and text results after closing",
    )
    args = parser.parse_args()
    if (args.doctor or args.compare_audio) and (
        args.text is not None
        or args.wav
        or args.demo
        or args.instant
        or args.translations
        or args.retain_content
        or args.headless
    ):
        parser.error("--doctor/--compare-audio cannot be combined with pipeline input/options")
    if args.doctor and args.output:
        parser.error("--doctor does not write output files")
    if args.tts_demo and (args.instant or args.retain_content):
        parser.error("--tts-demo already retains its output and does not simulate playback")
    if args.translations and not args.tts_demo:
        parser.error("--translations requires --tts-demo")
    if args.tts_demo and (args.wav or args.demo or args.mode == "hardware_demo"):
        parser.error("--tts-demo accepts prepared text only and never uses real output devices")
    try:
        if args.compare_audio:
            from fieldvoice.audio.compare import compare_audio

            settings = load_settings(args.config, args.mode)
            report = compare_audio(
                args.compare_audio, args.output or settings.app.output_root, settings.audio
            )
            print(json.dumps(report, ensure_ascii=False, indent=2))
            raise SystemExit(0)
        if args.doctor:
            from fieldvoice.diagnostics import readiness

            report = readiness(load_settings(args.config, args.mode))
            print(json.dumps(report, ensure_ascii=False, indent=2))
            raise SystemExit(0 if report["ready_for_attempt"] else 2)
        if args.tts_demo:
            from fieldvoice.tts.demo import run_tts_demo

            settings = load_settings(args.config, args.mode)
            if args.output:
                settings.app.output_root = args.output
            report = asyncio.run(run_tts_demo(settings, args.text, args.translations))
            print(json.dumps(report, ensure_ascii=False, indent=2))
            raise SystemExit(0 if all(r["status"] == "COMPLETED" for r in report["results"]) else 1)
        if args.headless or args.text is not None or args.wav or args.demo:
            raise SystemExit(asyncio.run(run_headless(args)))
        from fieldvoice.gui.main_window import run_gui

        settings = load_settings(args.config, args.mode)
        if args.output:
            settings.app.output_root = args.output
        if args.instant:
            settings.simulation.playback_mode = "instant"
        if args.retain_content:
            settings.app.retain_content = True
        run_gui(settings)
    except (FieldVoiceError, ValueError, ImportError, OSError) as exc:
        print(f"FieldVoice: {exc}", file=sys.stderr)
        raise SystemExit(2) from None


if __name__ == "__main__":
    main()
