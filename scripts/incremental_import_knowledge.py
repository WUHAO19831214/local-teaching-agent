from __future__ import annotations

import argparse
import contextlib
import csv
import io
import json
import shutil
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from scripts.approve_training_samples import approve_samples
from scripts.train_ann import train_ann
from textbook_parser.exercise_generation import build_structured_exercises
from textbook_parser.parse_minna import (
    build_training_candidates,
    clean_ocr_text,
    extract_examples,
    extract_grammar_points,
    extract_vocabulary,
)
from textbook_parser.schema import EXERCISE_FIELDS, normalize_lesson
from textbook_parser.validate_structured_lesson import validate_structured_lesson


INCREMENTAL_DIR = PROJECT_ROOT / "data" / "incremental_imports"
RAW_BACKUP_DIR = INCREMENTAL_DIR / "raw_backup"
STRUCTURED_DIR = PROJECT_ROOT / "data" / "structured"
MATERIALS_DIR = PROJECT_ROOT / "data" / "materials"
REVIEW_DIR = PROJECT_ROOT / "data" / "review"
CANDIDATE_PATH = REVIEW_DIR / "candidate_training_samples.csv"
APPROVED_PATH = REVIEW_DIR / "approved_training_samples.csv"
TRAINING_PATH = PROJECT_ROOT / "data" / "training.csv"
LAST_REPORT_PATH = INCREMENTAL_DIR / "last_import_report.json"

IMPORT_ACTIONS = {"pending_only", "auto_approve", "apply_and_train"}
TRAINING_FIELDS = ["text", "label", "pattern", "explanation", "lesson", "subject", "course"]
VOCABULARY_FIELDS = ["word", "reading", "meaning", "part_of_speech", "lesson", "source"]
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
    "source_file",
    "import_batch_id",
]
APPROVED_FIELDS = CANDIDATE_FIELDS + ["approved_at"]


def now_iso() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def new_batch_id() -> str:
    return datetime.now(timezone.utc).astimezone().strftime("%Y%m%d_%H%M%S") + "_" + uuid.uuid4().hex[:8]


def read_csv_rows(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def write_csv_rows(path: Path, rows: list[dict[str, Any]], preferred_fields: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = list(preferred_fields)
    for row in rows:
        for field in row:
            if field not in fields and not str(field).startswith("_"):
                fields.append(field)
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            writer.writerow({field: csv_value(row.get(field, "")) for field in fields})


def csv_value(value: Any) -> Any:
    if isinstance(value, (list, dict)):
        return json.dumps(value, ensure_ascii=False)
    return value


def row_key(row: dict[str, Any]) -> tuple[str, str]:
    return str(row.get("text", "")).strip(), str(row.get("label", "")).strip()


def backup_source(source: Path, import_batch_id: str, import_type: str) -> Path:
    backup_path = RAW_BACKUP_DIR / import_batch_id
    backup_path.mkdir(parents=True, exist_ok=True)
    for path in collect_source_files(source, import_type):
        shutil.copy2(path, backup_path / path.name)
    return backup_path


def collect_source_files(source: Path, import_type: str) -> list[Path]:
    if source.is_file():
        return [source]
    if import_type == "md":
        return sorted(source.glob("*.md"))
    if import_type == "csv":
        return sorted(source.glob("*.csv"))
    files = sorted(source.glob("*.md")) + sorted(source.glob("*.csv"))
    return files


def split_pipe_line(value: str, parts: int) -> list[str]:
    pieces = [piece.strip() for piece in value.split("|")]
    return pieces + [""] * max(0, parts - len(pieces))


def parse_key_value_lines(lines: list[str]) -> dict[str, str]:
    result: dict[str, str] = {}
    for line in lines:
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        key = key.strip()
        if key in {"subject", "course", "lesson", "title"}:
            result[key] = value.strip()
    return result


def parse_standard_md(path: Path, defaults: dict[str, str]) -> dict[str, Any]:
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    metadata = {**defaults, **parse_key_value_lines(lines[:20])}
    metadata["lesson"] = normalize_lesson(metadata.get("lesson", defaults["lesson"]))
    title = metadata.get("title") or next((line.strip("# ").strip() for line in lines if line.startswith("# ")), "")

    grammar_points: list[dict[str, Any]] = []
    examples: list[dict[str, str]] = []
    vocabulary: list[dict[str, str]] = []
    training_candidates: list[dict[str, str]] = []
    current: dict[str, Any] | None = None
    mode = ""

    def flush_current() -> None:
        if not current:
            return
        label = str(current.get("label") or "").strip()
        pattern = str(current.get("pattern") or "").strip()
        explanation = str(current.get("explanation") or "").strip()
        if label:
            grammar_points.append(
                {
                    "label": label,
                    "pattern": pattern,
                    "explanation": explanation,
                    "examples": [item["sentence"] for item in current.get("examples", [])],
                    "negative_examples": [],
                    "common_errors": [],
                    "lesson": metadata["lesson"],
                }
            )

    for raw_line in lines:
        line = raw_line.rstrip()
        stripped = line.strip()
        if not stripped:
            continue
        if stripped.startswith("## "):
            flush_current()
            heading = stripped.removeprefix("## ").strip()
            mode = "vocabulary" if heading.startswith("单词") else "grammar"
            label_from_heading = heading.split("：", 1)[1].strip() if "：" in heading else ""
            current = {
                "label": label_from_heading,
                "pattern": "",
                "explanation": "",
                "examples": [],
            } if mode == "grammar" else None
            continue
        if mode == "vocabulary":
            if stripped.startswith("- "):
                parts = [piece.strip() for piece in stripped[2:].split(",", 3)]
                word, reading, meaning, part = (parts + [""] * 4)[:4]
                vocabulary.append(
                    {
                        "word": word,
                        "reading": reading,
                        "meaning": meaning,
                        "part_of_speech": part,
                        "lesson": metadata["lesson"],
                        "source": path.name,
                    }
                )
            continue
        if not current:
            continue
        if stripped.startswith("label:"):
            current["label"] = stripped.split(":", 1)[1].strip()
            mode = "grammar"
        elif stripped.startswith("pattern:"):
            current["pattern"] = stripped.split(":", 1)[1].strip()
            mode = "grammar"
        elif stripped.startswith("explanation:"):
            mode = "explanation"
            value = stripped.split(":", 1)[1].strip()
            if value:
                current["explanation"] = value
        elif stripped.startswith("examples:"):
            mode = "examples"
        elif stripped.startswith("training:"):
            mode = "training"
        elif mode == "explanation":
            current["explanation"] = (str(current.get("explanation") or "") + "\n" + stripped).strip()
        elif mode == "examples" and stripped.startswith("- "):
            sentence, meaning = split_pipe_line(stripped[2:], 2)[:2]
            example = {
                "sentence": sentence,
                "meaning": meaning,
                "label": str(current.get("label") or ""),
                "pattern": str(current.get("pattern") or ""),
                "lesson": metadata["lesson"],
                "source_section": str(current.get("label") or ""),
            }
            current.setdefault("examples", []).append(example)
            examples.append(example)
        elif mode == "training" and stripped.startswith("- "):
            text_value, label, pattern, explanation = split_pipe_line(stripped[2:], 4)[:4]
            training_candidates.append(
                {
                    "text": text_value,
                    "label": label,
                    "pattern": pattern,
                    "explanation": explanation,
                    "lesson": metadata["lesson"],
                    "subject": metadata["subject"],
                    "course": metadata["course"],
                    "source": path.name,
                }
            )
    flush_current()

    return {
        "metadata": {**metadata, "title": title},
        "vocabulary": vocabulary,
        "grammar_points": grammar_points,
        "examples": examples,
        "training_candidates": training_candidates,
        "source_files": [str(path)],
    }


def classify_csv(path: Path) -> str:
    rows = read_csv_rows(path)
    if not rows:
        return "empty"
    fields = set(rows[0].keys())
    if {"text", "label", "pattern", "explanation"}.issubset(fields):
        return "training"
    if {"word", "reading", "meaning"}.issubset(fields):
        return "vocabulary"
    return "unknown"


def parse_csv_file(path: Path, defaults: dict[str, str]) -> dict[str, Any]:
    kind = classify_csv(path)
    metadata = dict(defaults)
    candidates: list[dict[str, str]] = []
    vocabulary: list[dict[str, str]] = []
    if kind == "training":
        for row in read_csv_rows(path):
            lesson = normalize_lesson(row.get("lesson") or metadata["lesson"])
            subject = row.get("subject") or metadata["subject"]
            course = row.get("course") or metadata["course"]
            candidates.append(
                {
                    "text": str(row.get("text", "")).strip(),
                    "label": str(row.get("label", "")).strip(),
                    "pattern": str(row.get("pattern", "")).strip(),
                    "explanation": str(row.get("explanation", "")).strip(),
                    "lesson": lesson,
                    "subject": subject,
                    "course": course,
                    "source": path.name,
                }
            )
    elif kind == "vocabulary":
        for row in read_csv_rows(path):
            vocabulary.append(
                {
                    "word": str(row.get("word", "")).strip(),
                    "reading": str(row.get("reading", "")).strip(),
                    "meaning": str(row.get("meaning", "")).strip(),
                    "part_of_speech": str(row.get("part_of_speech", "")).strip(),
                    "lesson": normalize_lesson(row.get("lesson") or metadata["lesson"]),
                    "source": str(row.get("source") or path.name).strip(),
                }
            )
    return {
        "metadata": metadata,
        "vocabulary": vocabulary,
        "grammar_points": [],
        "examples": [],
        "training_candidates": candidates,
        "source_files": [str(path)],
    }


def merge_parsed(items: list[dict[str, Any]], defaults: dict[str, str]) -> dict[str, Any]:
    metadata = dict(defaults)
    vocabulary: list[dict[str, str]] = []
    grammar_points: list[dict[str, Any]] = []
    examples: list[dict[str, str]] = []
    training_candidates: list[dict[str, str]] = []
    source_files: list[str] = []
    for item in items:
        metadata.update({key: value for key, value in item.get("metadata", {}).items() if value})
        vocabulary.extend(item.get("vocabulary", []))
        grammar_points.extend(item.get("grammar_points", []))
        examples.extend(item.get("examples", []))
        training_candidates.extend(item.get("training_candidates", []))
        source_files.extend(item.get("source_files", []))

    if not examples:
        examples = [
            {
                "sentence": row["text"],
                "meaning": "",
                "label": row["label"],
                "pattern": row["pattern"],
                "lesson": row["lesson"],
                "source_section": row.get("source", ""),
            }
            for row in training_candidates
        ]
    if not grammar_points:
        by_label: dict[str, dict[str, Any]] = {}
        for row in training_candidates:
            label = row.get("label", "")
            if not label:
                continue
            by_label.setdefault(
                label,
                {
                    "label": label,
                    "pattern": row.get("pattern", ""),
                    "explanation": row.get("explanation", ""),
                    "examples": [],
                    "negative_examples": [],
                    "common_errors": [],
                    "lesson": row.get("lesson", metadata["lesson"]),
                },
            )
            if row.get("text") and row["text"] not in by_label[label]["examples"]:
                by_label[label]["examples"].append(row["text"])
        grammar_points = list(by_label.values())

    return {
        "metadata": metadata,
        "vocabulary": vocabulary,
        "grammar_points": grammar_points,
        "examples": examples,
        "training_candidates": training_candidates,
        "source_files": source_files,
    }


def parse_source(source: Path, subject: str, course: str, lesson: str, import_type: str) -> dict[str, Any]:
    defaults = {"subject": subject, "course": course, "lesson": normalize_lesson(lesson), "title": ""}
    files = collect_source_files(source, import_type)
    if not files:
        raise FileNotFoundError(f"未找到可导入的 .md 或 .csv 文件：{source}")
    parsed = []
    for path in files:
        if path.suffix.lower() == ".md":
            parsed.append(parse_standard_md(path, defaults))
        elif path.suffix.lower() == ".csv":
            parsed.append(parse_csv_file(path, defaults))
    merged = merge_parsed(parsed, defaults)
    if not merged["training_candidates"] and any(path.suffix.lower() == ".md" for path in files):
        raw_text = "\n\n".join(path.read_text(encoding="utf-8", errors="replace") for path in files if path.suffix.lower() == ".md")
        cleaned = clean_ocr_text(raw_text)
        examples = extract_examples(cleaned, defaults["lesson"])
        merged["examples"] = examples
        merged["vocabulary"] = extract_vocabulary(examples, defaults["lesson"])
        merged["grammar_points"] = extract_grammar_points(examples, defaults["lesson"])
        merged["training_candidates"] = build_training_candidates(
            examples,
            defaults["subject"],
            defaults["course"],
            defaults["lesson"],
        )
    return merged


def structured_path(subject: str, course: str, lesson: str) -> Path:
    return STRUCTURED_DIR / subject / course / f"lesson_{normalize_lesson(lesson)}"


def materials_path(subject: str, course: str, lesson: str) -> Path:
    return MATERIALS_DIR / subject / course / f"lesson_{normalize_lesson(lesson)}"


def write_structured(parsed: dict[str, Any], target: Path, import_batch_id: str) -> None:
    metadata = parsed["metadata"]
    target.mkdir(parents=True, exist_ok=True)
    lesson = normalize_lesson(metadata["lesson"])
    exercises = build_structured_exercises(parsed["examples"], lesson)
    structured = {
        "subject": metadata["subject"],
        "course": metadata["course"],
        "lesson": lesson,
        "title": metadata.get("title", ""),
        "source_files": parsed["source_files"],
        "vocabulary": parsed["vocabulary"],
        "grammar_points": parsed["grammar_points"],
        "examples": parsed["examples"],
        "dialogues": [],
        "exercises": exercises,
        "training_candidates": parsed["training_candidates"],
        "notes": [f"Incremental import batch: {import_batch_id}"],
    }
    (target / "structured_lesson.json").write_text(
        json.dumps(structured, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    write_csv_rows(target / "vocabulary.csv", parsed["vocabulary"], ["word", "reading", "meaning", "part_of_speech", "lesson", "source"])
    write_csv_rows(target / "grammar.csv", parsed["grammar_points"], ["label", "pattern", "explanation", "examples", "negative_examples", "common_errors", "lesson"])
    write_csv_rows(target / "examples.csv", parsed["examples"], ["sentence", "meaning", "label", "pattern", "lesson", "source_section"])
    write_csv_rows(target / "exercises.csv", exercises, EXERCISE_FIELDS)
    write_csv_rows(target / "training_candidates.csv", parsed["training_candidates"], TRAINING_FIELDS + ["source"])
    validate_structured_lesson(metadata["subject"], metadata["course"], lesson)


def write_materials(parsed: dict[str, Any], target: Path, import_batch_id: str) -> None:
    metadata = parsed["metadata"]
    target.mkdir(parents=True, exist_ok=True)
    material = {
        "subject": metadata["subject"],
        "course": metadata["course"],
        "lesson": normalize_lesson(metadata["lesson"]),
        "title": metadata.get("title", ""),
        "import_batch_id": import_batch_id,
        "source_files": parsed["source_files"],
        "imported_at": now_iso(),
    }
    (target / "material.json").write_text(json.dumps(material, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    write_csv_rows(target / "vocabulary.csv", parsed["vocabulary"], VOCABULARY_FIELDS)
    write_csv_rows(target / "grammar.csv", parsed["grammar_points"], ["label", "pattern", "explanation", "examples", "lesson", "source"])
    sentence_rows = [
        {
            "sentence": item.get("sentence", item.get("text", "")),
            "meaning": item.get("meaning", ""),
            "label": item.get("label", ""),
            "pattern": item.get("pattern", ""),
            "lesson": item.get("lesson", metadata["lesson"]),
            "source": item.get("source_section", item.get("source", "")),
        }
        for item in parsed["examples"]
    ]
    write_csv_rows(target / "sentences.csv", sentence_rows, ["sentence", "meaning", "label", "pattern", "lesson", "source"])


def append_candidates(candidates: list[dict[str, str]], import_batch_id: str, import_action: str, source_file: str) -> dict[str, int]:
    existing_rows = read_csv_rows(CANDIDATE_PATH)
    existing_index = {row_key(row): index for index, row in enumerate(existing_rows)}
    new_rows: list[dict[str, str]] = []
    duplicates = 0
    status = "pending" if import_action == "pending_only" else "approved" if import_action == "auto_approve" else "applied"
    for row in candidates:
        normalized = {
            "timestamp": now_iso(),
            "text": str(row.get("text", "")).strip(),
            "label": str(row.get("label", "")).strip(),
            "pattern": str(row.get("pattern", "")).strip(),
            "explanation": str(row.get("explanation", "")).strip(),
            "lesson": normalize_lesson(row.get("lesson", "")),
            "subject": str(row.get("subject", "")).strip(),
            "course": str(row.get("course", "")).strip(),
            "source": str(row.get("source", "")).strip() or source_file,
            "status": status,
            "source_file": source_file,
            "import_batch_id": import_batch_id,
        }
        if not all(normalized[field] for field in ("text", "label", "pattern", "explanation")):
            duplicates += 1
            continue
        key = row_key(normalized)
        if key in existing_index:
            if import_action != "pending_only":
                index = existing_index[key]
                existing_rows[index].update(
                    {
                        "status": status,
                        "source_file": source_file,
                        "import_batch_id": import_batch_id,
                        "timestamp": existing_rows[index].get("timestamp") or now_iso(),
                    }
                )
            duplicates += 1
            continue
        existing_index[key] = len(existing_rows) + len(new_rows)
        new_rows.append(normalized)
    write_csv_rows(CANDIDATE_PATH, existing_rows + new_rows, CANDIDATE_FIELDS)
    return {"new_candidates_added": len(new_rows), "duplicates_skipped": duplicates}


def append_approved_from_batch(import_batch_id: str) -> int:
    candidates = [row for row in read_csv_rows(CANDIDATE_PATH) if row.get("import_batch_id") == import_batch_id and row.get("status") in {"approved", "applied"}]
    approved_rows = read_csv_rows(APPROVED_PATH)
    existing = {row_key(row) for row in approved_rows}
    added = 0
    for row in candidates:
        key = row_key(row)
        if not key or key in existing:
            continue
        approved = dict(row)
        approved["approved_at"] = now_iso()
        approved_rows.append(approved)
        existing.add(key)
        added += 1
    write_csv_rows(APPROVED_PATH, approved_rows, APPROVED_FIELDS)
    return added


def run_training_with_log() -> tuple[bool, dict[str, Any], str]:
    stdout = io.StringIO()
    stderr = io.StringIO()
    try:
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            result = train_ann()
        return True, result, (stdout.getvalue() + stderr.getvalue())[-3000:] or "ANN training complete."
    except Exception as exc:
        return False, {"error": str(exc)}, (stdout.getvalue() + stderr.getvalue() + str(exc))[-3000:]


def label_registry_labels() -> set[str]:
    path = PROJECT_ROOT / "data" / "label_registry.json"
    if not path.exists():
        return set()
    data = json.loads(path.read_text(encoding="utf-8") or "[]")
    return {str(item.get("label", "")).strip() for item in data if item.get("label")}


def incremental_import_knowledge(
    source: str | Path,
    subject: str,
    course: str,
    lesson: str,
    import_type: str = "auto",
    import_action: str = "pending_only",
) -> dict[str, Any]:
    if import_action not in IMPORT_ACTIONS:
        raise ValueError(f"import_action 必须是：{sorted(IMPORT_ACTIONS)}")
    source_path = Path(source).expanduser().resolve()
    if not source_path.exists():
        raise FileNotFoundError(f"source 不存在：{source_path}")

    import_batch_id = new_batch_id()
    backup_path = backup_source(source_path, import_batch_id, import_type)
    parsed = parse_source(source_path, subject, course, lesson, import_type)
    metadata = parsed["metadata"]
    metadata["subject"] = metadata.get("subject") or subject
    metadata["course"] = metadata.get("course") or course
    metadata["lesson"] = normalize_lesson(metadata.get("lesson") or lesson)

    structured_target = structured_path(metadata["subject"], metadata["course"], metadata["lesson"])
    materials_target = materials_path(metadata["subject"], metadata["course"], metadata["lesson"])
    write_structured(parsed, structured_target, import_batch_id)
    write_materials(parsed, materials_target, import_batch_id)

    candidate_result = append_candidates(
        parsed["training_candidates"],
        import_batch_id,
        import_action,
        str(source_path),
    )
    approved_added = 0
    training_added = 0
    retrain_triggered = False
    retrain_success = False
    retrain_log_summary = ""
    if import_action in {"auto_approve", "apply_and_train"}:
        approved_added = append_approved_from_batch(import_batch_id)
    if import_action == "apply_and_train":
        result = approve_samples(APPROVED_PATH, TRAINING_PATH)
        training_added = int(result["added"])
        retrain_triggered = True
        retrain_success, retrain_result, retrain_log_summary = run_training_with_log()

    known_labels = label_registry_labels()
    new_labels = sorted(
        {
            row.get("label", "")
            for row in parsed["training_candidates"]
            if row.get("label") and row.get("label") not in known_labels
        }
    )
    report = {
        "import_batch_id": import_batch_id,
        "import_action": import_action,
        "subject": metadata["subject"],
        "course": metadata["course"],
        "lesson": metadata["lesson"],
        "vocabulary_count": len(parsed["vocabulary"]),
        "grammar_count": len(parsed["grammar_points"]),
        "examples_count": len(parsed["examples"]),
        "training_candidates_count": len(parsed["training_candidates"]),
        "new_candidates_added": candidate_result["new_candidates_added"],
        "approved_added": approved_added,
        "training_added": training_added,
        "duplicates_skipped": candidate_result["duplicates_skipped"],
        "retrain_triggered": retrain_triggered,
        "retrain_success": retrain_success,
        "retrain_log_summary": retrain_log_summary,
        "new_labels_detected": new_labels,
        "backup_path": str(backup_path),
        "structured_path": str(structured_target),
        "materials_path": str(materials_target),
    }
    INCREMENTAL_DIR.mkdir(parents=True, exist_ok=True)
    LAST_REPORT_PATH.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Import trusted incremental MD/CSV knowledge into review/training workflow.")
    parser.add_argument("--source", required=True)
    parser.add_argument("--subject", required=True)
    parser.add_argument("--course", required=True)
    parser.add_argument("--lesson", required=True)
    parser.add_argument("--import-type", default="auto", choices=["auto", "md", "csv"])
    parser.add_argument("--import-action", default="pending_only", choices=sorted(IMPORT_ACTIONS))
    args = parser.parse_args()
    report = incremental_import_knowledge(
        source=args.source,
        subject=args.subject,
        course=args.course,
        lesson=args.lesson,
        import_type=args.import_type,
        import_action=args.import_action,
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
