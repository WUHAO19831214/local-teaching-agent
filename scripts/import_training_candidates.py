from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from textbook_parser.schema import TRAINING_CANDIDATE_FIELDS, normalize_lesson


STRUCTURED_DIR = PROJECT_ROOT / "data" / "structured"
REVIEW_DIR = PROJECT_ROOT / "data" / "review"
TARGET_PATH = REVIEW_DIR / "candidate_training_samples.csv"
TARGET_FIELDS = TRAINING_CANDIDATE_FIELDS + ["source_file"]


def structured_candidates_path(subject: str, course: str, lesson: str) -> Path:
    return (
        STRUCTURED_DIR
        / subject
        / course
        / f"lesson_{normalize_lesson(lesson)}"
        / "training_candidates.csv"
    )


def read_csv(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def resolve_fields(existing_rows: list[dict[str, str]], new_rows: list[dict[str, str]]) -> list[str]:
    fields = list(TARGET_FIELDS)
    for row in existing_rows + new_rows:
        for field in row:
            if field not in fields:
                fields.append(field)
    return fields


def import_training_candidates(subject: str, course: str, lesson: str) -> dict[str, object]:
    source_path = structured_candidates_path(subject, course, lesson)
    if not source_path.exists():
        raise FileNotFoundError(f"未找到 training_candidates.csv：{source_path}")

    REVIEW_DIR.mkdir(parents=True, exist_ok=True)
    existing_rows = read_csv(TARGET_PATH)
    source_rows = read_csv(source_path)
    existing_keys = {
        (row.get("text", "").strip(), row.get("label", "").strip())
        for row in existing_rows
        if row.get("text", "").strip() and row.get("label", "").strip()
    }

    imported_rows = []
    skipped = 0
    for row in source_rows:
        text = row.get("text", "").strip()
        label = row.get("label", "").strip()
        key = (text, label)
        if not text or not label or key in existing_keys:
            skipped += 1
            continue
        normalized = dict(row)
        normalized["text"] = text
        normalized["label"] = label
        normalized["status"] = "pending"
        normalized.setdefault("source", str(source_path.relative_to(PROJECT_ROOT)))
        normalized.setdefault("source_file", str(source_path.relative_to(PROJECT_ROOT)))
        imported_rows.append(normalized)
        existing_keys.add(key)

    all_rows = existing_rows + imported_rows
    fields = resolve_fields(existing_rows, imported_rows)
    with TARGET_PATH.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        for row in all_rows:
            writer.writerow({field: row.get(field, "") for field in fields})

    return {
        "target": str(TARGET_PATH),
        "source": str(source_path),
        "imported": len(imported_rows),
        "skipped": skipped,
        "total": len(all_rows),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Import structured training candidates for teacher review.")
    parser.add_argument("--subject", required=True)
    parser.add_argument("--course", required=True)
    parser.add_argument("--lesson", required=True)
    args = parser.parse_args()

    result = import_training_candidates(args.subject, args.course, args.lesson)
    print(f"Imported candidates: {result['imported']}")
    print(f"Skipped duplicates/invalid: {result['skipped']}")
    print(f"Review candidate file: {result['target']}")
    print("Status kept as pending. data/training.csv was not modified.")


if __name__ == "__main__":
    main()

