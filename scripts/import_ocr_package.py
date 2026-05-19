from __future__ import annotations

import argparse
import csv
import json
import re
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

MATERIALS_DIR = PROJECT_ROOT / "data" / "materials"
SENTENCE_MARKERS = ("を", "へ", "に", "で", "ます", "ました", "ませんか", "ましょう")
GRAMMAR_MARKERS = ("语法", "文法", "句型", "例文")


def now_iso() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def read_first_file(source: Path, suffix: str) -> Path | None:
    files = sorted(source.glob(f"*{suffix}"))
    return files[0] if files else None


def copy_source_files(source: Path, target: Path) -> tuple[Path, Path | None, list[str]]:
    md_source = read_first_file(source, ".md")
    json_source = read_first_file(source, ".json")
    if md_source is None:
        raise FileNotFoundError(f"未找到 OCR Markdown 文件：{source}")

    target.mkdir(parents=True, exist_ok=True)
    md_target = target / "source.md"
    json_target = target / "source.json"
    shutil.copy2(md_source, md_target)
    files = [str(md_target.relative_to(PROJECT_ROOT))]

    if json_source:
        shutil.copy2(json_source, json_target)
        files.append(str(json_target.relative_to(PROJECT_ROOT)))
    else:
        json_target.write_text("{}\n", encoding="utf-8")
        files.append(str(json_target.relative_to(PROJECT_ROOT)))

    images_dir = source / "images"
    if images_dir.exists() and images_dir.is_dir():
        target_images = target / "images"
        if target_images.exists():
            shutil.rmtree(target_images)
        shutil.copytree(images_dir, target_images)
        files.append(str(target_images.relative_to(PROJECT_ROOT)))

    return md_target, json_target, files


def split_paragraphs(text: str) -> list[str]:
    paragraphs = re.split(r"\n\s*\n", text)
    return [paragraph.strip() for paragraph in paragraphs if paragraph.strip()]


def extract_material_rows(source_md: Path, lesson: str) -> tuple[list[dict[str, str]], list[dict[str, str]]]:
    text = source_md.read_text(encoding="utf-8")
    grammar_rows: list[dict[str, str]] = []
    sentence_rows: list[dict[str, str]] = []

    for paragraph in split_paragraphs(text):
        if any(marker in paragraph for marker in GRAMMAR_MARKERS):
            grammar_rows.append(
                {
                    "label": "",
                    "pattern": "",
                    "explanation": paragraph.replace("\n", " "),
                    "examples": "",
                    "lesson": lesson,
                    "source": "source.md",
                }
            )
            continue

        lines = [line.strip(" -\t") for line in paragraph.splitlines() if line.strip(" -\t")]
        for line in lines:
            if any(marker in line for marker in SENTENCE_MARKERS) or not grammar_rows:
                sentence_rows.append(
                    {
                        "sentence": line,
                        "meaning": "",
                        "label": "",
                        "pattern": "",
                        "lesson": lesson,
                        "source": "source.md",
                    }
                )

    return grammar_rows, sentence_rows


def write_csv(path: Path, fieldnames: list[str], rows: list[dict[str, str]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def import_ocr_package(
    source: str | Path,
    subject: str,
    course: str,
    lesson: str,
) -> dict[str, object]:
    source_path = Path(source).expanduser().resolve()
    if not source_path.exists() or not source_path.is_dir():
        raise FileNotFoundError(f"本机路径不存在或不是目录：{source_path}")

    lesson_value = lesson.removeprefix("lesson_")
    target = MATERIALS_DIR / subject / course / f"lesson_{lesson_value}"
    source_md, source_json, files = copy_source_files(source_path, target)
    grammar_rows, sentence_rows = extract_material_rows(source_md, lesson_value)

    write_csv(
        target / "vocabulary.csv",
        ["word", "reading", "meaning", "part_of_speech", "lesson", "source"],
        [],
    )
    write_csv(
        target / "grammar.csv",
        ["label", "pattern", "explanation", "examples", "lesson", "source"],
        grammar_rows,
    )
    write_csv(
        target / "sentences.csv",
        ["sentence", "meaning", "label", "pattern", "lesson", "source"],
        sentence_rows,
    )

    material = {
        "subject": subject,
        "course": course,
        "lesson": lesson_value,
        "source_path": str(source_path),
        "imported_at": now_iso(),
        "files": files,
        "notes": "First-pass OCR import. Please review vocabulary.csv, grammar.csv, and sentences.csv manually.",
    }
    (target / "material.json").write_text(
        json.dumps(material, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    return {
        "target": str(target),
        "grammar_count": len(grammar_rows),
        "sentences_count": len(sentence_rows),
        "material": material,
        "source_json": str(source_json),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Import OCR Markdown/JSON package as local material.")
    parser.add_argument("--source", required=True, help="OCR 输出目录。")
    parser.add_argument("--subject", required=True)
    parser.add_argument("--course", required=True)
    parser.add_argument("--lesson", required=True)
    args = parser.parse_args()

    result = import_ocr_package(args.source, args.subject, args.course, args.lesson)
    print(f"Imported material to: {result['target']}")
    print(f"Grammar rows: {result['grammar_count']}")
    print(f"Sentence rows: {result['sentences_count']}")


if __name__ == "__main__":
    main()
