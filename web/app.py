from __future__ import annotations

import csv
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
from scripts.import_ocr_package import import_ocr_package


app = Flask(__name__)
agent = LocalTeachingAgent()
MATERIALS_DIR = PROJECT_ROOT / "data" / "materials"
JAPANESE_RE = re.compile(r"[\u3040-\u30ff\u3400-\u9fff]")
TEMP_SENTENCE_FIELDS = ["sentence", "meaning", "label", "pattern", "lesson", "source"]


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
    except Exception as exc:
        return jsonify({"error": str(exc)}), 400

    return jsonify(
        {
            "imported": True,
            "result": result,
            "materials": list_materials(),
            "message": "OCR/MD 资源导入成功。",
        }
    )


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
