from __future__ import annotations

import argparse
import csv
import json
import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parents[1]
STRUCTURED_ROOT = PROJECT_ROOT / "data" / "structured"
LABEL_REGISTRY_PATH = PROJECT_ROOT / "data" / "label_registry.json"
BATCH_CANDIDATES_PATH = PROJECT_ROOT / "data" / "review" / "batch_training_candidates_lesson001_016.csv"
REPORT_DIR = PROJECT_ROOT / "data" / "reports" / "training_batch"
SUGGESTION_DIR = PROJECT_ROOT / "data" / "review"


@dataclass
class LabelStat:
    label: str
    occurrence_count: int = 0
    lessons: set[str] = field(default_factory=set)
    patterns: Counter[str] = field(default_factory=Counter)
    examples: list[dict[str, str]] = field(default_factory=list)
    explanations: Counter[str] = field(default_factory=Counter)
    quality_flags: Counter[str] = field(default_factory=Counter)
    sources: Counter[str] = field(default_factory=Counter)


def clean(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip()


def normalize_lesson(value: Any) -> str:
    text = clean(value)
    text = text.replace("lesson_", "").replace("lesson", "")
    return text.zfill(3) if text.isdigit() else text


def parse_lessons(raw: str) -> list[str]:
    lessons = [normalize_lesson(part) for part in raw.split(",") if clean(part)]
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
    with path.open("r", encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def load_registry() -> dict[str, dict[str, Any]]:
    if not LABEL_REGISTRY_PATH.exists():
        return {}
    data = json.loads(LABEL_REGISTRY_PATH.read_text(encoding="utf-8"))
    registry: dict[str, dict[str, Any]] = {}
    for item in data:
        label = clean(item.get("label"))
        if label:
            registry[label] = item
    return registry


def split_example(raw: str) -> tuple[str, str]:
    text = clean(raw)
    if "|" in text:
        sentence, meaning = text.split("|", 1)
        return clean(sentence), clean(meaning)
    return text, ""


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


def first_value(row: dict[str, str], names: list[str]) -> str:
    for name in names:
        value = clean(row.get(name))
        if value:
            return value
    return ""


def add_example(stat: LabelStat, sentence: str, meaning: str = "") -> None:
    sentence = clean(sentence)
    if not sentence:
        return
    if any(item["sentence"] == sentence for item in stat.examples):
        return
    if len(stat.examples) < 10:
        stat.examples.append({"sentence": sentence, "meaning": clean(meaning)})


def observe(
    stats: dict[str, LabelStat],
    *,
    label: str,
    lesson: str,
    pattern: str = "",
    example: str = "",
    meaning: str = "",
    explanation: str = "",
    source: str = "",
    quality_flags: str = "",
) -> None:
    label = clean(label)
    if not label:
        return
    lesson = normalize_lesson(lesson)
    stat = stats.setdefault(label, LabelStat(label=label))
    stat.occurrence_count += 1
    if lesson:
        stat.lessons.add(lesson)
    if clean(pattern):
        stat.patterns[clean(pattern)] += 1
    if clean(explanation):
        stat.explanations[clean(explanation)] += 1
    if source:
        stat.sources[source] += 1
    for flag in clean(quality_flags).split(";"):
        if flag:
            stat.quality_flags[flag] += 1
    add_example(stat, example, meaning)


def collect_structured_stats(subject: str, course: str, lessons: list[str]) -> dict[str, LabelStat]:
    stats: dict[str, LabelStat] = {}
    seen_samples: set[tuple[str, str, str]] = set()
    seen_grammar: set[tuple[str, str, str]] = set()

    for lesson in lessons:
        lesson_dir = STRUCTURED_ROOT / subject / course / f"lesson_{lesson}"

        for row in read_csv_rows(lesson_dir / "training_candidates.csv"):
            label = first_value(row, ["label", "grammar_label", "target_label"])
            text = first_value(row, ["text", "sentence", "example"])
            key = (lesson, label, text)
            if key in seen_samples:
                continue
            seen_samples.add(key)
            observe(
                stats,
                label=label,
                lesson=first_value(row, ["lesson"]) or lesson,
                pattern=first_value(row, ["pattern", "grammar_pattern", "target_pattern"]),
                example=text,
                meaning=first_value(row, ["meaning", "translation", "zh", "chinese"]),
                explanation=first_value(row, ["explanation", "description", "grammar_explanation"]),
                source=str(lesson_dir / "training_candidates.csv"),
            )

        for row in read_csv_rows(lesson_dir / "examples.csv"):
            label = first_value(row, ["label", "grammar_label", "target_label"])
            text = first_value(row, ["sentence", "text", "example"])
            key = (lesson, label, text)
            if key in seen_samples:
                continue
            seen_samples.add(key)
            observe(
                stats,
                label=label,
                lesson=first_value(row, ["lesson"]) or lesson,
                pattern=first_value(row, ["pattern", "grammar_pattern", "target_pattern"]),
                example=text,
                meaning=first_value(row, ["meaning", "translation", "zh", "chinese"]),
                source=str(lesson_dir / "examples.csv"),
            )

        for row in read_csv_rows(lesson_dir / "grammar.csv"):
            label = first_value(row, ["label"])
            pattern = first_value(row, ["pattern"])
            grammar_key = (lesson, label, pattern)
            examples = parse_examples_field(row.get("examples"))
            if examples:
                for raw_example in examples:
                    sentence, meaning = split_example(raw_example)
                    key = (lesson, label, sentence)
                    if key in seen_samples:
                        continue
                    seen_samples.add(key)
                    observe(
                        stats,
                        label=label,
                        lesson=first_value(row, ["lesson"]) or lesson,
                        pattern=pattern,
                        example=sentence,
                        meaning=meaning,
                        explanation=first_value(row, ["explanation"]),
                        source=str(lesson_dir / "grammar.csv"),
                    )
            elif grammar_key not in seen_grammar:
                seen_grammar.add(grammar_key)
                observe(
                    stats,
                    label=label,
                    lesson=first_value(row, ["lesson"]) or lesson,
                    pattern=pattern,
                    explanation=first_value(row, ["explanation"]),
                    source=str(lesson_dir / "grammar.csv"),
                )
    return stats


def merge_batch_flags(stats: dict[str, LabelStat], lessons: list[str]) -> None:
    allowed_lessons = set(lessons)
    for row in read_csv_rows(BATCH_CANDIDATES_PATH):
        lesson = normalize_lesson(row.get("lesson"))
        if lesson not in allowed_lessons:
            continue
        label = clean(row.get("label"))
        if not label:
            continue
        stat = stats.setdefault(label, LabelStat(label=label))
        for flag in clean(row.get("quality_flags")).split(";"):
            if flag:
                stat.quality_flags[flag] += 1


MERGE_GROUPS = [
    {
        "labels": ["动词状态", "動詞ます", "动词ます", "动词时态"],
        "canonical_priority": ["动词时态", "动词状态"],
        "reason": "都在描述动词礼貌形及其时态/否定变化，建议统一命名或明确层级。",
    },
    {
        "labels": ["移动方向", "地点へ行きます", "移动目的地"],
        "canonical_priority": ["移动方向", "地点へ行きます"],
        "reason": "都在描述「へ／に」表示移动方向或目的地，建议统一或建立别名映射。",
    },
    {
        "labels": ["句末助词", "终助词"],
        "canonical_priority": ["句末助词"],
        "reason": "中文术语接近，建议统一为一个 registry label。",
    },
    {
        "labels": ["否定判断", "名词否定", "名詞否定"],
        "canonical_priority": ["名词否定", "否定判断"],
        "reason": "都在描述名词句否定「じゃありません／ではありません」，建议统一或拆成教材标签与模型标签映射。",
    },
    {
        "labels": ["连体指示词", "指示连体词"],
        "canonical_priority": ["指示连体词", "连体指示词"],
        "reason": "都指「この／その／あの + 名词」，建议统一术语。",
    },
    {
        "labels": ["所在表达", "存在表达", "存在句", "存在场所"],
        "canonical_priority": ["存在句", "所在表达"],
        "reason": "都和「あります／います」及所在场所有关，建议区分存在句、所在位置或建立映射。",
    },
    {
        "labels": ["动作场所", "地点で动词"],
        "canonical_priority": ["地点で动词", "动作场所"],
        "reason": "都描述「で」表示动作发生地点，建议统一。",
    },
]


def merge_suggestions(labels: set[str], registry: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    suggestions: list[dict[str, Any]] = []
    registry_labels = set(registry)
    for group in MERGE_GROUPS:
        observed = [label for label in group["labels"] if label in labels]
        registered = [label for label in group["labels"] if label in registry_labels]
        if not observed:
            continue
        present = list(dict.fromkeys(observed + registered))
        canonical = next(
            (label for label in group["canonical_priority"] if label in registry_labels or label in labels),
            group["canonical_priority"][0],
        )
        suggestions.append(
            {
                "labels": list(dict.fromkeys(group["labels"])),
                "observed_labels": observed,
                "registered_labels": registered,
                "suggested_canonical": canonical,
                "reason": group["reason"],
            }
        )
    return suggestions


def most_common(counter: Counter[str], limit: int = 3) -> list[dict[str, Any]]:
    return [{"value": value, "count": count} for value, count in counter.most_common(limit)]


def choose_description(stat: LabelStat, registry_item: dict[str, Any] | None = None) -> str:
    if registry_item and clean(registry_item.get("description")):
        return clean(registry_item.get("description"))
    for explanation, _ in stat.explanations.most_common():
        if explanation:
            return explanation
    return "待补充：请根据教材语法说明补写通用解释。"


def build_audit(subject: str, course: str, lessons: list[str]) -> dict[str, Any]:
    registry = load_registry()
    registry_labels = set(registry)
    stats = collect_structured_stats(subject, course, lessons)
    merge_batch_flags(stats, lessons)

    labels = set(stats)
    missing = sorted(labels - registry_labels)
    existing = sorted(labels & registry_labels)
    label_rows: list[dict[str, Any]] = []
    for label in sorted(labels):
        stat = stats[label]
        label_rows.append(
            {
                "label": label,
                "occurrence_count": stat.occurrence_count,
                "lessons": sorted(stat.lessons),
                "common_patterns": most_common(stat.patterns, 5),
                "examples": stat.examples[:3],
                "in_registry": label in registry_labels,
                "quality_flags": dict(stat.quality_flags),
                "sources": dict(stat.sources),
            }
        )

    suggestions: list[dict[str, Any]] = []
    for label in missing:
        stat = stats[label]
        suggestions.append(
            {
                "label": label,
                "pattern": stat.patterns.most_common(1)[0][0] if stat.patterns else "",
                "description": choose_description(stat),
                "subject": subject,
                "course": course,
                "lessons": sorted(stat.lessons),
                "examples": [
                    f"{item['sentence']}|{item['meaning']}" if item["meaning"] else item["sentence"]
                    for item in stat.examples[:3]
                ],
                "occurrence_count": stat.occurrence_count,
                "source": "label_registry_audit",
                "review_status": "pending",
            }
        )

    return {
        "subject": subject,
        "course": course,
        "lessons": lessons,
        "total_label_count": len(labels),
        "existing_registry_label_count": len(existing),
        "missing_registry_label_count": len(missing),
        "existing_labels": existing,
        "missing_labels": missing,
        "label_stats": label_rows,
        "high_frequency_missing_labels": [
            row
            for row in sorted(
                [item for item in label_rows if not item["in_registry"]],
                key=lambda item: (-item["occurrence_count"], item["label"]),
            )[:20]
        ],
        "merge_suggestions": merge_suggestions(labels, registry),
        "registry_suggestions": suggestions,
    }


def write_outputs(audit: dict[str, Any], span: str) -> tuple[Path, Path, Path]:
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    SUGGESTION_DIR.mkdir(parents=True, exist_ok=True)
    json_path = REPORT_DIR / f"label_registry_audit_{span}.json"
    md_path = REPORT_DIR / f"label_registry_audit_{span}.md"
    suggestion_path = SUGGESTION_DIR / f"label_registry_suggestions_{span}.json"

    json_path.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    suggestion_path.write_text(
        json.dumps(audit["registry_suggestions"], ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    lines = [
        "# 标签字典补全审计报告",
        "",
        f"- 学科：{audit['subject']}",
        f"- 课程：{audit['course']}",
        f"- 课次：{', '.join(audit['lessons'])}",
        f"- 总 label 数：{audit['total_label_count']}",
        f"- 已在 registry 中：{audit['existing_registry_label_count']}",
        f"- 缺失 label 数：{audit['missing_registry_label_count']}",
        "",
        "## 高频缺失 Label 前 20",
        "",
    ]
    if audit["high_frequency_missing_labels"]:
        lines.append("| label | count | lessons | common pattern | examples |")
        lines.append("| --- | ---: | --- | --- | --- |")
        for row in audit["high_frequency_missing_labels"]:
            pattern = row["common_patterns"][0]["value"] if row["common_patterns"] else ""
            examples = "<br>".join(item["sentence"] for item in row["examples"])
            lines.append(
                f"| {row['label']} | {row['occurrence_count']} | {', '.join(row['lessons'])} | {pattern} | {examples} |"
            )
    else:
        lines.append("暂无缺失 label。")

    lines.extend(["", "## 建议合并或建立别名的 Label", ""])
    if audit["merge_suggestions"]:
        for item in audit["merge_suggestions"]:
            observed = f"当前出现：{' / '.join(item['observed_labels'])}。"
            lines.append(
                f"- {' / '.join(item['labels'])} -> 建议主标签：{item['suggested_canonical']}。{observed}{item['reason']}"
            )
    else:
        lines.append("- 暂无。")

    lines.extend(["", "## 缺失 Label 清单", ""])
    if audit["missing_labels"]:
        for label in audit["missing_labels"]:
            lines.append(f"- {label}")
    else:
        lines.append("- 暂无。")

    lines.extend(
        [
            "",
            "## 输出文件",
            "",
            f"- JSON 报告：{json_path}",
            f"- 候选 registry 增量：{suggestion_path}",
        ]
    )
    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return md_path, json_path, suggestion_path


def main() -> None:
    parser = argparse.ArgumentParser(description="审计第 1-16 课标签是否已进入 label_registry。")
    parser.add_argument("--subject", required=True)
    parser.add_argument("--course", required=True)
    parser.add_argument("--lessons", required=True)
    args = parser.parse_args()

    lessons = parse_lessons(args.lessons)
    audit = build_audit(args.subject, args.course, lessons)
    md_path, json_path, suggestion_path = write_outputs(audit, lesson_span(lessons))

    print("Label registry audit complete.")
    print(f"Total labels: {audit['total_label_count']}")
    print(f"In registry: {audit['existing_registry_label_count']}")
    print(f"Missing labels: {audit['missing_registry_label_count']}")
    print("Top missing labels:")
    for row in audit["high_frequency_missing_labels"][:20]:
        print(f"- {row['label']}: {row['occurrence_count']}")
    print(f"Report MD: {md_path}")
    print(f"Report JSON: {json_path}")
    print(f"Suggestions: {suggestion_path}")


if __name__ == "__main__":
    main()
