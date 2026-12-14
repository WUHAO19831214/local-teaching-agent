#!/usr/bin/env python3
"""Audit all Elementary 2 structured drafts without calling a model or training anything."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from structure_minna2 import (
    IMPORT_ROOT, STRUCTURED_ROOT, evidence_coverage, lesson_core_ocr, load_vocabulary,
    valid_sentence_source,
)


def has_chinese(text: object) -> bool:
    return bool(re.search(r"[㐀-鿿]", str(text or "")))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lessons", default="26-50", help="Lesson or range, for example 26-28")
    args = parser.parse_args()
    first, _, last = args.lessons.partition("-")
    expected_lessons = list(range(int(first), int(last or first) + 1))
    source_vocab = load_vocabulary()
    lessons = []
    errors = []
    for number in expected_lessons:
        lid = f"{number:03d}"
        path = STRUCTURED_ROOT / f"lesson_{lid}" / "structured_lesson.json"
        if not path.exists():
            errors.append(f"L{number}: missing structured_lesson.json")
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        _, evidence_pages = lesson_core_ocr(number)
        expected = [(r["word"], r["reading"]) for r in source_vocab[number]]
        actual = [(r.get("word"), r.get("reading")) for r in data.get("vocabulary", [])]
        if actual != expected:
            errors.append(f"L{number}: vocabulary order/readings differ from second-edition source list")
        for index, row in enumerate(data.get("vocabulary", []), 1):
            if (not row.get("meaning") or row.get("meaning") == "待人工校订"
                    or not has_chinese(row.get("meaning"))):
                errors.append(f"L{number} vocabulary {index}: missing or non-Chinese meaning")
            if not row.get("part_of_speech"):
                errors.append(f"L{number} vocabulary {index}: missing part of speech")
        sentences = {r.get("sentence") for r in data.get("examples", [])}
        coverages = []
        for row in data.get("examples", []):
            page = int(row.get("source_page") or 0)
            coverage = evidence_coverage(str(row.get("sentence") or ""), evidence_pages.get(page, ""))
            coverages.append(round(coverage, 3))
            if row.get("source_section") not in {"文型", "例文", "会话"}:
                errors.append(f"L{number}: non-core source section {row.get('source_section')}")
            if not valid_sentence_source(number, str(row.get("source_section") or ""), page):
                errors.append(f"L{number}: source page/section mismatch for {row.get('sentence')}")
            if page not in evidence_pages or coverage < 0.68:
                errors.append(f"L{number}: insufficient evidence for {row.get('sentence')}")
            if not row.get("meaning") or not has_chinese(row.get("meaning")):
                errors.append(f"L{number}: missing or non-Chinese sentence translation: {row.get('sentence')}")
        for grammar in data.get("grammar_points", []):
            if not grammar.get("label") or not grammar.get("pattern") or not has_chinese(grammar.get("explanation")):
                errors.append(f"L{number}: incomplete grammar point or non-Chinese explanation")
            for sentence in grammar.get("examples", []):
                if sentence not in sentences:
                    errors.append(f"L{number}: grammar example is not in examples: {sentence}")
        if any(r.get("status") != "pending" for r in data.get("training_candidates", [])):
            errors.append(f"L{number}: training candidates must remain pending")
        review_path = IMPORT_ROOT / f"lesson_{lid}" / "review.json"
        if not review_path.exists():
            errors.append(f"L{number}: missing model review report")
        lessons.append({
            "lesson": number, "vocabulary": len(actual), "grammar": len(data.get("grammar_points", [])),
            "examples": len(sentences), "dialogues": len(data.get("dialogues", [])),
            "minimum_ocr_coverage": min(coverages, default=0),
            "needs_more_examples": len(sentences) < 8,
        })
    report = {
        "ok": not errors and len(lessons) == len(expected_lessons),
        "status": "ocr_model_drafts_pending_human_review",
        "lessons_expected": len(expected_lessons), "lessons_found": len(lessons),
        "vocabulary": sum(r["vocabulary"] for r in lessons),
        "grammar": sum(r["grammar"] for r in lessons),
        "examples": sum(r["examples"] for r in lessons),
        "lessons_with_fewer_than_8_examples": [r["lesson"] for r in lessons if r["needs_more_examples"]],
        "errors": errors, "lessons": lessons,
    }
    output = IMPORT_ROOT / "content-audit.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k != "lessons"}, ensure_ascii=False))
    raise SystemExit(0 if report["ok"] else 1)


if __name__ == "__main__":
    main()
