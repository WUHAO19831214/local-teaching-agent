from __future__ import annotations

import csv
import json
import os
import sys
import uuid
from collections import Counter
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


app = Flask(__name__)
agent = LocalTeachingAgent()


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
