from __future__ import annotations

import argparse
import csv
import json
import re
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parents[1]
STRUCTURED_DIR = PROJECT_ROOT / "data" / "structured"
REPORT_DIR = PROJECT_ROOT / "data" / "reports" / "exercise_coverage"
JAPANESE_RE = re.compile(r"[\u3040-\u30ff\u3400-\u9fff]")


def lesson_folder(lesson: str) -> str:
    value = str(lesson).removeprefix("lesson_").zfill(3)
    return f"lesson_{value}"


def read_csv_rows(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def first_value(row: dict[str, str], fields: list[str]) -> str:
    for field in fields:
        value = (row.get(field) or "").strip()
        if value:
            return value
    return ""


def parse_examples(value: str) -> list[str]:
    if not value:
        return []
    try:
        data = json.loads(value)
    except json.JSONDecodeError:
        return [item.strip() for item in re.findall(r"[^,，]+。", value) if item.strip()]
    if isinstance(data, str):
        return [data.strip()] if data.strip() else []
    if isinstance(data, list):
        return [str(item).strip() for item in data if str(item).strip()]
    return []


def material_rows(subject: str, course: str, lesson: str) -> tuple[list[dict[str, str]], dict[str, int]]:
    folder = STRUCTURED_DIR / subject / course / lesson_folder(lesson)
    grammar_rows = read_csv_rows(folder / "grammar.csv")
    example_rows = read_csv_rows(folder / "examples.csv")
    candidate_rows = read_csv_rows(folder / "training_candidates.csv")
    rows: list[dict[str, str]] = []
    seen: set[str] = set()

    for source_name, source_rows in (("examples.csv", example_rows), ("training_candidates.csv", candidate_rows)):
        for row in source_rows:
            sentence = first_value(row, ["sentence", "text", "example", "ja", "japanese"])
            if not sentence or sentence in seen or not JAPANESE_RE.search(sentence):
                continue
            seen.add(sentence)
            rows.append(
                {
                    "sentence": sentence,
                    "meaning": first_value(row, ["meaning", "zh", "translation", "chinese", "explanation"]),
                    "label": first_value(row, ["label", "grammar_label"]),
                    "pattern": first_value(row, ["pattern", "grammar_pattern"]),
                    "source_file": source_name,
                }
            )

    for row in grammar_rows:
        for sentence in parse_examples(row.get("examples", "")):
            if not sentence or sentence in seen or not JAPANESE_RE.search(sentence):
                continue
            seen.add(sentence)
            rows.append(
                {
                    "sentence": sentence,
                    "meaning": "",
                    "label": row.get("label", ""),
                    "pattern": row.get("pattern", ""),
                    "source_file": "grammar.csv",
                }
            )

    counts = {
        "grammar_count": len(grammar_rows),
        "example_count": len(example_rows),
        "training_candidate_count": len(candidate_rows),
    }
    return rows, counts


def correction_variant(item: dict[str, str]) -> str:
    sentence = item.get("sentence", "")
    label = item.get("label", "")
    if label == "地点へ行きます" or "へ行きます" in sentence or "に行きます" in sentence:
        return sentence.replace("へ行きます", "を行きます").replace("に行きます", "を行きます")
    if label == "过去式疑问句" and "何をしましたか" in sentence:
        return sentence.replace("何をしましたか", "何しましたか")
    if label == "名词否定" and "じゃありません" in sentence:
        return sentence.replace("じゃありません", "ありません")
    if label == "指示连体词" and sentence.startswith("この"):
        return sentence.replace("この", "これ", 1)
    if label == "指示代词" and sentence.startswith("それ"):
        return sentence.replace("それ", "その", 1)
    return ""


def fill_blank_variant(item: dict[str, str]) -> dict[str, str] | None:
    sentence = item.get("sentence", "")
    context = f"{item.get('label', '')} {item.get('pattern', '')}"
    if not sentence:
        return None
    if "から" in sentence and "まで" in sentence:
        return {"prompt_sentence": sentence.replace("から", "（　）", 1).replace("まで", "（　）", 1), "answer": "から／まで"}
    if "と" in sentence and ("名詞1と名詞2" in context or "並列" in context or "并列" in context):
        return {"prompt_sentence": sentence.replace("と", "（　）", 1), "answer": "と"}
    if "時間" in context or "时间" in context or "动作时间" in context:
        match = re.search(r"([0-9０-９一二三四五六七八九十百半]+時(?:半|[0-9０-９一二三四五六七八九十]+分)?|[0-9０-９一二三四五六七八九十]+月[0-9０-９一二三四五六七八九十]+日)に", sentence)
        if match:
            return {"prompt_sentence": sentence[: match.end() - 1] + "（　）" + sentence[match.end():], "answer": "に"}
    if any(key in context for key in ("動詞", "动词", "时态", "状態", "状态")):
        for token in ("ませんでした", "ません", "ました", "ます"):
            if sentence.endswith(f"{token}。") or sentence.endswith(token):
                return {"prompt_sentence": re.sub(f"{re.escape(token)}。?$", "（　）。" if sentence.endswith("。") else "（　）", sentence, count=1), "answer": token}
    for ending, answer in (("ですよ。", "よ"), ("ますよ。", "よ"), ("ですね。", "ね"), ("ますね。", "ね")):
        if sentence.endswith(ending):
            return {"prompt_sentence": sentence[:-2] + "（　）。", "answer": answer}
    for token in ("ませんか", "ましょう", "じゃありません", "この", "それ", "へ", "に", "を"):
        if token in sentence:
            return {"prompt_sentence": sentence.replace(token, "（　）", 1), "answer": token}
    return None


def compact_missing(items: list[dict[str, str]]) -> list[dict[str, str]]:
    grouped: dict[tuple[str, str], list[str]] = defaultdict(list)
    for item in items:
        key = (item.get("label", "") or "unknown", item.get("pattern", "") or "")
        if len(grouped[key]) < 5:
            grouped[key].append(item.get("sentence", ""))
    return [
        {"label": label, "pattern": pattern, "examples": examples}
        for (label, pattern), examples in sorted(grouped.items())
    ]


def recommendations_for(missing_fill: list[dict[str, str]], missing_correction: list[dict[str, str]]) -> list[str]:
    recs: list[str] = []
    for label in sorted({item.get("label") or "unknown" for item in missing_fill}):
        recs.append(f"为「{label}」补充填空题生成规则。")
    for label in sorted({item.get("label") or "unknown" for item in missing_correction}):
        recs.append(f"为「{label}」补充纠错题生成规则。")
    return recs[:20]


def write_reports(report: dict[str, Any]) -> dict[str, str]:
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    stem = f"{report['subject']}_{report['course']}_lesson_{report['lesson']}"
    json_path = REPORT_DIR / f"{stem}.json"
    md_path = REPORT_DIR / f"{stem}.md"
    json_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    md = [
        f"# Exercise Coverage Report: {report['subject']} / {report['course']} / lesson {report['lesson']}",
        "",
        f"- grammar_count: {report['grammar_count']}",
        f"- example_count: {report['example_count']}",
        f"- training_candidate_count: {report['training_candidate_count']}",
        f"- translate_zh_to_ja_count: {report['translate_zh_to_ja_count']}",
        f"- correction_count: {report['correction_count']}",
        f"- fill_blank_count: {report['fill_blank_count']}",
        "",
        "## Missing Fill Blank Rules",
    ]
    for item in report["missing_fill_blank_rules"]:
        md.append(f"- {item['label']} / {item['pattern']}: {'；'.join(item['examples'])}")
    md.append("\n## Missing Correction Rules")
    for item in report["missing_correction_rules"]:
        md.append(f"- {item['label']} / {item['pattern']}: {'；'.join(item['examples'])}")
    md.append("\n## Recommendations")
    for rec in report["recommendations"]:
        md.append(f"- {rec}")
    md_path.write_text("\n".join(md) + "\n", encoding="utf-8")
    return {"json": str(json_path.relative_to(PROJECT_ROOT)), "md": str(md_path.relative_to(PROJECT_ROOT))}


def audit_lesson_coverage(subject: str, course: str, lesson: str, write_report: bool = True) -> dict[str, Any]:
    lesson_value = str(lesson).removeprefix("lesson_").zfill(3)
    rows, counts = material_rows(subject, course, lesson_value)
    translate_rows = [row for row in rows if row.get("meaning")]
    correction_rows = [row for row in rows if correction_variant(row) and correction_variant(row) != row.get("sentence")]
    fill_rows = [row for row in rows if fill_blank_variant(row)]
    missing_fill = [row for row in rows if not fill_blank_variant(row)]
    missing_correction = [row for row in rows if not correction_variant(row)]
    unknown_labels = [row for row in rows if not row.get("label") or row.get("label", "").lower() == "unknown"]
    report: dict[str, Any] = {
        "subject": subject,
        "course": course,
        "lesson": lesson_value,
        "generated_at": datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"),
        **counts,
        "material_sentence_count": len(rows),
        "translate_zh_to_ja_count": len(translate_rows),
        "correction_count": len(correction_rows),
        "fill_blank_count": len(fill_rows),
        "missing_fill_blank_rules": compact_missing(missing_fill),
        "missing_correction_rules": compact_missing(missing_correction),
        "unknown_labels": compact_missing(unknown_labels),
        "recommendations": recommendations_for(missing_fill, missing_correction),
        "checks": {
            "grammar_csv_loaded": counts["grammar_count"] > 0,
            "examples_csv_loaded": counts["example_count"] > 0,
            "training_candidates_csv_loaded": counts["training_candidate_count"] > 0,
        },
    }
    if write_report:
        report["report_paths"] = write_reports(report)
    return report


def available_lessons(subject: str, course: str) -> list[str]:
    base = STRUCTURED_DIR / subject / course
    if not base.exists():
        return []
    return sorted(path.name.removeprefix("lesson_") for path in base.glob("lesson_*") if path.is_dir())


def audit_all_lessons(subject: str, course: str, write_report: bool = True) -> dict[str, Any]:
    reports = [audit_lesson_coverage(subject, course, lesson, write_report=write_report) for lesson in available_lessons(subject, course)]
    return {"subject": subject, "course": course, "lessons": reports}


def main() -> None:
    parser = argparse.ArgumentParser(description="Audit exercise generation coverage for structured textbook data.")
    parser.add_argument("--subject", default="japanese")
    parser.add_argument("--course", default="minna_no_nihongo")
    parser.add_argument("--lesson", default="")
    parser.add_argument("--all-lessons", action="store_true")
    args = parser.parse_args()
    if args.all_lessons:
        result = audit_all_lessons(args.subject, args.course)
    else:
        if not args.lesson:
            raise SystemExit("--lesson is required unless --all-lessons is used.")
        result = audit_lesson_coverage(args.subject, args.course, args.lesson)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
