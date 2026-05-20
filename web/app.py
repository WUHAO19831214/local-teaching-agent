from __future__ import annotations

import csv
import contextlib
import io
import json
import os
import re
import subprocess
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
from app.diagnosis_arbitrator import CONFLICT_FIELDS, CONFLICT_PATH
from app.review_manager import record_error_if_needed
from app.student_profile import ensure_student_profile, log_interaction, read_json, student_dir
from gnn.build_learning_graph import build_learning_graph
from gnn.graph_recommender import recommend_next
from gnn.graph_schema import PREREQUISITES
from scripts.approve_training_samples import approve_samples
from scripts.incremental_import_knowledge import incremental_import_knowledge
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
GRAPHS_DIR = PROJECT_ROOT / "data" / "graphs"
JAPANESE_RE = re.compile(r"[\u3040-\u30ff\u3400-\u9fff]")
TEMP_SENTENCE_FIELDS = ["sentence", "meaning", "label", "pattern", "lesson", "source"]
CANDIDATE_FIELDS = [
    "timestamp",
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
CONFLICT_STATUS_VALUES = {"approved", "ignored", "needs_more_review"}

NORMALIZATION_RULES = [
    {
        "checks_any": ("にいます", "にあります"),
        "label": "存在句",
        "pattern": "場所にNがいます/あります",
        "explanation": "表示某人或某物在某地。",
    },
    {
        "checks": ("じゃありません",),
        "label": "名词否定",
        "pattern": "NはNじゃありません",
        "explanation": "表示“不是……”。",
    },
    {
        "checks": ("ませんか",),
        "label": "动词ませんか",
        "pattern": "Vませんか",
        "explanation": "表示邀请对方一起做某事。",
    },
    {
        "checks": ("ましょう",),
        "label": "动词ましょう",
        "pattern": "Vましょう",
        "explanation": "表示提议一起做某事。",
    },
    {
        "checks": ("何を", "しましたか"),
        "label": "过去式疑问句",
        "pattern": "何をしましたか",
        "explanation": "询问过去做了什么。",
    },
    {
        "checks": ("ました",),
        "label": "过去式",
        "pattern": "Vました",
        "explanation": "表示过去发生的动作。",
    },
    {
        "checks_any": ("へ行きます", "に行きます"),
        "label": "地点へ行きます",
        "pattern": "場所へ行きます",
        "explanation": "表示去某地。",
    },
    {
        "checks": ("で", "ます"),
        "label": "地点で动词",
        "pattern": "場所でVます",
        "explanation": "表示动作发生的地点。",
    },
    {
        "checks": ("をします",),
        "label": "名词をします",
        "pattern": "Nをします",
        "explanation": "表示进行某项活动。",
    },
    {
        "checks": ("を", "ます"),
        "label": "名词を动词",
        "pattern": "NをVます",
        "explanation": "「を」表示动作对象。",
    },
]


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
    indexed_rows = []
    for index, row in enumerate(rows if rows is not None else read_candidates()):
        item = dict(row)
        item["_index"] = str(index)
        indexed_rows.append(item)
    indexed_rows.sort(key=lambda item: item.get("timestamp", ""), reverse=True)
    return indexed_rows


def normalize_conflict(row: dict[str, str]) -> dict[str, str]:
    normalized = {field: str(row.get(field, "") or "").strip() for field in CONFLICT_FIELDS}
    normalized["status"] = normalized["status"] or "pending"
    return normalized


def read_diagnosis_conflicts() -> list[dict[str, str]]:
    return [normalize_conflict(row) for row in read_csv_rows(CONFLICT_PATH)]


def save_diagnosis_conflicts(rows: list[dict[str, str]]) -> None:
    write_csv_rows(CONFLICT_PATH, rows, CONFLICT_FIELDS)


def conflict_response(rows: list[dict[str, str]] | None = None) -> list[dict[str, str]]:
    source_rows = rows if rows is not None else read_diagnosis_conflicts()
    indexed_rows: list[dict[str, str]] = []
    for index, row in enumerate(source_rows):
        item = dict(row)
        item["row_id"] = str(index)
        indexed_rows.append(item)
    indexed_rows.sort(key=lambda item: item.get("timestamp", ""), reverse=True)
    return indexed_rows[:50]


def conflict_index(payload: dict[str, Any], rows: list[dict[str, str]]) -> int:
    row_id = payload.get("row_id", payload.get("index"))
    if row_id not in (None, ""):
        try:
            index = int(row_id)
        except (TypeError, ValueError):
            raise ValueError("诊断冲突行号无效。")
        if 0 <= index < len(rows):
            return index
        raise ValueError("诊断冲突行号超出范围。")

    timestamp = str(payload.get("timestamp") or "").strip()
    sentence = str(payload.get("sentence") or "").strip()
    if not timestamp or not sentence:
        raise ValueError("请提供 row_id，或 timestamp + sentence。")
    for index, row in enumerate(rows):
        if row.get("timestamp") == timestamp and row.get("sentence") == sentence:
            return index
    raise ValueError("未找到对应诊断冲突记录。")


def registry_labels() -> set[str]:
    return {item.get("label", "") for item in read_label_registry() if item.get("label", "")}


def known_labels() -> set[str]:
    labels = set(registry_labels())
    labels.update(row.get("label", "").strip() for row in read_csv_rows(TRAINING_PATH))
    labels.update(row.get("label", "").strip() for row in read_candidates())
    return {label for label in labels if label}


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


def rule_matches(text: str, rule: dict[str, Any]) -> bool:
    if "checks_any" in rule:
        return any(check in text for check in rule["checks_any"])
    return all(check in text for check in rule.get("checks", ()))


def infer_sample_rule(text: str, label: str = "") -> dict[str, str] | None:
    if label:
        for rule in NORMALIZATION_RULES:
            if rule["label"] == label:
                return rule
    for rule in NORMALIZATION_RULES:
        if rule_matches(text, rule):
            return rule
    return None


def label_registry_item(label: str) -> dict[str, Any] | None:
    for item in read_label_registry():
        if item.get("label") == label:
            return item
    return None


def normalize_training_sample_payload(payload: dict[str, Any]) -> dict[str, Any]:
    text = str(payload.get("text") or "").strip()
    label = str(payload.get("label") or "").strip()
    pattern = str(payload.get("pattern") or "").strip()
    explanation = str(payload.get("explanation") or "").strip()
    subject = str(payload.get("subject") or "japanese").strip() or "japanese"
    course = str(payload.get("course") or "minna_no_nihongo").strip() or "minna_no_nihongo"
    lesson = str(payload.get("lesson") or "006").strip() or "006"
    warnings: list[str] = []

    if not text:
        raise ValueError("text 不能为空。")

    rule = infer_sample_rule(text, label)
    if not label and rule:
        label = rule["label"]
    registry_item = label_registry_item(label) if label else None
    if not pattern:
        if rule:
            pattern = rule["pattern"]
        elif registry_item:
            pattern = str(registry_item.get("pattern") or "").strip()
    if not explanation:
        if rule:
            explanation = rule["explanation"]
        elif registry_item:
            explanation = str(registry_item.get("description") or "").strip()

    if label and label not in known_labels():
        warnings.append("这是新标签，建议加入标签字典。")

    duplicate_key = (text, label)
    if label and duplicate_key in training_keys():
        warnings.append("text + label 已存在于 data/training.csv。")
    candidate_keys = {row_key(row) for row in read_candidates()}
    if label and duplicate_key in candidate_keys:
        warnings.append("text + label 已存在于 candidate_training_samples.csv。")

    status = "ready" if all((text, label, pattern, explanation)) else "incomplete"
    return {
        "text": text,
        "label": label,
        "pattern": pattern,
        "explanation": explanation,
        "subject": subject,
        "course": course,
        "lesson": lesson.removeprefix("lesson_"),
        "status": status,
        "warnings": warnings,
    }


def validate_normalized_sample(sample: dict[str, Any]) -> dict[str, str]:
    missing = [field for field in ("text", "label", "pattern", "explanation") if not str(sample.get(field) or "").strip()]
    if missing:
        raise ValueError(f"字段不完整，不能加入候选池：{', '.join(missing)}")
    warnings = sample.get("warnings", [])
    if any("已存在" in warning for warning in warnings):
        raise ValueError("候选样本重复，未写入。")
    return normalize_candidate(
        {
            "timestamp": now_iso(),
            "text": sample["text"],
            "label": sample["label"],
            "pattern": sample["pattern"],
            "explanation": sample["explanation"],
            "subject": sample["subject"],
            "course": sample["course"],
            "lesson": sample["lesson"],
            "source": "web_structured_sample",
            "status": "pending",
        }
    )


def add_candidate_from_conflict(conflict: dict[str, str], final_diagnosis: str) -> dict[str, Any]:
    payload = {
        "text": conflict.get("sentence", ""),
        "label": conflict.get("final_label", ""),
        "pattern": "",
        "explanation": final_diagnosis or conflict.get("rule_diagnosis", ""),
        "subject": "japanese",
        "course": "minna_no_nihongo",
        "lesson": "006",
    }
    sample = normalize_training_sample_payload(payload)
    try:
        row = validate_normalized_sample(sample)
    except ValueError as exc:
        return {"created": False, "reason": str(exc), "normalized_sample": sample}

    rows = read_candidates()
    key = row_key(row)
    if key in {row_key(existing) for existing in rows}:
        return {"created": False, "reason": "候选样本已存在。", "normalized_sample": sample}

    row["source"] = "diagnosis_conflict_review"
    row["status"] = "pending"
    rows.append(row)
    save_candidates(rows)
    audit_event("conflict_candidate_created", {"text": row["text"], "label": row["label"]})
    return {"created": True, "candidate": row, "normalized_sample": sample}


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

    error_counter = Counter((row.get("final_label") or row.get("predicted_label", "")) for row in errors if (row.get("final_label") or row.get("predicted_label")))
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
        "prerequisite_chain": [
            {"prerequisite": prerequisite, "target": target} for prerequisite, target in PREREQUISITES
        ],
        "recommendations": recommendations.get("recommendations", []),
    }


def run_gnn_scripts(student_id: str) -> dict[str, Any]:
    commands = [
        [sys.executable, "scripts/build_learning_graph.py", "--student", student_id],
        [sys.executable, "scripts/recommend_next.py", "--student", student_id],
    ]
    stdout_parts: list[str] = []
    stderr_parts: list[str] = []
    for command in commands:
        result = subprocess.run(
            command,
            cwd=PROJECT_ROOT,
            text=True,
            capture_output=True,
            check=False,
        )
        stdout_parts.append(result.stdout)
        stderr_parts.append(result.stderr)
        if result.returncode != 0:
            raise RuntimeError("\n".join(part for part in stderr_parts if part).strip() or "GNN 构建失败")
    summary = build_graph_summary(student_id)
    summary["stdout"] = "\n".join(part for part in stdout_parts if part).strip()
    summary["stderr"] = "\n".join(part for part in stderr_parts if part).strip()
    return summary


def lesson_text(value: str) -> str:
    value = str(value or "").strip()
    return f"lesson {value}" if value else ""


def label_dictionary() -> list[dict[str, Any]]:
    labels: dict[str, dict[str, Any]] = {}
    for row in read_csv_rows(TRAINING_PATH) + read_candidates():
        label = row.get("label", "").strip()
        if not label:
            continue
        item = labels.setdefault(
            label,
            {
                "label": label,
                "pattern": "",
                "example_count": 0,
                "lessons": set(),
                "examples": [],
                "related_errors": set(),
                "prerequisites": [],
                "unlocks": [],
            },
        )
        if not item["pattern"] and row.get("pattern"):
            item["pattern"] = row.get("pattern", "")
        item["example_count"] += 1
        if row.get("lesson"):
            item["lessons"].add(lesson_text(row.get("lesson", "")))
        if row.get("text") and len(item["examples"]) < 8:
            item["examples"].append(row.get("text", ""))

    for registry_item in read_label_registry():
        label = str(registry_item.get("label") or "").strip()
        if not label:
            continue
        item = labels.setdefault(
            label,
            {
                "label": label,
                "pattern": "",
                "example_count": 0,
                "lessons": set(),
                "examples": [],
                "related_errors": set(),
                "prerequisites": [],
                "unlocks": [],
            },
        )
        if not item["pattern"]:
            item["pattern"] = str(registry_item.get("pattern") or "")
        for example in registry_item.get("examples", []):
            if example and example not in item["examples"] and len(item["examples"]) < 8:
                item["examples"].append(str(example))

    for student_path in (PROJECT_ROOT / "data" / "students").glob("*/error_log.csv"):
        for row in read_csv_rows(student_path):
            label = (row.get("final_label") or row.get("predicted_label", "")).strip()
            diagnosis = row.get("diagnosis", "").strip()
            if label and label in labels and diagnosis:
                labels[label]["related_errors"].add(diagnosis)

    for prerequisite, target in PREREQUISITES:
        labels.setdefault(
            prerequisite,
            {
                "label": prerequisite,
                "pattern": "",
                "example_count": 0,
                "lessons": set(),
                "examples": [],
                "related_errors": set(),
                "prerequisites": [],
                "unlocks": [],
            },
        )["unlocks"].append(target)
        labels.setdefault(
            target,
            {
                "label": target,
                "pattern": "",
                "example_count": 0,
                "lessons": set(),
                "examples": [],
                "related_errors": set(),
                "prerequisites": [],
                "unlocks": [],
            },
        )["prerequisites"].append(prerequisite)

    result: list[dict[str, Any]] = []
    for item in labels.values():
        result.append(
            {
                "label": item["label"],
                "pattern": item["pattern"],
                "example_count": item["example_count"],
                "lessons": sorted(item["lessons"]),
                "examples": item["examples"],
                "related_errors": sorted(item["related_errors"])[:5],
                "prerequisites": item["prerequisites"],
                "unlocks": item["unlocks"],
            }
        )
    return sorted(result, key=lambda row: row["label"])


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
        ann_label=str(result.get("ann_label") or result["label"]),
        ann_confidence=float(result.get("ann_confidence") or result["confidence"]),
        final_label=str(result.get("final_label") or result["label"]),
        final_diagnosis=str(result.get("final_diagnosis") or result["diagnosis"]),
        archive_status=str(result.get("archive_status") or "safe"),
        arbitration_reason=str(result.get("arbitration_reason") or ""),
        rule_diagnosis=str(result.get("rule_diagnosis") or result["diagnosis"]),
        gemma_suggested_label=str(result.get("gemma_suggested_label") or ""),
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
        ann_label=str(result.get("ann_label") or result["label"]),
        final_label=str(result.get("final_label") or result["label"]),
        final_diagnosis=str(result.get("final_diagnosis") or result["diagnosis"]),
        archive_status=str(result.get("archive_status") or "safe"),
    )

    return jsonify(
        {
            "sentence": result["sentence"],
            "label": result["label"],
            "confidence": result["confidence"],
            "explanation": result["explanation"],
            "diagnosis": result["diagnosis"],
            "ann_label": result.get("ann_label", result["label"]),
            "ann_confidence": result.get("ann_confidence", result["confidence"]),
            "rule_diagnosis": result.get("rule_diagnosis", result["diagnosis"]),
            "final_label": result.get("final_label", result["label"]),
            "final_diagnosis": result.get("final_diagnosis", result["diagnosis"]),
            "archive_status": result.get("archive_status", "safe"),
            "arbitration_reason": result.get("arbitration_reason", ""),
            "gemma_suggested_label": result.get("gemma_suggested_label", ""),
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


@app.post("/api/refresh_gnn")
def refresh_gnn():
    payload = request.get_json(silent=True) or {}
    student_id = str(payload.get("student_id") or request.args.get("student_id") or "default_student")
    try:
        return jsonify(run_gnn_scripts(student_id))
    except RuntimeError as exc:
        return jsonify({"error": "GNN 构建失败", "stderr": str(exc)}), 500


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
    global agent
    payload = request.get_json(force=True) or {}
    source_path = str(payload.get("source_path") or "").strip()
    subject = str(payload.get("subject") or "japanese")
    course = str(payload.get("course") or "minna_no_nihongo")
    lesson = str(payload.get("lesson") or "006").removeprefix("lesson_")
    import_action = str(payload.get("import_action") or "pending_only")
    import_type = str(payload.get("import_type") or "auto")

    if not source_path:
        return jsonify({"error": "请输入本机 OCR/教材目录路径。"}), 400
    source = Path(source_path).expanduser()
    if not source.exists():
        return jsonify({"error": f"本机路径不存在：{source_path}"}), 400
    if source.is_dir() and not (list(source.glob("*.md")) or list(source.glob("*.csv"))):
        return jsonify({"error": "目录中未找到 .md 或 .csv 文件，无法导入。"}), 400
    if source.is_file() and source.suffix.lower() not in {".md", ".csv"}:
        return jsonify({"error": "当前仅支持 .md 或 .csv 文件。"}), 400

    try:
        report = incremental_import_knowledge(
            source=source,
            subject=subject,
            course=course,
            lesson=lesson,
            import_type=import_type,
            import_action=import_action,
        )
        if report.get("retrain_success"):
            agent = LocalTeachingAgent()
    except Exception as exc:
        return jsonify({"error": str(exc)}), 400

    return jsonify(
        {
            "imported": True,
            "report": report,
            "materials": list_materials(),
            "message": "知识点增量导入完成。",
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


@app.get("/api/diagnosis_conflicts")
def diagnosis_conflicts():
    return jsonify({"conflicts": conflict_response()})


@app.post("/api/update_diagnosis_conflict")
def update_diagnosis_conflict():
    payload = request.get_json(force=True) or {}
    status = str(payload.get("status") or "").strip()
    if status not in CONFLICT_STATUS_VALUES:
        return jsonify({"error": "status 只能是 approved、ignored 或 needs_more_review。"}), 400

    rows = read_diagnosis_conflicts()
    try:
        index = conflict_index(payload, rows)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    final_label = str(payload.get("final_label") or rows[index].get("final_label") or "").strip()
    final_diagnosis = str(payload.get("final_diagnosis") or rows[index].get("final_diagnosis") or "").strip()
    if status == "approved" and not final_label:
        return jsonify({"error": "批准修正前需要填写 final_label。"}), 400

    rows[index]["final_label"] = final_label
    rows[index]["final_diagnosis"] = final_diagnosis
    rows[index]["status"] = status
    save_diagnosis_conflicts(rows)

    candidate_result: dict[str, Any] = {"created": False}
    if status == "approved":
        candidate_result = add_candidate_from_conflict(rows[index], final_diagnosis)

    audit_event(
        "diagnosis_conflict_updated",
        {
            "index": index,
            "sentence": rows[index].get("sentence", ""),
            "final_label": final_label,
            "status": status,
            "candidate_created": candidate_result.get("created", False),
        },
    )
    return jsonify(
        {
            "updated": True,
            "candidate_result": candidate_result,
            "conflicts": conflict_response(rows),
            "candidates": candidate_response(),
        }
    )


@app.post("/api/normalize_training_sample")
def normalize_training_sample_api():
    payload = request.get_json(force=True) or {}
    try:
        sample = normalize_training_sample_payload(payload)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    return jsonify({"normalized_sample": sample})


@app.post("/api/training_candidate")
def add_training_candidate():
    payload = request.get_json(force=True) or {}
    try:
        sample = normalize_training_sample_payload(payload)
        row = validate_normalized_sample(sample)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    rows = read_candidates()
    row["status"] = "pending"
    label_known = row["label"] in known_labels()
    rows.append(row)
    save_candidates(rows)
    audit_event("candidate_added", {"text": row["text"], "label": row["label"]})
    return jsonify(
        {
            "saved": True,
            "label_known": label_known,
            "warning": "；".join(sample.get("warnings", [])) if sample.get("warnings") else "",
            "normalized_sample": sample,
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
    updated["timestamp"] = rows[index].get("timestamp", "")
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


@app.get("/api/label_dictionary")
def label_dictionary_api():
    return jsonify({"labels": label_dictionary()})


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
