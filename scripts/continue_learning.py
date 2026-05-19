from __future__ import annotations

import argparse
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.student_profile import ensure_student_profile, read_json, student_dir


def main() -> None:
    parser = argparse.ArgumentParser(description="Show where to continue learning.")
    parser.add_argument("--student", default="default_student")
    args = parser.parse_args()

    ensure_student_profile(args.student)
    base = student_dir(args.student)
    progress = read_json(base / "progress.json", {})
    mastery = read_json(base / "mastery.json", {})
    queue = read_json(base / "review_queue.json", [])
    active_errors = [item for item in queue if item.get("status") in {"new", "reviewing"}]
    weak_labels = sorted(
        mastery.items(),
        key=lambda pair: (int(pair[1].get("mastery_level", 0)), -int(pair[1].get("error_count", 0))),
    )[:3]

    print("【学习进度续接】")
    print(
        f"当前位置：{progress.get('current_subject', '')} / {progress.get('current_course', '')} / lesson {progress.get('current_lesson', '')}"
    )
    print(f"最近一次学习时间：{progress.get('last_studied_at') or '暂无记录'}")
    print("当前最需要巩固的 3 个标签：")
    if weak_labels:
        for label, item in weak_labels:
            print(f"- {label}: mastery_level={item.get('mastery_level')} error_count={item.get('error_count')}")
    else:
        print("- 暂无")
    print(f"当前未掌握错误数量：{len(active_errors)}")

    if active_errors:
        suggestion = "先复习错误"
    elif progress.get("current_lesson"):
        suggestion = "继续当前课"
    else:
        suggestion = "进入下一课"
    print(f"建议下一步：{suggestion}")


if __name__ == "__main__":
    main()
