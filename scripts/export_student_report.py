from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.student_profile import ensure_student_profile, read_json, student_dir


def read_jsonl(path: Path) -> list[dict[str, object]]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def read_csv(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def main() -> None:
    parser = argparse.ArgumentParser(description="Export student report.")
    parser.add_argument("--student", default="default_student")
    parser.add_argument("--format", choices=["md"], default="md")
    args = parser.parse_args()

    ensure_student_profile(args.student)
    base = student_dir(args.student)
    profile = read_json(base / "profile.json", {})
    progress = read_json(base / "progress.json", {})
    mastery = read_json(base / "mastery.json", {})
    queue = read_json(base / "review_queue.json", [])
    errors = read_csv(base / "error_log.csv")
    interactions = read_jsonl(base / "interaction_log.jsonl")
    unmastered = [item for item in queue if item.get("status") in {"new", "reviewing"}]
    mastered = [item for item in queue if item.get("status") == "mastered"]

    lines = [
        f"# 学情报告：{args.student}",
        "",
        "## 学生基本信息",
        f"- student_id: {profile.get('student_id', args.student)}",
        f"- name: {profile.get('name', args.student)}",
        f"- created_at: {profile.get('created_at', '')}",
        f"- total_interactions: {len(interactions)}",
        "",
        "## 学习进度",
        f"- current_subject: {progress.get('current_subject', '')}",
        f"- current_course: {progress.get('current_course', '')}",
        f"- current_lesson: {progress.get('current_lesson', '')}",
        f"- last_studied_at: {progress.get('last_studied_at', '')}",
        f"- active_error_count: {progress.get('active_error_count', 0)}",
        "",
        "## 掌握情况",
    ]
    for label, item in sorted(mastery.items()):
        lines.append(
            f"- {label}: level={item.get('mastery_level')} correct={item.get('correct_count')} errors={item.get('error_count')} reviews={item.get('review_count')}"
        )

    lines.extend(["", "## 错误清单"])
    for item in unmastered:
        lines.append(f"- {item.get('sentence', '')} | {item.get('label', '')} | {item.get('diagnosis', '')}")

    lines.extend(["", "## 已掌握清单"])
    for item in mastered:
        lines.append(f"- {item.get('sentence', '')} | {item.get('label', '')} | mastered_at={item.get('mastered_at', '')}")

    lines.extend(["", "## 最近 10 条错误"])
    for row in errors[-10:]:
        lines.append(f"- {row.get('timestamp', '')} | {row.get('sentence', '')} | {row.get('diagnosis', '')}")

    suggestion = "先复习错误" if unmastered else "继续当前课"
    lines.extend(["", "## 下一步建议", f"- {suggestion}", ""])

    output_path = base / "report.md"
    output_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"Exported: {output_path}")


if __name__ == "__main__":
    main()
