from __future__ import annotations

import csv
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

MATERIALS_DIR = PROJECT_ROOT / "data" / "materials"
REVIEW_DIR = PROJECT_ROOT / "data" / "review"
OUTPUT_PATH = REVIEW_DIR / "candidate_training_samples.csv"
FIELDS = ["text", "label", "explanation", "pattern", "lesson", "subject", "course", "source_file", "status"]


def read_csv(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def infer_context(material_dir: Path) -> tuple[str, str]:
    relative = material_dir.relative_to(MATERIALS_DIR)
    parts = relative.parts
    subject = parts[0] if len(parts) > 0 else ""
    course = parts[1] if len(parts) > 1 else ""
    return subject, course


def main() -> None:
    REVIEW_DIR.mkdir(parents=True, exist_ok=True)
    rows: list[dict[str, str]] = []
    for material_dir in sorted(MATERIALS_DIR.glob("*/*/lesson_*")):
        subject, course = infer_context(material_dir)
        grammar_by_label = {
            row.get("label", ""): row
            for row in read_csv(material_dir / "grammar.csv")
            if row.get("label", "")
        }
        for sentence in read_csv(material_dir / "sentences.csv"):
            label = sentence.get("label", "")
            if not sentence.get("sentence", "") or not label:
                continue
            grammar = grammar_by_label.get(label, {})
            rows.append(
                {
                    "text": sentence.get("sentence", ""),
                    "label": label,
                    "explanation": grammar.get("explanation", ""),
                    "pattern": sentence.get("pattern", "") or grammar.get("pattern", ""),
                    "lesson": sentence.get("lesson", ""),
                    "subject": subject,
                    "course": course,
                    "source_file": str((material_dir / "sentences.csv").relative_to(PROJECT_ROOT)),
                    "status": "pending",
                }
            )

    with OUTPUT_PATH.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)

    print(f"Generated candidate samples: {len(rows)}")
    print(f"Saved: {OUTPUT_PATH}")
    print("注意：不会覆盖 data/training.csv。请老师审核后写入 data/review/approved_training_samples.csv。")


if __name__ == "__main__":
    main()
