from __future__ import annotations

import csv
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.diagnosis_arbitrator import append_diagnosis_conflict


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
STUDENTS_DIR = DATA_DIR / "students"
NO_ERROR_DIAGNOSIS = "未发现明显基础错误。"

ERROR_LOG_FIELDS = [
    "timestamp",
    "session_id",
    "sentence",
    "ann_label",
    "final_label",
    "predicted_label",
    "diagnosis",
    "final_diagnosis",
    "error_type",
    "status",
    "review_count",
    "last_reviewed",
    "next_review_at",
    "mastered_at",
]


def now_iso() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def has_error_diagnosis(diagnosis: str | None) -> bool:
    if not diagnosis:
        return False
    return diagnosis.strip() != NO_ERROR_DIAGNOSIS


def student_dir(student_id: str) -> Path:
    return STUDENTS_DIR / student_id


def default_profile(
    student_id: str,
    subject: str = "japanese",
    course: str = "minna_no_nihongo",
    lesson: str = "006",
) -> dict[str, Any]:
    return {
        "student_id": student_id,
        "name": student_id,
        "created_at": now_iso(),
        "current_subject": subject,
        "current_course": course,
        "current_lesson": lesson,
    }


def default_progress(
    subject: str = "japanese",
    course: str = "minna_no_nihongo",
    lesson: str = "006",
) -> dict[str, Any]:
    return {
        "current_subject": subject,
        "current_course": course,
        "current_lesson": lesson,
        "last_session_id": "",
        "last_studied_at": "",
        "completed_lessons": [],
        "active_error_count": 0,
        "next_recommended_labels": [],
    }


def ensure_student_profile(
    student_id: str,
    subject: str = "japanese",
    course: str = "minna_no_nihongo",
    lesson: str = "006",
) -> Path:
    path = student_dir(student_id)
    path.mkdir(parents=True, exist_ok=True)

    profile_path = path / "profile.json"
    if not profile_path.exists():
        write_json(profile_path, default_profile(student_id, subject, course, lesson))

    progress_path = path / "progress.json"
    if not progress_path.exists():
        write_json(progress_path, default_progress(subject, course, lesson))

    mastery_path = path / "mastery.json"
    if not mastery_path.exists():
        write_json(mastery_path, {})

    review_queue_path = path / "review_queue.json"
    if not review_queue_path.exists():
        write_json(review_queue_path, [])

    error_log_path = path / "error_log.csv"
    if not error_log_path.exists():
        with error_log_path.open("w", encoding="utf-8", newline="") as file:
            csv.DictWriter(file, fieldnames=ERROR_LOG_FIELDS).writeheader()

    interaction_log_path = path / "interaction_log.jsonl"
    if not interaction_log_path.exists():
        interaction_log_path.touch()

    return path


def read_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return default


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def append_jsonl(path: Path, record: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as file:
        file.write(json.dumps(record, ensure_ascii=False) + "\n")


def read_csv_rows(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def append_csv_row(path: Path, fieldnames: list[str], row: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        with path.open("r", encoding="utf-8", newline="") as existing_file:
            reader = csv.DictReader(existing_file)
            existing_fields = list(reader.fieldnames or [])
            existing_rows = list(reader)
        if existing_fields and existing_fields != fieldnames:
            merged_fields = list(fieldnames)
            for field in existing_fields:
                if field not in merged_fields:
                    merged_fields.append(field)
            with path.open("w", encoding="utf-8", newline="") as rewrite_file:
                writer = csv.DictWriter(rewrite_file, fieldnames=merged_fields)
                writer.writeheader()
                writer.writerows(existing_rows)
            fieldnames = merged_fields
    exists = path.exists()
    with path.open("a", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        if not exists:
            writer.writeheader()
        writer.writerow({field: row.get(field, "") for field in fieldnames})


def update_mastery(
    student_id: str,
    label: str,
    confidence: float,
    is_correct_input: bool,
    reviewed: bool = False,
    mastered_increment: int = 0,
) -> dict[str, Any]:
    ensure_student_profile(student_id)
    path = student_dir(student_id) / "mastery.json"
    mastery = read_json(path, {})
    item = mastery.get(label) or {
        "total_count": 0,
        "correct_count": 0,
        "error_count": 0,
        "review_count": 0,
        "mastered_count": 0,
        "avg_confidence": 0.0,
        "mastery_level": 0,
        "last_seen": "",
    }

    old_total = int(item.get("total_count", 0))
    item["total_count"] = old_total + 1
    item["avg_confidence"] = round(
        ((float(item.get("avg_confidence", 0.0)) * old_total) + confidence) / item["total_count"],
        4,
    )
    if is_correct_input:
        item["correct_count"] = int(item.get("correct_count", 0)) + 1
    else:
        item["error_count"] = int(item.get("error_count", 0)) + 1
    if reviewed:
        item["review_count"] = int(item.get("review_count", 0)) + 1
    if mastered_increment:
        item["mastered_count"] = int(item.get("mastered_count", 0)) + mastered_increment
    item["last_seen"] = now_iso()

    correct_count = int(item.get("correct_count", 0))
    error_count = int(item.get("error_count", 0))
    review_count = int(item.get("review_count", 0))
    mastered_count = int(item.get("mastered_count", 0))
    if mastered_count >= 1 or (correct_count >= 4 and error_count == 0):
        level = 5
    elif correct_count >= 3 and error_count <= 1:
        level = 4
    elif review_count > 0:
        level = 3
    elif error_count > 0:
        level = 2
    elif correct_count > 0:
        level = 1
    else:
        level = 0
    item["mastery_level"] = level

    mastery[label] = item
    write_json(path, mastery)
    return item


def update_progress(
    student_id: str,
    subject: str,
    course: str,
    lesson: str,
    session_id: str,
) -> dict[str, Any]:
    ensure_student_profile(student_id, subject, course, lesson)
    progress_path = student_dir(student_id) / "progress.json"
    progress = read_json(progress_path, default_progress(subject, course, lesson))
    progress["current_subject"] = subject
    progress["current_course"] = course
    progress["current_lesson"] = lesson
    progress["last_session_id"] = session_id
    progress["last_studied_at"] = now_iso()

    review_queue = read_json(student_dir(student_id) / "review_queue.json", [])
    active_errors = [item for item in review_queue if item.get("status") in {"new", "reviewing"}]
    progress["active_error_count"] = len(active_errors)

    label_counts: dict[str, int] = {}
    for item in active_errors:
        label = item.get("label", "")
        if label:
            label_counts[label] = label_counts.get(label, 0) + 1
    progress["next_recommended_labels"] = [
        label for label, _ in sorted(label_counts.items(), key=lambda pair: pair[1], reverse=True)[:3]
    ]
    write_json(progress_path, progress)
    return progress


def log_interaction(
    student_id: str,
    session_id: str,
    sentence: str,
    predicted_label: str,
    confidence: float,
    diagnosis: str,
    use_ollama: bool,
    subject: str,
    course: str,
    lesson: str,
    agent_response_summary: str = "",
    update_mastery_stats: bool = True,
    ann_label: str | None = None,
    ann_confidence: float | None = None,
    final_label: str | None = None,
    final_diagnosis: str | None = None,
    archive_status: str = "safe",
    arbitration_reason: str = "",
    rule_diagnosis: str = "",
    gemma_suggested_label: str = "",
    exercise_mode: str = "",
    exercise_prompt: str = "",
    expected_answer: str = "",
    source_sentence: str = "",
    source_lesson: str = "",
    target_label: str = "",
    target_pattern: str = "",
    answer_exact_match: bool | None = None,
) -> dict[str, Any]:
    ensure_student_profile(student_id, subject, course, lesson)
    ann_label_value = ann_label or predicted_label
    final_label_value = final_label or predicted_label
    final_diagnosis_value = final_diagnosis if final_diagnosis is not None else diagnosis
    is_correct_input = not has_error_diagnosis(final_diagnosis_value)
    record = {
        "timestamp": now_iso(),
        "session_id": session_id,
        "student_id": student_id,
        "sentence": sentence,
        "ann_label": ann_label_value,
        "ann_confidence": ann_confidence if ann_confidence is not None else confidence,
        "predicted_label": ann_label_value,
        "confidence": confidence,
        "rule_diagnosis": rule_diagnosis or diagnosis,
        "diagnosis": final_diagnosis_value,
        "final_label": final_label_value,
        "final_diagnosis": final_diagnosis_value,
        "archive_status": archive_status,
        "arbitration_reason": arbitration_reason,
        "gemma_suggested_label": gemma_suggested_label,
        "exercise_mode": exercise_mode,
        "exercise_prompt": exercise_prompt,
        "expected_answer": expected_answer,
        "source_sentence": source_sentence,
        "source_lesson": source_lesson,
        "target_label": target_label,
        "target_pattern": target_pattern,
        "answer_exact_match": answer_exact_match,
        "is_correct_input": is_correct_input,
        "use_ollama": use_ollama,
        "subject": subject,
        "course": course,
        "lesson": lesson,
        "agent_response_summary": agent_response_summary,
    }
    append_jsonl(student_dir(student_id) / "interaction_log.jsonl", record)
    append_jsonl(DATA_DIR / "sessions" / f"{session_id}.jsonl", record)
    if archive_status != "safe":
        append_diagnosis_conflict(
            {
                "sentence": sentence,
                "ann_label": ann_label_value,
                "ann_confidence": ann_confidence if ann_confidence is not None else confidence,
                "rule_diagnosis": rule_diagnosis or diagnosis,
                "gemma_suggested_label": gemma_suggested_label,
                "final_label": final_label_value,
                "reason": arbitration_reason,
            }
        )
    elif update_mastery_stats:
        update_mastery(student_id, final_label_value, confidence, is_correct_input)
    update_progress(student_id, subject, course, lesson, session_id)
    return record
