from __future__ import annotations

import json
import re
from pathlib import Path

import yaml

from fieldvoice.core.settings import ROOT


class Terminology:
    def __init__(self, path: Path | None = None):
        self.terms = yaml.safe_load(
            (path or ROOT / "config/terminology.yaml").read_text(encoding="utf-8")
        )["terms"]
        # Only narrowly source-checked mappings; raw review/training data is never loaded.
        reference = json.loads((ROOT / "config/field_glossary.json").read_text(encoding="utf-8"))
        if reference.get("auto_replace") is not False or len(reference["entries"]) > 32:
            raise ValueError("Invalid bounded field glossary reference")
        self.references = reference["entries"]
        self.reference_patterns = [
            re.compile(
                r"(?<![가-힣A-Za-z])" + re.escape(t["term"]) + r"(?=$|[\s\d.,!?;:'\"()\[\]]|"
                r"(?:은|는|이|가|을|를|의|에|에서|으로|로|와|과|도|만)(?=$|[\s.,!?]))"
            )
            for t in self.references
        ]

    def stt_hint(self) -> str:
        values = [term["standard"] for term in self.terms]
        values += [v for term in self.references for v in (term["term"], term["standard"])]
        return ", ".join(dict.fromkeys(values))[:500]

    def correct(self, text: str) -> tuple[str, list[dict[str, str]]]:
        changes = []
        # Only explicit dictionary aliases; no free-form LLM rewriting.
        for term in self.terms:
            for alias in term.get("aliases", []):
                pattern = re.compile(r"(?<![가-힣A-Za-z0-9])" + re.escape(alias))
                if pattern.search(text):
                    text = pattern.sub(term["standard"], text)
                    changes.append(
                        {
                            "from": alias,
                            "to": term["standard"],
                            "reason": "explicit_dictionary_alias",
                        }
                    )
        return text, changes

    def for_text(self, text: str) -> dict:
        result = {
            t["standard"]: {
                "description": t.get("description", ""),
                "translations": t.get("translations", {}),
            }
            for t in self.terms
            if t["standard"] in text
        }
        for term, pattern in zip(self.references, self.reference_patterns, strict=True):
            if pattern.search(text):
                result[term["term"]] = {
                    "standard": term["standard"],
                    "description": term["description"],
                    "reference_id": term["id"],
                    "use": "context_only_preserve_source_meaning_numbers_and_negation",
                }
        return result
