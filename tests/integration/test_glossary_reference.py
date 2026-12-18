async def test_reference_reaches_translation_without_source_rewriting(pipeline_factory):
    async with pipeline_factory() as pipeline:
        original = pipeline.translator.translate
        captured = []

        async def capture(text, source, target, terminology):
            captured.append((text, terminology))
            return await original(text, source, target, terminology)

        pipeline.translator.translate = capture
        text = "공구리 3루베는 옮기지 마세요."
        await pipeline.submit(text=text)
        await pipeline.wait_idle()
        assert len(captured) == 3
        assert all(raw == text and "공구리" in ref and "루베" in ref for raw, ref in captured)
