from __future__ import annotations

import csv
import json
import re
from pathlib import Path

from textbook_parser.schema import (
    EXAMPLE_FIELDS,
    EXERCISE_FIELDS,
    GRAMMAR_POINT_FIELDS,
    LABEL_INFO,
    LESSON_006_VOCABULARY_HINTS,
    TRAINING_CANDIDATE_FIELDS,
    VOCABULARY_FIELDS,
    empty_structured_lesson,
    grammar_point,
    label_info,
    normalize_lesson,
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]
STRUCTURED_DIR = PROJECT_ROOT / "data" / "structured"

JAPANESE_RE = re.compile(r"[\u3040-\u30ff\u3400-\u9fff]")
IMAGE_LINK_RE = re.compile(r"!\[[^\]]*\]\([^)]+\)")
MARKDOWN_LINK_RE = re.compile(r"\[([^\]]+)\]\([^)]+\)")
HEADING_RE = re.compile(r"^\s{0,3}#{1,6}\s+(.+?)\s*$")
SENTENCE_SPLIT_RE = re.compile(r"(?<=[。！？!?])\s+")
LEADING_MARK_RE = re.compile(r"^[\s\-*・>①-⑳0-9０-９]+[.)．、:：\s]*")

OCR_NOISE_MARKERS = (
    "ISBN",
    "http://",
    "https://",
    "tmall.com",
    "CIP",
    "定价",
    "責任編",
    "责任编",
    "外語教学",
    "外语教学",
    "出版",
    "印刷",
)


def detect_label(sentence: str) -> dict[str, str]:
    text = compact_sentence(sentence)
    if "じゃありません" in text:
        label = "名词否定"
    elif "ませんか" in text:
        label = "动词ませんか"
    elif "ましょう" in text:
        label = "动词ましょう"
    elif "何を" in text and "しましたか" in text:
        label = "过去式疑问句"
    elif "何を" in text and "ますか" in text:
        label = "何をしますか"
    elif "ました" in text:
        label = "过去式"
    elif "へ行きます" in text or "に行きます" in text:
        label = "地点へ行きます"
    elif "で" in text and "ます" in text:
        label = "地点で动词"
    elif "をします" in text:
        label = "名词をします"
    elif "を" in text and "ます" in text:
        label = "名词を动词"
    else:
        label = "unknown"

    info = label_info(label)
    return {
        "label": label,
        "pattern": info["pattern"],
        "explanation": info["explanation"],
    }


def output_dir(subject: str, course: str, lesson: str) -> Path:
    return STRUCTURED_DIR / subject / course / f"lesson_{normalize_lesson(lesson)}"


def read_markdown_files(source: str | Path) -> tuple[str, list[Path]]:
    source_path = Path(source).expanduser().resolve()
    if not source_path.exists() or not source_path.is_dir():
        raise FileNotFoundError(f"本机路径不存在或不是目录：{source_path}")

    md_files = sorted(source_path.rglob("*.md"))
    if not md_files:
        raise FileNotFoundError(f"未找到 Markdown 文件：{source_path}")

    chunks = []
    for md_file in md_files:
        chunks.append(md_file.read_text(encoding="utf-8", errors="replace"))
    return "\n\n".join(chunks), md_files


def list_source_files(source: str | Path, md_files: list[Path]) -> list[str]:
    source_path = Path(source).expanduser().resolve()
    files = list(md_files)
    files.extend(sorted(source_path.rglob("*.json")))
    images_dir = source_path / "images"
    if images_dir.exists() and images_dir.is_dir():
        files.append(images_dir)

    result = []
    for path in files:
        try:
            result.append(str(path.resolve().relative_to(PROJECT_ROOT)))
        except ValueError:
            result.append(str(path.resolve()))
    return result


def clean_ocr_text(text: str) -> str:
    text = IMAGE_LINK_RE.sub("", text)
    text = MARKDOWN_LINK_RE.sub(r"\1", text)
    text = text.replace("&gt;", ">").replace("&lt;", "<").replace("&amp;", "&")
    cleaned_lines = []
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            cleaned_lines.append("")
            continue
        if line.isdigit():
            continue
        if any(marker in line for marker in OCR_NOISE_MARKERS):
            continue
        cleaned_lines.append(re.sub(r"[ \t]+", " ", line))
    cleaned = "\n".join(cleaned_lines)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    return cleaned.strip()


def compact_sentence(text: str) -> str:
    text = re.sub(r"\s+", "", text)
    return text.strip("「」『』（）()[]【】,，.。")


def strip_line(line: str) -> str:
    line = line.strip().strip("|")
    line = LEADING_MARK_RE.sub("", line)
    line = re.sub(r"\s+", "", line)
    return line.strip("「」『』")


def is_probable_sentence(text: str) -> bool:
    if not JAPANESE_RE.search(text):
        return False
    if len(text) < 4 or len(text) > 80:
        return False
    if text.startswith("#"):
        return False
    if "http" in text or "ISBN" in text:
        return False
    sentence_markers = (
        "ます",
        "ました",
        "ませんか",
        "ましょう",
        "じゃありません",
        "ですか",
        "いいですね",
    )
    return any(marker in text for marker in sentence_markers)


def split_candidate_sentences(text: str) -> list[tuple[str, str]]:
    section = ""
    candidates: list[tuple[str, str]] = []
    for raw_line in text.splitlines():
        heading = HEADING_RE.match(raw_line)
        if heading:
            section = heading.group(1).strip()
            continue

        line = raw_line.strip()
        if not line:
            continue
        if "|" in line:
            pieces = [piece.strip() for piece in line.split("|") if piece.strip()]
        else:
            pieces = [line]

        for piece in pieces:
            for segment in SENTENCE_SPLIT_RE.split(piece):
                candidate = strip_line(segment)
                if is_probable_sentence(candidate):
                    candidates.append((candidate, section))
    return dedupe_sentence_pairs(candidates)


def dedupe_sentence_pairs(rows: list[tuple[str, str]]) -> list[tuple[str, str]]:
    seen: set[str] = set()
    result = []
    for sentence, section in rows:
        key = compact_sentence(sentence)
        if key in seen:
            continue
        seen.add(key)
        result.append((sentence, section))
    return result


def extract_examples(cleaned_text: str, lesson: str) -> list[dict[str, str]]:
    examples = []
    for sentence, section in split_candidate_sentences(cleaned_text):
        detected = detect_label(sentence)
        examples.append(
            {
                "sentence": compact_sentence(sentence),
                "meaning": "",
                "label": detected["label"],
                "pattern": detected["pattern"],
                "lesson": normalize_lesson(lesson),
                "source_section": section,
            }
        )
    return examples


def extract_vocabulary(examples: list[dict[str, str]], lesson: str) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    seen: set[str] = set()
    for example in examples:
        sentence = example.get("sentence", "")
        for word, info in LESSON_006_VOCABULARY_HINTS.items():
            if word not in sentence or word in seen:
                continue
            rows.append(
                {
                    "word": word,
                    "reading": info["reading"],
                    "meaning": info["meaning"],
                    "part_of_speech": info["part_of_speech"],
                    "lesson": normalize_lesson(lesson),
                    "source_text": sentence,
                }
            )
            seen.add(word)
    return rows


def extract_grammar_points(examples: list[dict[str, str]], lesson: str) -> list[dict[str, object]]:
    examples_by_label: dict[str, list[str]] = {}
    for example in examples:
        label = example.get("label", "")
        if not label or label == "unknown":
            continue
        examples_by_label.setdefault(label, []).append(example.get("sentence", ""))

    rows = []
    for label in LABEL_INFO:
        if label in examples_by_label and label != "unknown":
            rows.append(grammar_point(label, lesson, examples_by_label[label][:5]))
    return rows


def extract_exercises(examples: list[dict[str, str]], lesson: str) -> list[dict[str, str]]:
    rows = []
    seen: set[tuple[str, str]] = set()
    for example in examples:
        sentence = example.get("sentence", "")
        label = example.get("label", "")
        if label == "unknown":
            continue
        if "か" not in sentence and "ましょう" not in sentence:
            continue
        key = (sentence, label)
        if key in seen:
            continue
        seen.add(key)
        rows.append(
            {
                "prompt": sentence,
                "answer": "",
                "label": label,
                "pattern": example.get("pattern", ""),
                "lesson": normalize_lesson(lesson),
                "type": "recognition",
            }
        )
    return rows


def extract_dialogues(cleaned_text: str, lesson: str) -> list[dict[str, str]]:
    rows = []
    for line in cleaned_text.splitlines():
        if "：" not in line and ":" not in line:
            continue
        if not JAPANESE_RE.search(line):
            continue
        rows.append(
            {
                "text": line.strip(),
                "lesson": normalize_lesson(lesson),
                "source_section": "dialogue",
            }
        )
    return rows


def build_training_candidates(
    examples: list[dict[str, str]],
    subject: str,
    course: str,
    lesson: str,
) -> list[dict[str, str]]:
    rows = []
    seen: set[tuple[str, str]] = set()
    for example in examples:
        label = example.get("label", "")
        text = example.get("sentence", "")
        if not text or label == "unknown":
            continue
        key = (text, label)
        if key in seen:
            continue
        seen.add(key)
        info = label_info(label)
        rows.append(
            {
                "text": text,
                "label": label,
                "explanation": info["explanation"],
                "pattern": example.get("pattern", info["pattern"]),
                "lesson": normalize_lesson(lesson),
                "subject": subject,
                "course": course,
                "source": "structured_lesson.json",
                "status": "pending",
            }
        )
    return rows


def write_csv(path: Path, fieldnames: list[str], rows: list[dict[str, object]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow({field: csv_value(row.get(field, "")) for field in fieldnames})


def csv_value(value: object) -> object:
    if isinstance(value, (list, dict)):
        return json.dumps(value, ensure_ascii=False)
    return value


def write_outputs(structured: dict[str, object], target: Path) -> None:
    target.mkdir(parents=True, exist_ok=True)
    (target / "structured_lesson.json").write_text(
        json.dumps(structured, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    write_csv(target / "vocabulary.csv", VOCABULARY_FIELDS, structured["vocabulary"])
    write_csv(target / "grammar.csv", GRAMMAR_POINT_FIELDS, structured["grammar_points"])
    write_csv(target / "examples.csv", EXAMPLE_FIELDS, structured["examples"])
    write_csv(target / "exercises.csv", EXERCISE_FIELDS, structured["exercises"])
    write_csv(
        target / "training_candidates.csv",
        TRAINING_CANDIDATE_FIELDS,
        structured["training_candidates"],
    )


def structure_textbook(
    source: str | Path,
    subject: str,
    course: str,
    lesson: str,
) -> dict[str, object]:
    lesson_id = normalize_lesson(lesson)
    raw_text, md_files = read_markdown_files(source)
    cleaned_text = clean_ocr_text(raw_text)

    structured = empty_structured_lesson(subject, course, lesson_id)
    structured["title"] = f"{course} lesson {lesson_id}"
    structured["source_files"] = list_source_files(source, md_files)
    structured["examples"] = extract_examples(cleaned_text, lesson_id)
    structured["vocabulary"] = extract_vocabulary(structured["examples"], lesson_id)
    structured["grammar_points"] = extract_grammar_points(structured["examples"], lesson_id)
    structured["dialogues"] = extract_dialogues(cleaned_text, lesson_id)
    structured["exercises"] = extract_exercises(structured["examples"], lesson_id)
    structured["training_candidates"] = build_training_candidates(
        structured["examples"],
        subject,
        course,
        lesson_id,
    )
    structured["notes"] = [
        "Rule-based first pass from OCR Markdown. Please review before approving training samples.",
    ]

    target = output_dir(subject, course, lesson_id)
    write_outputs(structured, target)
    return {
        "target": str(target),
        "structured": structured,
        "cleaned_characters": len(cleaned_text),
    }
