from __future__ import annotations

import csv
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

from app.student_profile import (
    ERROR_LOG_FIELDS,
    append_csv_row,
    ensure_student_profile,
    has_error_diagnosis,
    now_iso,
    read_json,
    student_dir,
    update_mastery,
    update_progress,
    write_json,
)


def infer_error_type(diagnosis: str) -> str:
    if "助词" in diagnosis or "「を」" in diagnosis or "「へ」" in diagnosis or "「に」" in diagnosis:
        return "particle"
    if "过去" in diagnosis or "ました" in diagnosis:
        return "tense"
    return "grammar"


def next_review_time(review_count: int) -> str:
    minutes = 0 if review_count <= 0 else min(60 * 24, 10 * (2 ** max(review_count - 1, 0)))
    return (datetime.now(timezone.utc).astimezone() + timedelta(minutes=minutes)).isoformat(
        timespec="seconds"
    )


def record_error_if_needed(
    student_id: str,
    session_id: str,
    sentence: str,
    predicted_label: str,
    diagnosis: str,
    subject: str = "japanese",
    course: str = "minna_no_nihongo",
    lesson: str = "006",
    ann_label: str | None = None,
    final_label: str | None = None,
    final_diagnosis: str | None = None,
    archive_status: str = "safe",
    correct_sentence: str = "",
    source_sentence: str = "",
    question_id: str = "",
) -> dict[str, Any] | None:
    label_value = final_label or predicted_label
    diagnosis_value = final_diagnosis if final_diagnosis is not None else diagnosis
    if archive_status != "safe" or not has_error_diagnosis(diagnosis_value):
        return None

    ensure_student_profile(student_id, subject, course, lesson)
    timestamp = now_iso()
    error_id = str(uuid.uuid4())
    error_type = infer_error_type(diagnosis_value)

    append_csv_row(
        student_dir(student_id) / "error_log.csv",
        ERROR_LOG_FIELDS,
        {
            "timestamp": timestamp,
            "session_id": session_id,
            "sentence": sentence,
            "ann_label": ann_label or predicted_label,
            "final_label": label_value,
            "predicted_label": label_value,
            "diagnosis": diagnosis_value,
            "final_diagnosis": diagnosis_value,
            "error_type": error_type,
            "status": "new",
            "review_count": 0,
            "last_reviewed": "",
            "next_review_at": timestamp,
            "mastered_at": "",
        },
    )

    queue_path = student_dir(student_id) / "review_queue.json"
    queue = read_json(queue_path, [])
    review_item = {
        "error_id": error_id,
        "sentence": sentence,
        "correct_sentence": correct_sentence or suggest_correct_sentence(sentence, diagnosis_value),
        "source_sentence": source_sentence,
        "question_id": question_id,
        "label": label_value,
        "ann_label": ann_label or predicted_label,
        "diagnosis": diagnosis_value,
        "review_count": 0,
        "correct_review_count": 0,
        "next_review_at": timestamp,
        "status": "new",
        "created_at": timestamp,
        "last_reviewed": "",
        "mastered_at": "",
        "subject": subject,
        "course": course,
        "lesson": lesson,
    }
    queue.append(review_item)
    write_json(queue_path, queue)
    update_progress(student_id, subject, course, lesson, session_id)
    return review_item


def suggest_correct_sentence(sentence: str, diagnosis: str) -> str:
    if "何をしましたか" in diagnosis:
        return sentence.replace("何しましたか", "何をしましたか")
    if "京都へ行きます" in diagnosis:
        return sentence.replace("を行きます", "へ行きます").replace("を行きました", "へ行きました")
    if "学校へ行きます" in diagnosis:
        return sentence.replace("学校行きます", "学校へ行きます").replace("学校行きました", "学校へ行きました")
    return ""


def due_review_items(student_id: str) -> list[dict[str, Any]]:
    ensure_student_profile(student_id)
    queue = read_json(student_dir(student_id) / "review_queue.json", [])
    return [item for item in queue if item.get("status") in {"new", "reviewing"}]


def update_review_result(
    student_id: str,
    error_id: str,
    is_correct: bool,
    label: str,
    confidence: float,
    session_id: str,
    subject: str = "japanese",
    course: str = "minna_no_nihongo",
    lesson: str = "006",
) -> dict[str, Any] | None:
    ensure_student_profile(student_id, subject, course, lesson)
    queue_path = student_dir(student_id) / "review_queue.json"
    queue = read_json(queue_path, [])
    updated_item: dict[str, Any] | None = None
    for item in queue:
        if item.get("error_id") != error_id:
            continue
        item["review_count"] = int(item.get("review_count", 0)) + 1
        item["last_reviewed"] = now_iso()
        if is_correct:
            item["correct_review_count"] = int(item.get("correct_review_count", 0)) + 1
            if int(item.get("correct_review_count", 0)) >= 2:
                item["status"] = "mastered"
                item["mastered_at"] = now_iso()
                update_mastery(student_id, label, confidence, True, reviewed=True, mastered_increment=1)
            else:
                item["status"] = "reviewing"
                item["next_review_at"] = next_review_time(int(item.get("review_count", 0)))
                update_mastery(student_id, label, confidence, True, reviewed=True)
        else:
            item["correct_review_count"] = 0
            item["status"] = "reviewing"
            item["next_review_at"] = next_review_time(int(item.get("review_count", 0)))
            update_mastery(student_id, label, confidence, False, reviewed=True)
        updated_item = item
        break

    write_json(queue_path, queue)
    if updated_item is not None:
        sync_error_log_status(student_id, updated_item)
    update_progress(student_id, subject, course, lesson, session_id)
    return updated_item


def sync_error_log_status(student_id: str, review_item: dict[str, Any]) -> None:
    error_log_path = student_dir(student_id) / "error_log.csv"
    if not error_log_path.exists():
        return
    with error_log_path.open("r", encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))

    for row in reversed(rows):
        row_label = row.get("final_label") or row.get("predicted_label")
        if row.get("sentence") == review_item.get("sentence") and row_label == review_item.get("label"):
            row["status"] = review_item.get("status", row.get("status", ""))
            row["review_count"] = review_item.get("review_count", row.get("review_count", ""))
            row["last_reviewed"] = review_item.get("last_reviewed", row.get("last_reviewed", ""))
            row["next_review_at"] = review_item.get("next_review_at", row.get("next_review_at", ""))
            row["mastered_at"] = review_item.get("mastered_at", row.get("mastered_at", ""))
            break

    with error_log_path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=ERROR_LOG_FIELDS)
        writer.writeheader()
        writer.writerows(rows)
