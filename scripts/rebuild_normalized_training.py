from __future__ import annotations

import argparse
import csv
import json
import re
import shutil
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

STRUCTURED_ROOT = PROJECT_ROOT / "data" / "structured"
TRAINING_PATH = PROJECT_ROOT / "data" / "training.csv"
LABEL_REGISTRY_PATH = PROJECT_ROOT / "data" / "label_registry.json"
LABEL_ALIAS_MAP_PATH = PROJECT_ROOT / "data" / "label_alias_map.json"
REPORT_DIR = PROJECT_ROOT / "data" / "reports" / "training_batch"
BACKUP_DIR = PROJECT_ROOT / "data" / "backups"

OUTPUT_COLUMNS = [
    "text",
    "label",
    "pattern",
    "explanation",
    "meaning",
    "lesson",
    "subject",
    "course",
    "original_label",
    "label_normalized",
    "source_file",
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
    "委婉拒绝",
}

SPECIFIC_PRIORITY = [
    "て形变化",
    "动词时态",
    "名词否定",
    "指示连体词",
    "指示代词",
    "存在句",
    "地点で动词",
    "移动方向",
    "交通手段",
    "动作对象",
    "动作时间",
    "起点终点",
    "句末助词",
    "判断句",
    "名词修饰",
    "名词省略",
    "名词连接",
    "动词分类",
    "动作名词",
    "并列",
    "位置表达",
    "数量表达",
    "频度表达",
    "い形容词过去",
    "い形容词连接",
    "な形容词连接",
    "形容词谓语",
    "形容词否定",
]

FUNCTION_PRIORITY = [
    "请求表达",
    "许可表达",
    "禁止表达",
    "愿望表达",
    "目的表达",
    "授受表达",
    "比较表达",
    "最高级表达",
    "原因表达",
    "转折表达",
    "状态习惯身份",
    "提议表达",
    "邀请表达",
    "选择疑问句",
    "疑问词",
]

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


@dataclass
class RebuildResult:
    output_path: Path
    report_md: Path
    report_json: Path
    conflicts_md: Path
    conflicts_json: Path
    raw_candidate_count: int
    clean_count: int
    final_label_count: int
    topic_excluded_count: int
    label_not_in_registry_count: int
    conflict_count: int
    backup_path: Path | None = None
    training_result: dict[str, Any] | None = None


def clean(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip()


def normalize_lesson(value: Any) -> str:
    text = clean(value).replace("lesson_", "").replace("lesson", "")
    return text.zfill(3) if text.isdigit() else text


def parse_lessons(raw: str) -> list[str]:
    lessons = [normalize_lesson(item) for item in raw.split(",") if clean(item)]
    if not lessons:
        raise ValueError("--lessons 至少需要一个课次")
    return lessons


def lesson_span(lessons: list[str]) -> str:
    numeric = [lesson for lesson in lessons if lesson.isdigit()]
    if len(numeric) == len(lessons):
        return f"lesson{numeric[0]}_{numeric[-1]}"
    return "lesson_" + "_".join(lessons)


def read_csv_rows(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    with path.open("r", newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: Path, rows: list[dict[str, str]], columns: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        for row in rows:
            writer.writerow({column: row.get(column, "") for column in columns})


def load_label_registry() -> dict[str, dict[str, Any]]:
    data = json.loads(LABEL_REGISTRY_PATH.read_text(encoding="utf-8"))
    return {clean(item.get("label")): item for item in data if clean(item.get("label"))}


def load_alias_map() -> dict[str, str]:
    if not LABEL_ALIAS_MAP_PATH.exists():
        return {}
    data = json.loads(LABEL_ALIAS_MAP_PATH.read_text(encoding="utf-8"))
    return {clean(key): clean(value) for key, value in data.items() if clean(key) and clean(value)}


def row_value(row: dict[str, str], names: list[str]) -> str:
    for name in names:
        value = clean(row.get(name))
        if value:
            return value
    return ""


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


def split_example(raw: str) -> tuple[str, str]:
    if "|" in raw:
        text, meaning = raw.split("|", 1)
        return clean(text), clean(meaning)
    return clean(raw), ""


def grammar_map(rows: list[dict[str, str]]) -> dict[str, dict[str, str]]:
    result: dict[str, dict[str, str]] = {}
    for row in rows:
        label = row_value(row, ["label"])
        if label:
            result[label] = {
                "pattern": row_value(row, ["pattern"]),
                "explanation": row_value(row, ["explanation"]),
            }
    return result


def sample_from_row(
    row: dict[str, str],
    *,
    lesson: str,
    subject: str,
    course: str,
    source_file: str,
    grammar_by_label: dict[str, dict[str, str]],
    registry: dict[str, dict[str, Any]],
) -> dict[str, str]:
    original_label = row_value(row, ["label", "grammar_label", "target_label"])
    grammar_item = grammar_by_label.get(original_label, {})
    registry_item = registry.get(original_label, {})
    return {
        "text": row_value(row, ["text", "sentence", "example", "examples"]),
        "original_label": original_label,
        "label": original_label,
        "pattern": row_value(row, ["pattern", "grammar_pattern", "target_pattern"])
        or clean(grammar_item.get("pattern"))
        or clean(registry_item.get("pattern")),
        "explanation": row_value(row, ["explanation", "description", "grammar_explanation"])
        or clean(grammar_item.get("explanation"))
        or clean(registry_item.get("description")),
        "meaning": row_value(row, ["meaning", "translation", "zh", "chinese"]),
        "lesson": normalize_lesson(row_value(row, ["lesson"]) or lesson),
        "subject": row_value(row, ["subject"]) or subject,
        "course": row_value(row, ["course"]) or course,
        "source_file": source_file,
    }


def collect_samples(subject: str, course: str, lessons: list[str], registry: dict[str, dict[str, Any]]) -> list[dict[str, str]]:
    samples: list[dict[str, str]] = []
    for lesson in lessons:
        lesson_dir = STRUCTURED_ROOT / subject / course / f"lesson_{lesson}"
        grammar_rows = read_csv_rows(lesson_dir / "grammar.csv")
        grammar_by_label = grammar_map(grammar_rows)
        training_rows = read_csv_rows(lesson_dir / "training_candidates.csv")
        examples_rows = read_csv_rows(lesson_dir / "examples.csv")

        if training_rows:
            for row in training_rows:
                samples.append(
                    sample_from_row(
                        row,
                        lesson=lesson,
                        subject=subject,
                        course=course,
                        source_file=str(lesson_dir / "training_candidates.csv"),
                        grammar_by_label=grammar_by_label,
                        registry=registry,
                    )
                )
            continue

        for row in examples_rows:
            samples.append(
                sample_from_row(
                    row,
                    lesson=lesson,
                    subject=subject,
                    course=course,
                    source_file=str(lesson_dir / "examples.csv"),
                    grammar_by_label=grammar_by_label,
                    registry=registry,
                )
            )

        for row in grammar_rows:
            original_label = row_value(row, ["label"])
            for raw_example in parse_examples_field(row.get("examples")):
                text, meaning = split_example(raw_example)
                samples.append(
                    {
                        "text": text,
                        "original_label": original_label,
                        "label": original_label,
                        "pattern": row_value(row, ["pattern"]),
                        "explanation": row_value(row, ["explanation"]),
                        "meaning": meaning,
                        "lesson": normalize_lesson(row_value(row, ["lesson"]) or lesson),
                        "subject": subject,
                        "course": course,
                        "source_file": str(lesson_dir / "grammar.csv"),
                    }
                )
    return samples


def explanation_maybe_meaning(explanation: str, meaning: str) -> bool:
    explanation = clean(explanation)
    meaning = clean(meaning)
    if not explanation:
        return False
    if meaning and explanation == meaning:
        return True
    if any(marker in explanation for marker in GRAMMAR_EXPLANATION_MARKERS):
        return False
    has_japanese_or_chinese = bool(re.search(r"[\u3040-\u30ff\u4e00-\u9fff]", explanation))
    return len(explanation) <= 28 and has_japanese_or_chinese and explanation.endswith(("。", "！", "？"))


def normalize_sample(sample: dict[str, str], alias_map: dict[str, str], registry: dict[str, dict[str, Any]]) -> dict[str, str]:
    sample = dict(sample)
    original_label = clean(sample.get("original_label") or sample.get("label"))
    normalized_label = alias_map.get(original_label, original_label)
    registry_item = registry.get(normalized_label, {})
    sample["original_label"] = original_label
    sample["label"] = normalized_label
    sample["label_normalized"] = "true" if original_label != normalized_label else "false"
    if not clean(sample.get("pattern")) and clean(registry_item.get("pattern")):
        sample["pattern"] = clean(registry_item.get("pattern"))
    if not clean(sample.get("explanation")) and clean(registry_item.get("description")):
        sample["explanation"] = clean(registry_item.get("description"))
    return {column: clean(sample.get(column)) for column in OUTPUT_COLUMNS}


def label_priority(label: str) -> int:
    if label in TOPIC_LABELS_NOT_FOR_ANN:
        return 900
    if label in SPECIFIC_PRIORITY:
        return SPECIFIC_PRIORITY.index(label)
    if label in FUNCTION_PRIORITY:
        return 100 + FUNCTION_PRIORITY.index(label)
    return 300


def sample_score(sample: dict[str, str]) -> tuple[int, int, int, str]:
    explanation_warning = 1 if explanation_maybe_meaning(sample.get("explanation", ""), sample.get("meaning", "")) else 0
    missing_pattern = 1 if not sample.get("pattern") else 0
    return (label_priority(sample["label"]), explanation_warning, missing_pattern, sample["label"])


def build_clean_training(
    samples: list[dict[str, str]],
    *,
    registry: dict[str, dict[str, Any]],
    alias_map: dict[str, str],
) -> tuple[list[dict[str, str]], dict[str, Any], list[dict[str, Any]], list[dict[str, Any]]]:
    registry_labels = set(registry)
    raw_count = len(samples)
    normalized = [normalize_sample(sample, alias_map, registry) for sample in samples]
    excluded: list[dict[str, Any]] = []
    valid: list[dict[str, str]] = []
    for sample in normalized:
        reasons: list[str] = []
        if not sample["text"]:
            reasons.append("empty_text")
        if not sample["label"]:
            reasons.append("empty_label")
        if sample["label"].lower() in {"unknown", "未知", "未分类"}:
            reasons.append("unknown_label")
        if sample["original_label"] in TOPIC_LABELS_NOT_FOR_ANN or sample["label"] in TOPIC_LABELS_NOT_FOR_ANN:
            reasons.append("topic_label_not_for_ann")
        if sample["label"] and sample["label"] not in registry_labels:
            reasons.append("label_not_in_registry")
        if reasons:
            excluded.append({"sample": sample, "reasons": reasons})
            continue
        valid.append(sample)

    by_key: dict[tuple[str, str], dict[str, str]] = {}
    duplicate_text_label = 0
    for sample in valid:
        key = (sample["text"], sample["label"])
        current = by_key.get(key)
        if current is None:
            by_key[key] = sample
        else:
            duplicate_text_label += 1
            if sample_score(sample) < sample_score(current):
                by_key[key] = sample

    by_text: dict[str, list[dict[str, str]]] = defaultdict(list)
    for sample in by_key.values():
        by_text[sample["text"]].append(sample)

    clean_rows: list[dict[str, str]] = []
    conflicts: list[dict[str, Any]] = []
    for text, candidates in by_text.items():
        labels = sorted({sample["label"] for sample in candidates})
        if len(labels) == 1:
            clean_rows.append(candidates[0])
            continue
        sorted_candidates = sorted(candidates, key=sample_score)
        selected = sorted_candidates[0]
        clean_rows.append(selected)
        dropped = [sample for sample in sorted_candidates[1:]]
        conflicts.append(
            {
                "text": text,
                "all_original_labels": sorted({sample["original_label"] for sample in candidates}),
                "all_normalized_labels": labels,
                "selected_label": selected["label"],
                "dropped_labels": sorted({sample["label"] for sample in dropped}),
                "reason": "同一句出现多个 normalized_label，按主语法优先级保留最高优先级标签。",
            }
        )

    clean_rows = sorted(clean_rows, key=lambda row: (normalize_lesson(row["lesson"]), row["label"], row["text"]))
    flag_counts = Counter(reason for item in excluded for reason in item["reasons"])
    warning_count = sum(
        1
        for row in clean_rows
        if explanation_maybe_meaning(row.get("explanation", ""), row.get("meaning", ""))
    )
    summary = {
        "raw_candidate_count": raw_count,
        "clean_training_count": len(clean_rows),
        "final_label_count": len({row["label"] for row in clean_rows}),
        "excluded_count": len(excluded),
        "topic_excluded_count": flag_counts.get("topic_label_not_for_ann", 0),
        "label_not_in_registry_count": flag_counts.get("label_not_in_registry", 0),
        "empty_text_count": flag_counts.get("empty_text", 0),
        "empty_label_count": flag_counts.get("empty_label", 0),
        "unknown_label_count": flag_counts.get("unknown_label", 0),
        "duplicate_text_label_count": duplicate_text_label,
        "multi_label_conflict_count": len(conflicts),
        "explanation_maybe_meaning_warning_count": warning_count,
    }
    return clean_rows, summary, excluded, conflicts


def write_conflict_reports(conflicts: list[dict[str, Any]], span: str) -> tuple[Path, Path]:
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    json_path = REPORT_DIR / f"normalized_training_conflicts_{span}.json"
    md_path = REPORT_DIR / f"normalized_training_conflicts_{span}.md"
    json_path.write_text(json.dumps({"conflict_count": len(conflicts), "conflicts": conflicts}, ensure_ascii=False, indent=2), encoding="utf-8")

    lines = ["# 规范化训练集多标签冲突报告", "", f"- 冲突数：{len(conflicts)}", ""]
    if conflicts:
        lines.extend(["| text | all_original_labels | all_normalized_labels | selected_label | dropped_labels | reason |", "| --- | --- | --- | --- | --- | --- |"])
        for item in conflicts[:120]:
            lines.append(
                f"| {item['text']} | {', '.join(item['all_original_labels'])} | {', '.join(item['all_normalized_labels'])} | {item['selected_label']} | {', '.join(item['dropped_labels'])} | {item['reason']} |"
            )
    else:
        lines.append("暂无多标签冲突。")
    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return md_path, json_path


def write_rebuild_reports(
    *,
    clean_rows: list[dict[str, str]],
    summary: dict[str, Any],
    excluded: list[dict[str, Any]],
    span: str,
    output_path: Path,
    mode: str,
    backup_path: Path | None = None,
    training_result: dict[str, Any] | None = None,
) -> tuple[Path, Path]:
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    json_path = REPORT_DIR / f"normalized_training_rebuild_{span}.json"
    md_path = REPORT_DIR / f"normalized_training_rebuild_{span}.md"
    label_counts = Counter(row["label"] for row in clean_rows)
    lesson_counts = Counter(normalize_lesson(row["lesson"]) for row in clean_rows)
    low_sample_labels = [label for label, count in sorted(label_counts.items()) if count < 3]
    excluded_counts = Counter(reason for item in excluded for reason in item["reasons"])
    report = {
        **summary,
        "mode": mode,
        "output_path": str(output_path),
        "backup_path": str(backup_path) if backup_path else "",
        "training_result": training_result,
        "label_counts": dict(sorted(label_counts.items())),
        "lesson_counts": dict(sorted(lesson_counts.items())),
        "excluded_reason_counts": dict(excluded_counts),
        "low_sample_labels": low_sample_labels,
        "suggested_labels_to_expand": low_sample_labels,
        "excluded_examples": excluded[:80],
    }
    json_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    lines = [
        "# 规范化 training.csv 重建报告",
        "",
        f"- 模式：{mode}",
        f"- 输出 clean training：{output_path}",
        f"- 原始候选样本数：{summary['raw_candidate_count']}",
        f"- clean_training 样本数：{summary['clean_training_count']}",
        f"- 最终 label 数：{summary['final_label_count']}",
        f"- 被排除 topic 标签数量：{summary['topic_excluded_count']}",
        f"- label_not_in_registry 数量：{summary['label_not_in_registry_count']}",
        f"- 多标签冲突数量：{summary['multi_label_conflict_count']}",
        f"- explanation 疑似句意警告：{summary['explanation_maybe_meaning_warning_count']}",
    ]
    if backup_path:
        lines.append(f"- 旧 training.csv 备份：{backup_path}")
    if training_result:
        lines.extend(
            [
                f"- ANN 训练样本数：{training_result.get('samples')}",
                f"- ANN label 数：{training_result.get('labels')}",
                f"- ANN training accuracy：{float(training_result.get('accuracy', 0.0)):.4f}",
            ]
        )

    lines.extend(["", "## 每课样本数", ""])
    for lesson, count in sorted(lesson_counts.items()):
        lines.append(f"- lesson {lesson}: {count}")
    lines.extend(["", "## 每个 Label 样本数", "", "| label | count |", "| --- | ---: |"])
    for label, count in sorted(label_counts.items()):
        lines.append(f"| {label} | {count} |")
    lines.extend(["", "## 少于 3 条样本的 Label", ""])
    if low_sample_labels:
        for label in low_sample_labels:
            lines.append(f"- {label}")
    else:
        lines.append("- 暂无。")
    lines.extend(["", "## 排除原因统计", ""])
    for reason, count in sorted(excluded_counts.items()):
        lines.append(f"- {reason}: {count}")
    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return md_path, json_path


def backup_training_csv() -> Path:
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = BACKUP_DIR / f"training_before_normalized_rebuild_{timestamp}.csv"
    shutil.copy2(TRAINING_PATH, backup_path)
    return backup_path


def rebuild_training(subject: str, course: str, lessons: list[str], output: Path, mode: str) -> RebuildResult:
    registry = load_label_registry()
    alias_map = load_alias_map()
    samples = collect_samples(subject, course, lessons, registry)
    clean_rows, summary, excluded, conflicts = build_clean_training(samples, registry=registry, alias_map=alias_map)
    write_csv(output, clean_rows, OUTPUT_COLUMNS)
    span = lesson_span(lessons)
    conflicts_md, conflicts_json = write_conflict_reports(conflicts, span)

    backup_path = None
    training_result = None
    if mode in {"apply", "apply-and-train"}:
        backup_path = backup_training_csv()
        write_csv(TRAINING_PATH, clean_rows, OUTPUT_COLUMNS)
    if mode == "apply-and-train":
        from scripts.train_ann import train_ann

        training_result = train_ann()

    report_md, report_json = write_rebuild_reports(
        clean_rows=clean_rows,
        summary=summary,
        excluded=excluded,
        span=span,
        output_path=output,
        mode=mode,
        backup_path=backup_path,
        training_result=training_result,
    )
    return RebuildResult(
        output_path=output,
        report_md=report_md,
        report_json=report_json,
        conflicts_md=conflicts_md,
        conflicts_json=conflicts_json,
        raw_candidate_count=summary["raw_candidate_count"],
        clean_count=summary["clean_training_count"],
        final_label_count=summary["final_label_count"],
        topic_excluded_count=summary["topic_excluded_count"],
        label_not_in_registry_count=summary["label_not_in_registry_count"],
        conflict_count=summary["multi_label_conflict_count"],
        backup_path=backup_path,
        training_result=training_result,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="重建规范化 training.csv，避免旧标签污染 ANN。")
    parser.add_argument("--subject", required=True)
    parser.add_argument("--course", required=True)
    parser.add_argument("--lessons", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--mode", choices=["dry-run", "apply", "apply-and-train"], default="dry-run")
    args = parser.parse_args()

    lessons = parse_lessons(args.lessons)
    output = Path(args.output)
    if not output.is_absolute():
        output = PROJECT_ROOT / output
    result = rebuild_training(args.subject, args.course, lessons, output, args.mode)
    print("Normalized training rebuild complete.")
    print(f"Mode: {args.mode}")
    print(f"Raw candidates: {result.raw_candidate_count}")
    print(f"Clean training samples: {result.clean_count}")
    print(f"Final labels: {result.final_label_count}")
    print(f"Topic excluded: {result.topic_excluded_count}")
    print(f"Label not in registry: {result.label_not_in_registry_count}")
    print(f"Multi-label conflicts: {result.conflict_count}")
    print(f"Clean CSV: {result.output_path}")
    print(f"Rebuild report: {result.report_md}")
    print(f"Conflict report: {result.conflicts_md}")
    if result.backup_path:
        print(f"Backup: {result.backup_path}")
    if result.training_result:
        print(f"ANN training accuracy: {result.training_result['accuracy']:.4f}")


if __name__ == "__main__":
    main()
