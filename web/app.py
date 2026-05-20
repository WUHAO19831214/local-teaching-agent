from __future__ import annotations

import csv
import contextlib
import io
import json
import os
import re
import sys
import uuid
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from flask import Flask, jsonify, render_template, request


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")

from app.local_agent import LocalTeachingAgent
from app.review_manager import record_error_if_needed
from app.student_profile import ensure_student_profile, log_interaction, read_json, student_dir
from gnn.build_learning_graph import build_learning_graph
from gnn.graph_recommender import recommend_next
from scripts.approve_training_samples import approve_samples
from scripts.import_ocr_package import import_ocr_package
from scripts.import_training_candidates import import_training_candidates
from scripts.train_ann import train_ann
from textbook_parser.parse_minna import structure_textbook


app = Flask(__name__)
agent = LocalTeachingAgent()
MATERIALS_DIR = PROJECT_ROOT / "data" / "materials"
REVIEW_DIR = PROJECT_ROOT / "data" / "review"
CANDIDATE_PATH = REVIEW_DIR / "candidate_training_samples.csv"
APPROVED_PATH = REVIEW_DIR / "approved_training_samples.csv"
TRAINING_PATH = PROJECT_ROOT / "data" / "training.csv"
LABEL_REGISTRY_PATH = PROJECT_ROOT / "data" / "label_registry.json"
JAPANESE_RE = re.compile(r"[\u3040-\u30ff\u3400-\u9fff]")
TEMP_SENTENCE_FIELDS = ["sentence", "meaning", "label", "pattern", "lesson", "source"]
CANDIDATE_FIELDS = [
    "text",
    "label",
    "pattern",
    "explanation",
    "lesson",
    "subject",
    "course",
    "source",
    "status",
]
APPROVED_FIELDS = CANDIDATE_FIELDS + ["approved_at"]


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    rows: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows


def read_csv_rows(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def write_csv_rows(path: Path, rows: list[dict[str, str]], preferred_fields: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = list(preferred_fields)
    for row in rows:
        for field in row:
            if field not in fields and not field.startswith("_"):
                fields.append(field)
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            writer.writerow({field: row.get(field, "") for field in fields})


def count_csv_rows(path: Path) -> int:
    return len(read_csv_rows(path))


def material_lesson_dir(subject: str, course: str, lesson: str) -> Path:
    lesson_value = lesson.removeprefix("lesson_")
    return MATERIALS_DIR / subject / course / f"lesson_{lesson_value}"


def list_materials() -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    for lesson_dir in sorted(MATERIALS_DIR.glob("*/*/lesson_*")):
        if not lesson_dir.is_dir():
            continue
        relative = lesson_dir.relative_to(MATERIALS_DIR)
        if len(relative.parts) != 3:
            continue
        subject, course, lesson_folder = relative.parts
        lesson = lesson_folder.removeprefix("lesson_")
        items.append(
            {
                "subject": subject,
                "course": course,
                "lesson": lesson,
                "path": str(lesson_dir),
                "has_source_md": (lesson_dir / "source.md").exists(),
                "vocabulary_count": count_csv_rows(lesson_dir / "vocabulary.csv"),
                "grammar_count": count_csv_rows(lesson_dir / "grammar.csv"),
                "sentences_count": count_csv_rows(lesson_dir / "sentences.csv"),
            }
        )
    return items


def material_detail(subject: str, course: str, lesson: str) -> dict[str, Any]:
    lesson_dir = material_lesson_dir(subject, course, lesson)
    if not lesson_dir.exists():
        raise FileNotFoundError(f"未找到教材资源：{subject}/{course}/lesson_{lesson}")

    source_path = lesson_dir / "source.md"
    source_excerpt = source_path.read_text(encoding="utf-8")[:1000] if source_path.exists() else ""
    return {
        "material": read_json(lesson_dir / "material.json", {}),
        "source_excerpt": source_excerpt,
        "vocabulary_count": count_csv_rows(lesson_dir / "vocabulary.csv"),
        "grammar_count": count_csv_rows(lesson_dir / "grammar.csv"),
        "sentences_count": count_csv_rows(lesson_dir / "sentences.csv"),
    }


def now_stamp() -> str:
    return datetime.now(timezone.utc).astimezone().strftime("%Y%m%d_%H%M%S")


def now_iso() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def audit_event(action: str, detail: dict[str, Any]) -> None:
    REVIEW_DIR.mkdir(parents=True, exist_ok=True)
    event = {
        "time": now_iso(),
        "action": action,
        "detail": detail,
    }
    with (REVIEW_DIR / "training_review_audit.jsonl").open("a", encoding="utf-8") as file:
        file.write(json.dumps(event, ensure_ascii=False) + "\n")


def normalize_candidate(row: dict[str, str]) -> dict[str, str]:
    normalized = {field: str(row.get(field, "") or "").strip() for field in CANDIDATE_FIELDS}
    normalized["status"] = normalized["status"] or "pending"
    normalized["subject"] = normalized["subject"] or "japanese"
    normalized["course"] = normalized["course"] or "minna_no_nihongo"
    normalized["lesson"] = normalized["lesson"] or "006"
    for field, value in row.items():
        if field not in normalized:
            normalized[field] = str(value or "")
    return normalized


def read_candidates() -> list[dict[str, str]]:
    return [normalize_candidate(row) for row in read_csv_rows(CANDIDATE_PATH)]


def save_candidates(rows: list[dict[str, str]]) -> None:
    write_csv_rows(CANDIDATE_PATH, rows, CANDIDATE_FIELDS)


def row_key(row: dict[str, str]) -> tuple[str, str]:
    return row.get("text", "").strip(), row.get("label", "").strip()


def candidate_response(rows: list[dict[str, str]] | None = None) -> list[dict[str, str]]:
    result = []
    for index, row in enumerate(rows if rows is not None else read_candidates()):
        item = dict(row)
        item["_index"] = str(index)
        result.append(item)
    return result


def registry_labels() -> set[str]:
    return {item.get("label", "") for item in read_label_registry() if item.get("label", "")}


def read_label_registry() -> list[dict[str, Any]]:
    if not LABEL_REGISTRY_PATH.exists():
        return []
    data = json.loads(LABEL_REGISTRY_PATH.read_text(encoding="utf-8") or "[]")
    return data if isinstance(data, list) else []


def save_label_registry(rows: list[dict[str, Any]]) -> None:
    LABEL_REGISTRY_PATH.parent.mkdir(parents=True, exist_ok=True)
    LABEL_REGISTRY_PATH.write_text(
        json.dumps(rows, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def append_approved(row: dict[str, str]) -> bool:
    approved_rows = read_csv_rows(APPROVED_PATH)
    existing = {row_key(item) for item in approved_rows}
    if row_key(row) in existing:
        return False
    approved = normalize_candidate(row)
    approved["status"] = "approved"
    approved["approved_at"] = now_iso()
    approved_rows.append(approved)
    write_csv_rows(APPROVED_PATH, approved_rows, APPROVED_FIELDS)
    return True


def candidate_index(payload: dict[str, Any], rows: list[dict[str, str]]) -> int:
    index = payload.get("index", payload.get("_index"))
    try:
        value = int(index)
    except (TypeError, ValueError):
        raise ValueError("候选样本行号无效。")
    if value < 0 or value >= len(rows):
        raise ValueError("候选样本行号超出范围。")
    return value


def validate_candidate_payload(payload: dict[str, Any], rows: list[dict[str, str]], skip_index: int | None = None) -> dict[str, str]:
    row = normalize_candidate({field: str(payload.get(field) or "") for field in CANDIDATE_FIELDS})
    missing = [field for field in ("text", "label", "pattern", "explanation") if not row[field]]
    if missing:
        raise ValueError(f"必填字段为空：{', '.join(missing)}")
    key = row_key(row)
    for index, existing in enumerate(rows):
        if skip_index is not None and index == skip_index:
            continue
        if row_key(existing) == key:
            raise ValueError("不允许重复 text + label。")
    return row


def training_keys() -> set[tuple[str, str]]:
    return {
        (row.get("text", "").strip(), row.get("label", "").strip())
        for row in read_csv_rows(TRAINING_PATH)
        if row.get("text", "").strip() and row.get("label", "").strip()
    }


def append_temp_sentences(csv_path: Path, rows: list[dict[str, str]]) -> None:
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    exists = csv_path.exists()
    with csv_path.open("a", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=TEMP_SENTENCE_FIELDS)
        if not exists:
            writer.writeheader()
        writer.writerows(rows)


def build_student_report(student_id: str) -> dict[str, Any]:
    ensure_student_profile(student_id)
    base = student_dir(student_id)
    progress = read_json(base / "progress.json", {})
    mastery = read_json(base / "mastery.json", {})
    interactions = read_jsonl(base / "interaction_log.jsonl")
    errors = read_csv_rows(base / "error_log.csv")
    review_queue = read_json(base / "review_queue.json", [])
    active_reviews = [item for item in review_queue if item.get("status") in {"new", "reviewing"}]

    error_counter = Counter(row.get("predicted_label", "") for row in errors if row.get("predicted_label"))
    mastery_summary = {
        "total_interactions": len(interactions),
        "high_frequency_errors": [
            {"label": label, "count": count} for label, count in error_counter.most_common(5)
        ],
        "active_error_count": len(active_reviews),
        "mastered_error_count": len([item for item in review_queue if item.get("status") == "mastered"]),
        "next_suggestion": "先复习错误" if active_reviews else "继续当前课",
        "labels": mastery,
    }

    return {
        "progress": progress,
        "mastery_summary": mastery_summary,
        "recent_errors": errors[-10:],
        "review_queue": review_queue,
    }


def build_graph_summary(student_id: str) -> dict[str, Any]:
    graph = build_learning_graph(student_id)
    recommendations = recommend_next(student_id)
    nodes = graph.get("nodes", [])
    return {
        "node_count": graph.get("node_count", 0),
        "edge_count": graph.get("edge_count", 0),
        "knowledge_count": len([node for node in nodes if node.get("node_type") == "knowledge"]),
        "error_count": len([node for node in nodes if node.get("node_type") == "error"]),
        "top_risk_knowledge": recommendations.get("top_risk_knowledge", [])[:5],
        "recommendations": recommendations.get("recommendations", []),
    }


@app.get("/")
def index():
    return render_template("index.html")


@app.post("/api/analyze")
def analyze():
    payload = request.get_json(force=True) or {}
    student_id = str(payload.get("student_id") or "default_student")
    subject = str(payload.get("subject") or "japanese")
    course = str(payload.get("course") or "minna_no_nihongo")
    lesson = str(payload.get("lesson") or "006")
    sentence = str(payload.get("sentence") or "").strip()
    use_ollama = bool(payload.get("use_ollama"))

    if not sentence:
        return jsonify({"error": "请输入日语句子。"}), 400

    ensure_student_profile(student_id, subject, course, lesson)
    result = agent.explain(sentence, use_ollama=use_ollama)
    session_id = str(uuid.uuid4())
    gemma = result.get("gemma") or ""

    log_interaction(
        student_id=student_id,
        session_id=session_id,
        sentence=str(result["sentence"]),
        predicted_label=str(result["label"]),
        confidence=float(result["confidence"]),
        diagnosis=str(result["diagnosis"]),
        use_ollama=use_ollama and bool(gemma),
        subject=subject,
        course=course,
        lesson=lesson,
        agent_response_summary=str(gemma)[:300],
    )
    record_error_if_needed(
        student_id=student_id,
        session_id=session_id,
        sentence=str(result["sentence"]),
        predicted_label=str(result["label"]),
        diagnosis=str(result["diagnosis"]),
        subject=subject,
        course=course,
        lesson=lesson,
    )

    return jsonify(
        {
            "sentence": result["sentence"],
            "label": result["label"],
            "confidence": result["confidence"],
            "explanation": result["explanation"],
            "diagnosis": result["diagnosis"],
            "gemma": gemma or ("Gemma 未返回内容，当前结果来自 ANN + 规则诊断。" if use_ollama else ""),
            "student_report": build_student_report(student_id),
        }
    )


@app.get("/api/student_report")
def student_report():
    student_id = request.args.get("student_id", "default_student")
    return jsonify(build_student_report(student_id))


@app.get("/api/graph_summary")
def graph_summary():
    student_id = request.args.get("student_id", "default_student")
    return jsonify(build_graph_summary(student_id))


@app.get("/api/materials")
def materials():
    return jsonify(list_materials())


@app.get("/api/material_detail")
def material_detail_api():
    subject = request.args.get("subject", "japanese")
    course = request.args.get("course", "minna_no_nihongo")
    lesson = request.args.get("lesson", "006")
    try:
        return jsonify(material_detail(subject, course, lesson))
    except FileNotFoundError as exc:
        return jsonify({"error": str(exc)}), 404


@app.post("/api/save_temp_resource")
def save_temp_resource():
    payload = request.get_json(force=True) or {}
    subject = str(payload.get("subject") or "japanese")
    course = str(payload.get("course") or "minna_no_nihongo")
    lesson = str(payload.get("lesson") or "006").removeprefix("lesson_")
    content = str(payload.get("content") or "").strip()
    if not content:
        return jsonify({"error": "请粘贴临时补充练习材料。"}), 400

    lesson_dir = material_lesson_dir(subject, course, lesson)
    temp_dir = lesson_dir / "temp_resources"
    temp_dir.mkdir(parents=True, exist_ok=True)
    temp_path = temp_dir / f"temp_{now_stamp()}.md"
    temp_path.write_text(content + "\n", encoding="utf-8")

    rows: list[dict[str, str]] = []
    for line in content.splitlines():
        sentence = line.strip()
        if sentence and JAPANESE_RE.search(sentence):
            rows.append(
                {
                    "sentence": sentence,
                    "meaning": "",
                    "label": "",
                    "pattern": "",
                    "lesson": lesson,
                    "source": str(temp_path.relative_to(lesson_dir)),
                }
            )
    append_temp_sentences(lesson_dir / "temp_sentences.csv", rows)

    return jsonify(
        {
            "saved": True,
            "path": str(temp_path),
            "sentence_count": len(rows),
            "message": "临时资源已保存，句子样本需老师审核后才能进入训练集。",
        }
    )


@app.post("/api/import_material_path")
def import_material_path():
    payload = request.get_json(force=True) or {}
    source_path = str(payload.get("source_path") or "").strip()
    subject = str(payload.get("subject") or "japanese")
    course = str(payload.get("course") or "minna_no_nihongo")
    lesson = str(payload.get("lesson") or "006").removeprefix("lesson_")

    if not source_path:
        return jsonify({"error": "请输入本机 OCR/教材目录路径。"}), 400
    source = Path(source_path).expanduser()
    if not source.exists() or not source.is_dir():
        return jsonify({"error": f"本机路径不存在或不是目录：{source_path}"}), 400
    if not list(source.glob("*.md")):
        return jsonify({"error": "目录中未找到 .md 文件，无法导入。"}), 400

    try:
        result = import_ocr_package(source, subject, course, lesson)
        structured_result = structure_textbook(source, subject, course, lesson)
        candidate_import = import_training_candidates(subject, course, lesson)
    except Exception as exc:
        return jsonify({"error": str(exc)}), 400

    return jsonify(
        {
            "imported": True,
            "result": result,
            "structured_target": structured_result["target"],
            "candidate_import": candidate_import,
            "materials": list_materials(),
            "message": "OCR/MD 资源导入成功。",
        }
    )


@app.get("/api/training_candidates")
def training_candidates():
    return jsonify(
        {
            "candidates": candidate_response(),
            "label_registry": read_label_registry(),
        }
    )


@app.post("/api/training_candidate")
def add_training_candidate():
    payload = request.get_json(force=True) or {}
    rows = read_candidates()
    try:
        row = validate_candidate_payload(payload, rows)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    row["status"] = "pending"
    rows.append(row)
    save_candidates(rows)
    label_known = row["label"] in registry_labels()
    audit_event("candidate_added", {"text": row["text"], "label": row["label"]})
    return jsonify(
        {
            "saved": True,
            "label_known": label_known,
            "warning": "" if label_known else "这是新标签，建议先加入标签字典。",
            "candidates": candidate_response(rows),
        }
    )


@app.post("/api/update_training_candidate")
def update_training_candidate():
    payload = request.get_json(force=True) or {}
    rows = read_candidates()
    try:
        index = candidate_index(payload, rows)
        updated = validate_candidate_payload(payload, rows, skip_index=index)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    updated["status"] = rows[index].get("status", "pending")
    rows[index].update(updated)
    save_candidates(rows)
    audit_event("candidate_updated", {"index": index, "text": updated["text"], "label": updated["label"]})
    return jsonify({"updated": True, "candidates": candidate_response(rows)})


@app.post("/api/approve_training_candidate")
def approve_training_candidate():
    payload = request.get_json(force=True) or {}
    rows = read_candidates()
    try:
        index = candidate_index(payload, rows)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    rows[index]["status"] = "approved"
    appended = append_approved(rows[index])
    save_candidates(rows)
    audit_event(
        "candidate_approved",
        {"index": index, "text": rows[index].get("text", ""), "label": rows[index].get("label", "")},
    )
    return jsonify({"approved": True, "appended_to_approved": appended, "candidates": candidate_response(rows)})


@app.post("/api/ignore_training_candidate")
def ignore_training_candidate():
    payload = request.get_json(force=True) or {}
    rows = read_candidates()
    try:
        index = candidate_index(payload, rows)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    rows[index]["status"] = "ignored"
    save_candidates(rows)
    audit_event(
        "candidate_ignored",
        {"index": index, "text": rows[index].get("text", ""), "label": rows[index].get("label", "")},
    )
    return jsonify({"ignored": True, "candidates": candidate_response(rows)})


@app.post("/api/delete_training_candidate")
def delete_training_candidate():
    payload = request.get_json(force=True) or {}
    rows = read_candidates()
    try:
        index = candidate_index(payload, rows)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    removed = rows.pop(index)
    save_candidates(rows)
    audit_event(
        "candidate_deleted",
        {"index": index, "text": removed.get("text", ""), "label": removed.get("label", "")},
    )
    return jsonify({"deleted": True, "candidates": candidate_response(rows)})


@app.post("/api/approve_all_candidates")
def approve_all_candidates():
    rows = read_candidates()
    approved_count = 0
    for row in rows:
        if row.get("status", "pending") != "pending":
            continue
        row["status"] = "approved"
        append_approved(row)
        approved_count += 1
    save_candidates(rows)
    audit_event("candidates_approved_all", {"approved_count": approved_count})
    return jsonify({"approved_count": approved_count, "candidates": candidate_response(rows)})


@app.post("/api/apply_approved_training")
def apply_approved_training():
    result = approve_samples(APPROVED_PATH, TRAINING_PATH)
    applied_keys = training_keys()

    candidates = read_candidates()
    for row in candidates:
        if row.get("status") == "approved" and row_key(row) in applied_keys:
            row["status"] = "applied"
    save_candidates(candidates)

    approved_rows = read_csv_rows(APPROVED_PATH)
    for row in approved_rows:
        if row_key(row) in applied_keys:
            row["status"] = "applied"
    write_csv_rows(APPROVED_PATH, approved_rows, APPROVED_FIELDS)

    audit_event("approved_applied_to_training", result)
    return jsonify({"applied": True, "result": result, "candidates": candidate_response(candidates)})


@app.post("/api/retrain_ann")
def retrain_ann_api():
    global agent
    stdout = io.StringIO()
    stderr = io.StringIO()
    try:
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            result = train_ann()
        agent = LocalTeachingAgent()
    except Exception as exc:
        return (
            jsonify(
                {
                    "trained": False,
                    "error": str(exc),
                    "log": (stdout.getvalue() + stderr.getvalue())[-3000:],
                }
            ),
            500,
        )

    log = stdout.getvalue() + stderr.getvalue()
    audit_event("ann_retrained", result)
    return jsonify(
        {
            "trained": True,
            "result": result,
            "log": log[-3000:] or "ANN training complete.",
        }
    )


@app.get("/api/label_registry")
def label_registry_api():
    return jsonify({"labels": read_label_registry()})


@app.post("/api/label_registry")
def upsert_label_registry():
    payload = request.get_json(force=True) or {}
    label = str(payload.get("label") or "").strip()
    pattern = str(payload.get("pattern") or "").strip()
    description = str(payload.get("description") or "").strip()
    subject = str(payload.get("subject") or "japanese").strip() or "japanese"
    course = str(payload.get("course") or "minna_no_nihongo").strip() or "minna_no_nihongo"
    examples_value = payload.get("examples", [])
    if isinstance(examples_value, str):
        examples = [line.strip() for line in examples_value.splitlines() if line.strip()]
    else:
        examples = [str(item).strip() for item in examples_value if str(item).strip()]

    if not label or not pattern or not description:
        return jsonify({"error": "label、pattern、description 不能为空。"}), 400

    rows = read_label_registry()
    item = {
        "label": label,
        "pattern": pattern,
        "description": description,
        "subject": subject,
        "course": course,
        "examples": examples,
    }
    updated = False
    for index, existing in enumerate(rows):
        if existing.get("label") == label:
            rows[index] = item
            updated = True
            break
    if not updated:
        rows.append(item)
    rows.sort(key=lambda row: row.get("label", ""))
    save_label_registry(rows)
    audit_event("label_registry_upserted", {"label": label, "updated": updated})
    return jsonify({"saved": True, "updated": updated, "labels": rows})


@app.post("/api/review")
def review_placeholder():
    return jsonify(
        {
            "status": "reserved",
            "message": "复习提交接口已预留。当前请使用 python scripts/review_errors.py --student default_student。",
        }
    )


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=7860, debug=False)
