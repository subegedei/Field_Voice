import asyncio
import json
from collections import Counter

from fieldvoice.core.exceptions import PermanentProviderError, TransientProviderError
from fieldvoice.core.settings import ROOT


class MockTranslationProvider:
    def __init__(self, delay: float = 0.02):
        self.examples = json.loads(
            (ROOT / "fixtures/mock_translations.json").read_text(encoding="utf-8")
        )
        self.delay = delay
        self.delays: dict[str, float] = {}
        self.fail_languages: set[str] = set()
        self.transient_failures = 0
        self.calls: Counter = Counter()

    async def translate(
        self, text: str, source_language: str, target_language: str, terminology: dict
    ) -> str:
        self.calls[(text, target_language)] += 1
        await asyncio.sleep(self.delays.get(text, self.delay))
        if target_language in self.fail_languages:
            raise PermanentProviderError("Injected translation failure")
        if self.transient_failures:
            self.transient_failures -= 1
            raise TransientProviderError("Injected transient failure")
        return self.examples.get(text, {}).get(
            target_language, f"[MOCK:{target_language}: 미등록 문장, 번역 아님] {text}"
        )
