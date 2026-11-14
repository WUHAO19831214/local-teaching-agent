"""Small local textbook retrieval for optional model explanations (no model required)."""
from __future__ import annotations

import csv
import json
from pathlib import Path

from textbook_parser.grounded_exercises import answer_variants

STRUCTURED = Path(__file__).resolve().parents[1] / "data/structured/japanese/minna_no_nihongo"


def teaching_references(sentence: str, label: str, limit: int = 3) -> list[dict[str, str]]:
    query = {sentence[i:i + 2] for i in range(max(0, len(sentence) - 1))}
    candidates = []
    for path in sorted(STRUCTURED.glob("lesson_*/examples.csv")):
        with path.open(encoding="utf-8", newline="") as file:
            for line, row in enumerate(csv.DictReader(file), start=2):
                source = row.get("sentence", "").strip()
                if not source or len(source) < 5:
                    continue
                grams = {source[i:i + 2] for i in range(len(source) - 1)}
                overlap = len(grams & query) / max(1, len(grams | query))
                exact = sentence in answer_variants(source)
                if not exact and (overlap < 0.25 or row.get("label") != label):
                    continue
                candidates.append((2 if exact else overlap, {
                    "sentence": source, "meaning": row.get("meaning", ""),
                    "label": row.get("label", ""), "pattern": row.get("pattern", ""),
                    "lesson": path.parent.name.removeprefix("lesson_"),
                    "source_ref": f"{path.parent.name}/examples.csv:{line}",
                    "match": "original_or_approved_variant" if exact else "related_example",
                }))
    candidates.sort(key=lambda item: -item[0])
    seen = set()
    result = []
    for _, reference in candidates:
        if reference["sentence"] not in seen:
            result.append(reference)
            seen.add(reference["sentence"])
        if len(result) >= limit:
            break
    return result


def reference_prompt(sentence: str, label: str) -> str:
    refs = teaching_references(sentence, label)
    return json.dumps(refs, ensure_ascii=False) if refs else "暂无匹配的教材句；说明无法据此核实，不要编造教材出处。"
