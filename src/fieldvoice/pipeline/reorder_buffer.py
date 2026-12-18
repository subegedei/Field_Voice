from __future__ import annotations

import asyncio
from collections import deque

from fieldvoice.core.models import LanguageResult


class ReorderBuffer:
    """Expected sequence membership, not just a priority heap of finished results."""

    def __init__(self, priority_enabled: bool = False):
        self.expected: deque[int] = deque()
        self.ready: dict[int, LanguageResult | None] = {}
        self.priorities: dict[int, int] = {}
        self.changed = asyncio.Event()
        self.priority_enabled = priority_enabled

    def register(self, sequence: int, priority: int = 2) -> None:
        if sequence in self.priorities:
            raise ValueError("Sequence already registered")
        self.expected.append(sequence)
        self.priorities[sequence] = priority

    def complete(self, sequence: int, result: LanguageResult | None) -> None:
        if sequence not in self.priorities:
            raise ValueError("Unexpected sequence")
        self.ready[sequence] = result
        self.changed.set()

    async def next(self) -> tuple[int, LanguageResult | None]:
        while True:
            sequence = self.expected[0] if self.expected else None
            if self.priority_enabled:
                urgent = [s for s in self.ready if self.priorities[s] < 2]
                if urgent:
                    sequence = min(urgent, key=lambda s: (self.priorities[s], s))
            if sequence is not None and sequence in self.ready:
                self.expected.remove(sequence)
                self.priorities.pop(sequence)
                return sequence, self.ready.pop(sequence)
            self.changed.clear()
            await self.changed.wait()
