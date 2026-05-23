from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.local_agent import LocalTeachingAgent


TRAINING_PATH = PROJECT_ROOT / "data" / "training.csv"
REPORT_DIR = PROJECT_ROOT / "data" / "reports" / "training_batch"


def normalize_lesson(value: object) -> str:
    text = str(value).strip()
    text = text.replace("lesson_", "").replace("lesson", "")
    return text.zfill(3) if text.isdigit() else text


def parse_lessons(raw: str) -> list[str]:
    return [normalize_lesson(item) for item in raw.split(",") if item.strip()]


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


def evaluate(subject: str, course: str, lessons: list[str]) -> dict[str, Any]:
    df = pd.read_csv(TRAINING_PATH, keep_default_na=False)
    df["_lesson_norm"] = df.get("lesson", "").apply(normalize_lesson)
    filtered = df[df["_lesson_norm"].isin(set(lessons))].copy()
    if "subject" in filtered.columns:
        filtered = filtered[filtered["subject"].astype(str).isin([subject, ""])]
    if "course" in filtered.columns:
        filtered = filtered[filtered["course"].astype(str).isin([course, ""])]

    agent = LocalTeachingAgent(data_path=TRAINING_PATH)
    rows: list[dict[str, Any]] = []
    for _, row in filtered.iterrows():
        text = clean(row.get("text"))
        expected = clean(row.get("label"))
        if not text or not expected:
            continue
        prediction = agent.predict(text)
        rows.append(
            {
                "text": text,
                "lesson": normalize_lesson(row.get("lesson")),
                "expected_label": expected,
                "predicted_label": prediction.label,
                "confidence": prediction.confidence,
                "correct": prediction.label == expected,
            }
        )

    total = len(rows)
    correct = sum(1 for row in rows if row["correct"])
    by_lesson = Counter(row["lesson"] for row in rows)
    label_counts = Counter(row["expected_label"] for row in rows)
    label_correct: Counter[str] = Counter()
    for row in rows:
        if row["correct"]:
            label_correct[row["expected_label"]] += 1

    label_accuracy = {
        label: {
            "samples": count,
            "correct": label_correct[label],
            "accuracy": label_correct[label] / count if count else 0.0,
        }
        for label, count in sorted(label_counts.items())
    }
    low_sample_labels = [label for label, count in sorted(label_counts.items()) if count < 3]
    low_confidence = [row for row in rows if row["confidence"] < 0.75]
    confusions = [row for row in rows if not row["correct"]]
    suggested_labels = sorted({row["expected_label"] for row in confusions} | set(low_sample_labels))
    confusion_matrix: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    for row in rows:
        if not row["correct"]:
            confusion_matrix[row["expected_label"]][row["predicted_label"]] += 1

    return {
        "subject": subject,
        "course": course,
        "lessons": lessons,
        "total_samples": total,
        "total_labels": len(label_counts),
        "overall_accuracy": correct / total if total else 0.0,
        "lesson_counts": dict(sorted(by_lesson.items())),
        "label_counts": dict(sorted(label_counts.items())),
        "label_accuracy": label_accuracy,
        "low_sample_labels": low_sample_labels,
        "low_confidence_predictions": low_confidence,
        "confusion_samples": confusions,
        "confusion_matrix": {label: dict(preds) for label, preds in confusion_matrix.items()},
        "suggested_labels_to_expand": suggested_labels,
    }


def write_reports(report: dict[str, Any], span: str) -> tuple[Path, Path]:
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    json_path = REPORT_DIR / f"ann_eval_{span}.json"
    md_path = REPORT_DIR / f"ann_eval_{span}.md"
    json_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    lines = [
        "# ANN 按课次与标签评估报告",
        "",
        f"- 学科：{report['subject']}",
        f"- 课程：{report['course']}",
        f"- 课次：{', '.join(report['lessons'])}",
        f"- 总样本数：{report['total_samples']}",
        f"- 总 label 数：{report['total_labels']}",
        f"- 总 accuracy：{report['overall_accuracy']:.4f}",
        "",
        "## 每课样本数",
        "",
    ]
    for lesson, count in report["lesson_counts"].items():
        lines.append(f"- lesson {lesson}: {count}")
    lines.extend(["", "## 每个 Label 样本数与 Accuracy", ""])
    lines.append("| label | samples | accuracy |")
    lines.append("| --- | ---: | ---: |")
    for label, data in report["label_accuracy"].items():
        lines.append(f"| {label} | {data['samples']} | {data['accuracy']:.4f} |")
    lines.extend(["", "## 低样本 Label（少于 3 条）", ""])
    if report["low_sample_labels"]:
        for label in report["low_sample_labels"]:
            lines.append(f"- {label}")
    else:
        lines.append("- 暂无。")
    lines.extend(["", "## 低置信预测（confidence < 0.75）", ""])
    if report["low_confidence_predictions"]:
        lines.append("| lesson | text | expected | predicted | confidence |")
        lines.append("| --- | --- | --- | --- | ---: |")
        for row in report["low_confidence_predictions"][:80]:
            lines.append(
                f"| {row['lesson']} | {row['text']} | {row['expected_label']} | {row['predicted_label']} | {row['confidence']:.3f} |"
            )
    else:
        lines.append("- 暂无。")
    lines.extend(["", "## 混淆样本", ""])
    if report["confusion_samples"]:
        lines.append("| lesson | text | expected | predicted | confidence |")
        lines.append("| --- | --- | --- | --- | ---: |")
        for row in report["confusion_samples"][:80]:
            lines.append(
                f"| {row['lesson']} | {row['text']} | {row['expected_label']} | {row['predicted_label']} | {row['confidence']:.3f} |"
            )
    else:
        lines.append("- 暂无。")
    lines.extend(["", "## 建议补充样本的 Label", ""])
    if report["suggested_labels_to_expand"]:
        for label in report["suggested_labels_to_expand"]:
            lines.append(f"- {label}")
    else:
        lines.append("- 暂无。")
    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return json_path, md_path


def main() -> None:
    parser = argparse.ArgumentParser(description="按课次和标签评估当前 ANN 模型。")
    parser.add_argument("--subject", required=True)
    parser.add_argument("--course", required=True)
    parser.add_argument("--lessons", required=True)
    args = parser.parse_args()

    lessons = parse_lessons(args.lessons)
    report = evaluate(args.subject, args.course, lessons)
    json_path, md_path = write_reports(report, lesson_span(lessons))
    print("ANN evaluation complete.")
    print(f"Total samples: {report['total_samples']}")
    print(f"Total labels: {report['total_labels']}")
    print(f"Overall accuracy: {report['overall_accuracy']:.4f}")
    print(f"Report JSON: {json_path}")
    print(f"Report MD: {md_path}")


if __name__ == "__main__":
    main()
