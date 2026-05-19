from __future__ import annotations

import csv
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

APPROVED_PATH = PROJECT_ROOT / "data" / "review" / "approved_training_samples.csv"
TRAINING_PATH = PROJECT_ROOT / "data" / "training.csv"
TRAINING_FIELDS = ["text", "label", "explanation", "pattern", "lesson"]


def read_csv(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def main() -> None:
    approved_rows = read_csv(APPROVED_PATH)
    training_rows = read_csv(TRAINING_PATH)
    existing = {(row.get("text", ""), row.get("label", "")) for row in training_rows}
    added = 0
    duplicates = 0

    with TRAINING_PATH.open("a", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=TRAINING_FIELDS)
        if TRAINING_PATH.stat().st_size == 0:
            writer.writeheader()
        for row in approved_rows:
            key = (row.get("text", ""), row.get("label", ""))
            if not key[0] or not key[1] or key in existing:
                duplicates += 1
                continue
            writer.writerow({field: row.get(field, "") for field in TRAINING_FIELDS})
            existing.add(key)
            added += 1

    print(f"新增训练样本：{added}")
    print(f"重复或无效样本：{duplicates}")
    print("已按 text + label 去重。")


if __name__ == "__main__":
    main()
