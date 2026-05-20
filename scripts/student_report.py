from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.student_profile import ensure_student_profile, read_json, student_dir


def read_jsonl(path: Path) -> list[dict[str, object]]:
    if not path.exists():
        return []
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows


def read_csv(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def main() -> None:
    parser = argparse.ArgumentParser(description="Show student learning report.")
    parser.add_argument("--student", default="default_student")
    args = parser.parse_args()

    ensure_student_profile(args.student)
    base = student_dir(args.student)
    interactions = read_jsonl(base / "interaction_log.jsonl")
    errors = read_csv(base / "error_log.csv")
    mastery = read_json(base / "mastery.json", {})
    progress = read_json(base / "progress.json", {})
    queue = read_json(base / "review_queue.json", [])

    label_counter = Counter(str(row.get("final_label") or row.get("predicted_label", "")) for row in interactions)
    error_counter = Counter(row.get("final_label") or row.get("predicted_label", "") for row in errors)
    unmastered = [item for item in queue if item.get("status") in {"new", "reviewing"}]
    mastered = [item for item in queue if item.get("status") == "mastered"]

    print("【学生学情报告】")
    print(f"学生：{args.student}")
    print(f"学生总交互次数：{len(interactions)}")
    print(
        f"当前学习进度：{progress.get('current_subject', '')} / {progress.get('current_course', '')} / lesson {progress.get('current_lesson', '')}"
    )
    print("\n高频语法标签：")
    for label, count in label_counter.most_common(5):
        if label:
            print(f"- {label}: {count}")
    print("\n高频错误：")
    for label, count in error_counter.most_common(5):
        if label:
            print(f"- {label}: {count}")
    print(f"\n未掌握错误：{len(unmastered)}")
    print(f"已掌握错误：{len(mastered)}")
    print("\n最近 10 条错误：")
    for row in errors[-10:]:
        print(f"- {row.get('timestamp', '')} | {row.get('sentence', '')} | {row.get('diagnosis', '')}")
    print("\n掌握情况：")
    for label, item in sorted(mastery.items()):
        print(
            f"- {label}: level={item.get('mastery_level')} correct={item.get('correct_count')} errors={item.get('error_count')}"
        )
    suggestion = "先复习错误" if unmastered else "继续当前课"
    print(f"\n下一步建议：{suggestion}")


if __name__ == "__main__":
    main()
