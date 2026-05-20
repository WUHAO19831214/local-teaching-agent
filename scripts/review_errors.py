from __future__ import annotations

import argparse
import os
import sys
import uuid
from pathlib import Path

os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.local_agent import LocalTeachingAgent
from app.review_manager import due_review_items, update_review_result
from app.student_profile import ensure_student_profile, has_error_diagnosis, log_interaction


def main() -> None:
    parser = argparse.ArgumentParser(description="Review pending student errors.")
    parser.add_argument("--student", default="default_student")
    parser.add_argument("--subject", default="japanese")
    parser.add_argument("--course", default="minna_no_nihongo")
    parser.add_argument("--lesson", default="006")
    args = parser.parse_args()

    ensure_student_profile(args.student, args.subject, args.course, args.lesson)
    items = due_review_items(args.student)
    if not items:
        print("当前没有待复习错误。")
        return

    agent = LocalTeachingAgent()
    session_id = str(uuid.uuid4())
    stdin_lines = iter([line.strip() for line in sys.stdin if line.strip()]) if not sys.stdin.isatty() else None

    print(f"待复习错误数量：{len(items)}")
    for index, item in enumerate(items, start=1):
        print(f"\n[{index}/{len(items)}] 标签：{item.get('label', '')}")
        print(f"原错误句：{item.get('sentence', '')}")
        print(f"提示：{item.get('diagnosis', '')}")
        if item.get("correct_sentence"):
            print(f"可参考正确表达：{item.get('correct_sentence')}")

        if stdin_lines is not None:
            try:
                answer = next(stdin_lines)
            except StopIteration:
                print("非交互输入已用完，停止复习。")
                break
            print(f"你的重做：{answer}")
        else:
            answer = input("请重新输入正确句子> ").strip()

        if not answer:
            print("跳过本条。")
            continue

        result = agent.explain(answer, use_ollama=False)
        is_correct = (
            str(result.get("archive_status", "safe")) == "safe"
            and not has_error_diagnosis(str(result.get("final_diagnosis") or result.get("diagnosis") or ""))
        )
        log_interaction(
            student_id=args.student,
            session_id=session_id,
            sentence=answer,
            predicted_label=str(result["label"]),
            confidence=float(result["confidence"]),
            diagnosis=str(result["diagnosis"]),
            use_ollama=False,
            subject=args.subject,
            course=args.course,
            lesson=args.lesson,
            agent_response_summary="review_errors",
            update_mastery_stats=False,
            ann_label=str(result.get("ann_label") or result["label"]),
            ann_confidence=float(result.get("ann_confidence") or result["confidence"]),
            final_label=str(result.get("final_label") or result["label"]),
            final_diagnosis=str(result.get("final_diagnosis") or result["diagnosis"]),
            archive_status=str(result.get("archive_status") or "safe"),
            arbitration_reason=str(result.get("arbitration_reason") or ""),
            rule_diagnosis=str(result.get("rule_diagnosis") or result["diagnosis"]),
            gemma_suggested_label=str(result.get("gemma_suggested_label") or ""),
        )
        updated = update_review_result(
            student_id=args.student,
            error_id=str(item.get("error_id")),
            is_correct=is_correct,
            label=str(item.get("label") or result["label"]),
            confidence=float(result["confidence"]),
            session_id=session_id,
            subject=args.subject,
            course=args.course,
            lesson=args.lesson,
        )

        if is_correct and updated and updated.get("status") == "mastered":
            print("复习正确，已连续 2 次正确，标记为 mastered。")
        elif is_correct:
            print("复习正确，再正确 1 次即可标记 mastered。")
        else:
            print(f"仍需巩固：{result.get('final_diagnosis') or result['diagnosis']}")


if __name__ == "__main__":
    main()
