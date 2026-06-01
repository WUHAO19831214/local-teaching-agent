from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from textbook_parser.schema import CORE_GRAMMAR_LABELS, normalize_lesson


PROJECT_ROOT = Path(__file__).resolve().parents[1]
STRUCTURED_DIR = PROJECT_ROOT / "data" / "structured"


def lesson_dir(subject: str, course: str, lesson: str) -> Path:
    return STRUCTURED_DIR / subject / course / f"lesson_{normalize_lesson(lesson)}"


def structured_lesson_path(subject: str, course: str, lesson: str) -> Path:
    return lesson_dir(subject, course, lesson) / "structured_lesson.json"


def collect_labels(data: dict[str, object]) -> list[str]:
    labels = []
    for key in ("grammar_points", "examples", "exercises", "training_candidates"):
        for row in data.get(key, []):
            if isinstance(row, dict):
                labels.append(str(row.get("label", "")))
    return labels


def validate_structured_lesson(subject: str, course: str, lesson: str) -> dict[str, object]:
    path = structured_lesson_path(subject, course, lesson)
    if not path.exists():
        raise FileNotFoundError(f"未找到 structured_lesson.json：{path}")

    data = json.loads(path.read_text(encoding="utf-8"))
    vocabulary = data.get("vocabulary", [])
    grammar_points = data.get("grammar_points", [])
    examples = data.get("examples", [])
    training_candidates = data.get("training_candidates", [])

    labels = collect_labels(data)
    unknown_count = sum(1 for label in labels if label == "unknown")
    empty_text_count = sum(
        1
        for row in training_candidates
        if isinstance(row, dict) and not str(row.get("text", "")).strip()
    )

    key_counts = Counter(
        (
            str(row.get("text", "")).strip(),
            str(row.get("label", "")).strip(),
        )
        for row in training_candidates
        if isinstance(row, dict)
    )
    duplicate_count = sum(count - 1 for count in key_counts.values() if count > 1)

    exercised_labels = set()
    for key in ("examples", "exercises", "training_candidates"):
        for row in data.get(key, []):
            if isinstance(row, dict) and row.get("label"):
                exercised_labels.add(str(row["label"]))
    grammar_labels = [
        str(row.get("label", ""))
        for row in grammar_points
        if isinstance(row, dict) and row.get("label")
    ]
    coverage_labels = grammar_labels or CORE_GRAMMAR_LABELS
    coverage = {label: label in exercised_labels for label in coverage_labels}

    report = {
        "path": str(path),
        "output_dir": str(path.parent),
        "vocabulary_count": len(vocabulary),
        "grammar_points_count": len(grammar_points),
        "examples_count": len(examples),
        "training_candidates_count": len(training_candidates),
        "unknown_label_count": unknown_count,
        "empty_text_count": empty_text_count,
        "duplicate_text_label_count": duplicate_count,
        "core_grammar_coverage": coverage,
    }
    write_report(report, path.parent / "validation_report.md")
    return report


def write_report(report: dict[str, object], path: Path) -> None:
    coverage = report["core_grammar_coverage"]
    lines = [
        "# Structured Lesson Validation Report",
        "",
        f"- structured_lesson: `{report['path']}`",
        f"- vocabulary: {report['vocabulary_count']}",
        f"- grammar_points: {report['grammar_points_count']}",
        f"- examples: {report['examples_count']}",
        f"- training_candidates: {report['training_candidates_count']}",
        f"- unknown_label: {report['unknown_label_count']}",
        f"- empty_text: {report['empty_text_count']}",
        f"- duplicate_text_label: {report['duplicate_text_label_count']}",
        "",
        "## Grammar Point Coverage",
        "",
    ]
    for label, covered in coverage.items():
        mark = "yes" if covered else "no"
        lines.append(f"- {label}: {mark}")
    lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")
