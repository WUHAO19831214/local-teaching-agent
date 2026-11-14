from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from textbook_parser.exercise_generation import build_structured_exercises
from textbook_parser.schema import EXERCISE_FIELDS, normalize_lesson
from textbook_parser.validate_structured_lesson import validate_structured_lesson


STRUCTURED_DIR = PROJECT_ROOT / "data" / "structured"


def write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=EXERCISE_FIELDS, lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({field: row.get(field, "") for field in EXERCISE_FIELDS})


def repair_lesson(subject: str, course: str, lesson: str) -> dict[str, Any]:
    lesson_id = normalize_lesson(lesson)
    target = STRUCTURED_DIR / subject / course / f"lesson_{lesson_id}"
    json_path = target / "structured_lesson.json"
    if not json_path.exists():
        raise FileNotFoundError(f"未找到 structured_lesson.json：{json_path}")

    structured = json.loads(json_path.read_text(encoding="utf-8"))
    examples = structured.get("examples", [])
    exercises = build_structured_exercises(examples if isinstance(examples, list) else [], lesson_id)
    structured["exercises"] = exercises
    notes = structured.setdefault("notes", [])
    repair_note = "Exercises regenerated from structured examples."
    if isinstance(notes, list) and repair_note not in notes:
        notes.append(repair_note)
    json_path.write_text(json.dumps(structured, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    write_csv(target / "exercises.csv", exercises)
    validation = validate_structured_lesson(subject, course, lesson_id)
    type_counts = Counter(row["type"] for row in exercises)
    return {
        "lesson": lesson_id,
        "exercise_count": len(exercises),
        "translate_zh_to_ja": type_counts.get("translate_zh_to_ja", 0),
        "correction": type_counts.get("correction", 0),
        "fill_blank": type_counts.get("fill_blank", 0),
        "validation_report": str(target / "validation_report.md"),
        "validation": validation,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="补齐结构化教材的 exercises.csv 与 validation_report.md。")
    parser.add_argument("--subject", default="japanese")
    parser.add_argument("--course", default="minna_no_nihongo")
    parser.add_argument("--lessons", required=True, help="例如 001,002,003")
    args = parser.parse_args()

    lessons = [normalize_lesson(item) for item in args.lessons.split(",") if item.strip()]
    reports = [repair_lesson(args.subject, args.course, lesson) for lesson in lessons]
    print(json.dumps({"subject": args.subject, "course": args.course, "lessons": reports}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
