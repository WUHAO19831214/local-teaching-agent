from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

STRUCTURED_ROOT = PROJECT_ROOT / "data" / "structured"
REVIEW_DIR = PROJECT_ROOT / "data" / "review"
REPORT_DIR = PROJECT_ROOT / "data" / "reports" / "training_batch"
TRAINING_PATH = PROJECT_ROOT / "data" / "training.csv"
LABEL_REGISTRY_PATH = PROJECT_ROOT / "data" / "label_registry.json"
LABEL_ALIAS_MAP_PATH = PROJECT_ROOT / "data" / "label_alias_map.json"

OUTPUT_COLUMNS = [
    "text",
    "original_label",
    "label",
    "label_normalized",
    "pattern",
    "explanation",
    "meaning",
    "lesson",
    "subject",
    "course",
    "source_file",
    "status",
    "quality_flags",
]

TOPIC_LABELS_NOT_FOR_ANN = {
    "邮寄表达",
    "旅行感想",
    "点餐结账",
    "购物表达",
    "做客寒暄",
    "出租车表达",
    "操作说明",
    "询问商品位置",
    "询问家人",
    "询问营业时间",
    "初次拜访",
    "告辞寒暄",
    "开场表达",
    "自我介绍",
    "理解确认",
    "印象询问",
}


@dataclass
class BatchResult:
    output_csv: Path
    report_md: Path
    report_json: Path
    total_samples: int
    clean_samples: int
    risky_samples: int
    appended_samples: int = 0
    duplicate_training_samples: int = 0
    training_result: dict[str, Any] | None = None


def normalize_lesson(value: str | int) -> str:
    text = str(value).strip()
    text = text.replace("lesson_", "").replace("lesson", "")
    return text.zfill(3) if text.isdigit() else text


def parse_lessons(raw: str) -> list[str]:
    lessons = [normalize_lesson(item) for item in raw.split(",") if item.strip()]
    if not lessons:
        raise ValueError("--lessons 至少需要一个课次")
    return lessons


def lesson_span(lessons: list[str]) -> str:
    numeric = [lesson for lesson in lessons if lesson.isdigit()]
    if len(numeric) == len(lessons):
        return f"lesson{numeric[0]}_{numeric[-1]}"
    return "lesson_" + "_".join(lessons)


def clean(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, float) and pd.isna(value):
        return ""
    return str(value).strip()


def read_csv(path: Path) -> pd.DataFrame:
    if not path.exists():
        return pd.DataFrame()
    try:
        return pd.read_csv(path, keep_default_na=False)
    except pd.errors.EmptyDataError:
        return pd.DataFrame()


def load_label_registry() -> tuple[set[str], dict[str, dict[str, Any]]]:
    if not LABEL_REGISTRY_PATH.exists():
        return set(), {}
    data = json.loads(LABEL_REGISTRY_PATH.read_text(encoding="utf-8"))
    registry: dict[str, dict[str, Any]] = {}
    for item in data:
        label = clean(item.get("label"))
        if label:
            registry[label] = item
    return set(registry), registry


def load_label_alias_map() -> dict[str, str]:
    if not LABEL_ALIAS_MAP_PATH.exists():
        return {}
    data = json.loads(LABEL_ALIAS_MAP_PATH.read_text(encoding="utf-8"))
    return {clean(key): clean(value) for key, value in data.items() if clean(key) and clean(value)}


def normalize_sample_labels(
    samples: list[dict[str, str]],
    alias_map: dict[str, str],
    registry: dict[str, dict[str, Any]],
) -> list[dict[str, str]]:
    normalized_samples: list[dict[str, str]] = []
    for sample in samples:
        sample = dict(sample)
        original_label = clean(sample.get("label"))
        normalized_label = alias_map.get(original_label, original_label)
        registry_item = registry.get(normalized_label, {})
        sample["original_label"] = original_label
        sample["label"] = normalized_label
        sample["label_normalized"] = "true" if normalized_label != original_label else "false"
        if normalized_label != original_label:
            if not clean(sample.get("pattern")) and clean(registry_item.get("pattern")):
                sample["pattern"] = clean(registry_item.get("pattern"))
            if not clean(sample.get("explanation")) and clean(registry_item.get("description")):
                sample["explanation"] = clean(registry_item.get("description"))
        normalized_samples.append(sample)
    return normalized_samples


def grammar_map(grammar_df: pd.DataFrame) -> dict[str, dict[str, str]]:
    result: dict[str, dict[str, str]] = {}
    for _, row in grammar_df.iterrows():
        label = clean(row.get("label"))
        if not label:
            continue
        result[label] = {
            "pattern": clean(row.get("pattern")),
            "explanation": clean(row.get("explanation")),
        }
    return result


def split_example(raw: str) -> tuple[str, str]:
    if "|" in raw:
        sentence, meaning = raw.split("|", 1)
        return clean(sentence), clean(meaning)
    return clean(raw), ""


def parse_examples_field(value: Any) -> list[str]:
    text = clean(value)
    if not text:
        return []
    try:
        parsed = json.loads(text)
        if isinstance(parsed, list):
            return [clean(item) for item in parsed if clean(item)]
    except json.JSONDecodeError:
        pass
    return [clean(part) for part in re.split(r"[;\n]", text) if clean(part)]


def row_value(row: pd.Series, names: list[str]) -> str:
    for name in names:
        if name in row and clean(row.get(name)):
            return clean(row.get(name))
    return ""


def sample_from_row(
    *,
    row: pd.Series,
    lesson: str,
    subject: str,
    course: str,
    source_file: str,
    grammar_by_label: dict[str, dict[str, str]],
    registry: dict[str, dict[str, Any]],
) -> dict[str, str]:
    text = row_value(row, ["text", "sentence", "example", "examples"])
    label = row_value(row, ["label", "grammar_label", "target_label"])
    registry_item = registry.get(label, {})
    grammar_item = grammar_by_label.get(label, {})
    pattern = (
        row_value(row, ["pattern", "grammar_pattern", "target_pattern"])
        or clean(grammar_item.get("pattern"))
        or clean(registry_item.get("pattern"))
    )
    explanation = (
        row_value(row, ["explanation", "description", "grammar_explanation"])
        or clean(grammar_item.get("explanation"))
        or clean(registry_item.get("description"))
    )
    return {
        "text": text,
        "label": label,
        "pattern": pattern,
        "explanation": explanation,
        "meaning": row_value(row, ["meaning", "translation", "zh", "chinese"]),
        "lesson": normalize_lesson(row_value(row, ["lesson"]) or lesson),
        "subject": row_value(row, ["subject"]) or subject,
        "course": row_value(row, ["course"]) or course,
        "source_file": source_file,
        "status": "pending",
        "quality_flags": "",
    }


def grammar_samples(
    grammar_df: pd.DataFrame,
    *,
    lesson: str,
    subject: str,
    course: str,
    source_file: str,
) -> list[dict[str, str]]:
    samples: list[dict[str, str]] = []
    for _, row in grammar_df.iterrows():
        label = clean(row.get("label"))
        pattern = clean(row.get("pattern"))
        explanation = clean(row.get("explanation"))
        for raw_example in parse_examples_field(row.get("examples")):
            text, meaning = split_example(raw_example)
            samples.append(
                {
                    "text": text,
                    "label": label,
                    "pattern": pattern,
                    "explanation": explanation,
                    "meaning": meaning,
                    "lesson": lesson,
                    "subject": subject,
                    "course": course,
                    "source_file": source_file,
                    "status": "pending",
                    "quality_flags": "",
                }
            )
    return samples


def collect_lesson_samples(
    subject: str,
    course: str,
    lesson: str,
    registry: dict[str, dict[str, Any]],
) -> list[dict[str, str]]:
    lesson_dir = STRUCTURED_ROOT / subject / course / f"lesson_{lesson}"
    grammar_df = read_csv(lesson_dir / "grammar.csv")
    grammar_by_label = grammar_map(grammar_df)
    training_df = read_csv(lesson_dir / "training_candidates.csv")
    examples_df = read_csv(lesson_dir / "examples.csv")

    samples: list[dict[str, str]] = []
    if not training_df.empty:
        for _, row in training_df.iterrows():
            samples.append(
                sample_from_row(
                    row=row,
                    lesson=lesson,
                    subject=subject,
                    course=course,
                    source_file=str(lesson_dir / "training_candidates.csv"),
                    grammar_by_label=grammar_by_label,
                    registry=registry,
                )
            )
    else:
        if not examples_df.empty:
            for _, row in examples_df.iterrows():
                samples.append(
                    sample_from_row(
                        row=row,
                        lesson=lesson,
                        subject=subject,
                        course=course,
                        source_file=str(lesson_dir / "examples.csv"),
                        grammar_by_label=grammar_by_label,
                        registry=registry,
                    )
                )
        if not grammar_df.empty:
            samples.extend(
                grammar_samples(
                    grammar_df,
                    lesson=lesson,
                    subject=subject,
                    course=course,
                    source_file=str(lesson_dir / "grammar.csv"),
                )
            )
    return samples


GRAMMAR_EXPLANATION_MARKERS = [
    "表示",
    "用于",
    "用来",
    "助词",
    "句型",
    "语法",
    "形",
    "时",
    "疑问",
    "否定",
    "动作",
    "名词",
    "动词",
    "形容词",
    "接",
    "表达",
    "构成",
    "修饰",
]


def explanation_maybe_meaning(explanation: str, meaning: str) -> bool:
    explanation = clean(explanation)
    meaning = clean(meaning)
    if not explanation:
        return False
    if meaning and explanation == meaning:
        return True
    if any(marker in explanation for marker in GRAMMAR_EXPLANATION_MARKERS):
        return False
    has_japanese = bool(re.search(r"[\u3040-\u30ff\u4e00-\u9fff]", explanation))
    return len(explanation) <= 28 and has_japanese and explanation.endswith(("。", "！", "？"))


def add_quality_flags(samples: list[dict[str, str]], registry_labels: set[str]) -> list[dict[str, str]]:
    text_labels: dict[str, set[str]] = defaultdict(set)
    for sample in samples:
        text = clean(sample.get("text"))
        label = clean(sample.get("label"))
        if text and label:
            text_labels[text].add(label)

    seen: set[tuple[str, str]] = set()
    checked: list[dict[str, str]] = []
    for sample in samples:
        sample = {column: clean(sample.get(column)) for column in OUTPUT_COLUMNS}
        flags: list[str] = []
        original_label = sample["original_label"] or sample["label"]
        key = (sample["text"], sample["label"])
        if not sample["text"]:
            flags.append("empty_text")
        if not sample["label"]:
            flags.append("empty_label")
        if sample["label"].lower() in {"unknown", "未知", "未分类"}:
            flags.append("unknown_label")
        if sample["label"] and sample["label"] not in registry_labels:
            flags.append("label_not_in_registry")
        if original_label in TOPIC_LABELS_NOT_FOR_ANN:
            flags.append("topic_label_not_for_ann")
        if not sample["pattern"]:
            flags.append("empty_pattern")
        if not sample["explanation"]:
            flags.append("empty_explanation")
        elif explanation_maybe_meaning(sample["explanation"], sample["meaning"]):
            flags.append("explanation_maybe_meaning")
        if key in seen:
            flags.append("duplicate_text_label")
        else:
            seen.add(key)
        if sample["text"] and len(text_labels[sample["text"]]) > 1:
            flags.append("possible_multi_label_conflict")
        sample["quality_flags"] = ";".join(flags)
        checked.append(sample)
    return checked


def write_csv(path: Path, rows: list[dict[str, str]], columns: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        for row in rows:
            writer.writerow({column: row.get(column, "") for column in columns})


def summarize(samples: list[dict[str, str]]) -> dict[str, Any]:
    flag_counter: Counter[str] = Counter()
    for sample in samples:
        for flag in sample.get("quality_flags", "").split(";"):
            if flag:
                flag_counter[flag] += 1
    by_lesson = Counter(sample["lesson"] for sample in samples)
    by_label = Counter(sample["label"] for sample in samples if sample["label"])
    risky = sum(1 for sample in samples if sample.get("quality_flags"))
    return {
        "total_samples": len(samples),
        "clean_samples": len(samples) - risky,
        "risky_samples": risky,
        "flag_counts": dict(flag_counter),
        "lesson_counts": dict(sorted(by_lesson.items())),
        "label_counts": dict(sorted(by_label.items())),
    }


def write_reports(
    *,
    samples: list[dict[str, str]],
    output_csv: Path,
    report_json: Path,
    report_md: Path,
    subject: str,
    course: str,
    lessons: list[str],
    mode: str,
    appended_samples: int = 0,
    duplicate_training_samples: int = 0,
    training_result: dict[str, Any] | None = None,
) -> None:
    summary = summarize(samples)
    risky_examples = [sample for sample in samples if sample.get("quality_flags")][:30]
    report = {
        "subject": subject,
        "course": course,
        "lessons": lessons,
        "mode": mode,
        "output_csv": str(output_csv),
        "appended_samples": appended_samples,
        "duplicate_training_samples": duplicate_training_samples,
        "training_result": training_result,
        **summary,
        "risky_examples": risky_examples,
    }
    report_json.parent.mkdir(parents=True, exist_ok=True)
    report_json.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    lines = [
        "# ANN 批量训练样本质量报告",
        "",
        f"- 学科：{subject}",
        f"- 课程：{course}",
        f"- 课次：{', '.join(lessons)}",
        f"- 模式：{mode}",
        f"- 候选 CSV：{output_csv}",
        f"- 总样本数：{summary['total_samples']}",
        f"- 可直接应用样本数：{summary['clean_samples']}",
        f"- 风险/待处理样本数：{summary['risky_samples']}",
        f"- 本次新增写入 training.csv：{appended_samples}",
        f"- training.csv 已有重复：{duplicate_training_samples}",
        "",
        "## 每课样本数",
        "",
    ]
    for lesson, count in summary["lesson_counts"].items():
        lines.append(f"- lesson {lesson}: {count}")
    lines.extend(["", "## 每个 Label 样本数", ""])
    for label, count in summary["label_counts"].items():
        lines.append(f"- {label}: {count}")
    lines.extend(["", "## 质量标记", ""])
    if summary["flag_counts"]:
        for flag, count in summary["flag_counts"].items():
            lines.append(f"- {flag}: {count}")
    else:
        lines.append("- 未发现质量标记。")
    lines.extend(["", "## 风险样本示例", ""])
    if risky_examples:
        lines.append("| text | label | lesson | flags |")
        lines.append("| --- | --- | --- | --- |")
        for sample in risky_examples:
            lines.append(
                f"| {sample['text']} | {sample['label']} | {sample['lesson']} | {sample['quality_flags']} |"
            )
    else:
        lines.append("暂无风险样本。")
    if training_result:
        lines.extend(
            [
                "",
                "## ANN 训练结果",
                "",
                f"- 样本数：{training_result.get('samples')}",
                f"- 标签数：{training_result.get('labels')}",
                f"- 训练集 accuracy：{float(training_result.get('accuracy', 0.0)):.4f}",
            ]
        )
    report_md.parent.mkdir(parents=True, exist_ok=True)
    report_md.write_text("\n".join(lines) + "\n", encoding="utf-8")


def append_to_training(samples: list[dict[str, str]]) -> tuple[int, int]:
    clean_samples = [sample for sample in samples if not sample.get("quality_flags")]
    if TRAINING_PATH.exists():
        training_df = pd.read_csv(TRAINING_PATH, keep_default_na=False)
    else:
        training_df = pd.DataFrame(columns=["text", "label", "explanation", "pattern", "lesson"])
    existing = {
        (clean(row.get("text")), clean(row.get("label")))
        for _, row in training_df.iterrows()
        if clean(row.get("text")) and clean(row.get("label"))
    }
    append_rows: list[dict[str, str]] = []
    duplicates = 0
    for sample in clean_samples:
        key = (sample["text"], sample["label"])
        if key in existing:
            duplicates += 1
            continue
        existing.add(key)
        append_rows.append(
            {
                "text": sample["text"],
                "label": sample["label"],
                "explanation": sample["explanation"],
                "pattern": sample["pattern"],
                "lesson": sample["lesson"],
            }
        )
    if append_rows:
        combined = pd.concat([training_df, pd.DataFrame(append_rows)], ignore_index=True)
        combined = combined.drop_duplicates(subset=["text", "label"], keep="first")
        combined.to_csv(TRAINING_PATH, index=False)
    return len(append_rows), duplicates


def build_batch(subject: str, course: str, lessons: list[str], mode: str) -> BatchResult:
    REVIEW_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    registry_labels, registry = load_label_registry()
    alias_map = load_label_alias_map()
    samples: list[dict[str, str]] = []
    for lesson in lessons:
        samples.extend(collect_lesson_samples(subject, course, lesson, registry))
    samples = normalize_sample_labels(samples, alias_map, registry)
    samples = add_quality_flags(samples, registry_labels)

    span = lesson_span(lessons)
    output_csv = REVIEW_DIR / f"batch_training_candidates_{span}.csv"
    report_md = REPORT_DIR / f"{span}_data_quality.md"
    report_json = REPORT_DIR / f"{span}_data_quality.json"
    write_csv(output_csv, samples, OUTPUT_COLUMNS)

    appended = 0
    duplicates = 0
    training_result = None
    if mode in {"apply", "apply-and-train"}:
        appended, duplicates = append_to_training(samples)
    if mode == "apply-and-train":
        from scripts.train_ann import train_ann

        training_result = train_ann()

    write_reports(
        samples=samples,
        output_csv=output_csv,
        report_json=report_json,
        report_md=report_md,
        subject=subject,
        course=course,
        lessons=lessons,
        mode=mode,
        appended_samples=appended,
        duplicate_training_samples=duplicates,
        training_result=training_result,
    )
    summary = summarize(samples)
    return BatchResult(
        output_csv=output_csv,
        report_md=report_md,
        report_json=report_json,
        total_samples=summary["total_samples"],
        clean_samples=summary["clean_samples"],
        risky_samples=summary["risky_samples"],
        appended_samples=appended,
        duplicate_training_samples=duplicates,
        training_result=training_result,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="构建《大家的日语》ANN 基础标签批量训练样本。")
    parser.add_argument("--subject", required=True)
    parser.add_argument("--course", required=True)
    parser.add_argument("--lessons", required=True, help="例如 001,002,003")
    parser.add_argument("--mode", choices=["candidate", "apply", "apply-and-train"], default="candidate")
    args = parser.parse_args()

    lessons = parse_lessons(args.lessons)
    result = build_batch(args.subject, args.course, lessons, args.mode)
    print("ANN training batch complete.")
    print(f"Candidates: {result.output_csv}")
    print(f"Quality report: {result.report_md}")
    print(f"Total samples: {result.total_samples}")
    print(f"Clean samples: {result.clean_samples}")
    print(f"Risky samples: {result.risky_samples}")
    if args.mode in {"apply", "apply-and-train"}:
        print(f"Appended to training.csv: {result.appended_samples}")
        print(f"Already existed: {result.duplicate_training_samples}")
    if result.training_result:
        print(f"ANN training accuracy: {result.training_result['accuracy']:.4f}")


if __name__ == "__main__":
    main()
