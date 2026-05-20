from __future__ import annotations

import csv
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parents[1]
CONFLICT_PATH = PROJECT_ROOT / "data" / "review" / "diagnosis_conflicts.csv"
NO_ERROR_DIAGNOSIS = "未发现明显基础错误。"
CONFLICT_FIELDS = [
    "timestamp",
    "sentence",
    "ann_label",
    "ann_confidence",
    "rule_diagnosis",
    "gemma_suggested_label",
    "final_label",
    "final_diagnosis",
    "reason",
    "status",
]


def now_iso() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def has_meaningful_diagnosis(diagnosis: str | None) -> bool:
    if not diagnosis:
        return False
    return diagnosis.strip() not in {"", NO_ERROR_DIAGNOSIS}


def extract_gemma_suggested_label(gemma_text: str | None) -> str:
    if not gemma_text:
        return ""
    patterns = [
        r"建议(?:归档|标签|识别为|改为)[：:「\s]*([^」。\n，,]+)",
        r"应(?:归档|识别)?为[：:「\s]*([^」。\n，,]+)",
        r"更适合(?:归档)?为[：:「\s]*([^」。\n，,]+)",
        r"最终标签[：:\s「]*([^」。\n，,]+)",
    ]
    for pattern in patterns:
        match = re.search(pattern, gemma_text)
        if match:
            return match.group(1).strip("」 。“”")
    return ""


def gemma_reports_ann_conflict(gemma_text: str | None) -> bool:
    if not gemma_text:
        return False
    label_correct_markers = [
        "标签概念（",
        "标签概念",
        "标签是正确",
        "标签正确",
        "标签本身正确",
    ]
    if any(marker in gemma_text for marker in label_correct_markers) and "正确" in gemma_text:
        return False
    conflict_markers = [
        "ANN识别标签是",
        "ANN 识别标签是",
        "ANN识别错误",
        "ANN 识别错误",
        "ANN标签可能错误",
        "ANN 标签可能错误",
    ]
    return any(marker in gemma_text for marker in conflict_markers)


def is_existence_sentence(sentence: str) -> bool:
    return "にいます" in sentence or "にあります" in sentence


def can_archive_as_place_de_action(sentence: str) -> bool:
    return "で" in sentence and any(token in sentence for token in ("ます", "ました", "ませんか", "ましょう"))


def labels_compatible(ann_label: str, suggested_label: str) -> bool:
    if not suggested_label:
        return True
    if ann_label == suggested_label or ann_label in suggested_label or suggested_label in ann_label:
        return True
    compatibility_markers = [
        ("地点へ行きます", ("へ行きます", "移動先", "目的地", "方向助詞")),
        ("存在句", ("存在", "にいます", "にあります", "います", "あります")),
    ]
    for label, markers in compatibility_markers:
        if ann_label == label and any(marker in suggested_label for marker in markers):
            return True
    return False


def arbitrate_diagnosis(
    sentence: str,
    ann_label: str,
    ann_confidence: float,
    rule_diagnosis: str,
    gemma_text: str | None = None,
) -> dict[str, Any]:
    gemma_suggested_label = extract_gemma_suggested_label(gemma_text)
    final_label = ann_label
    final_diagnosis = rule_diagnosis if has_meaningful_diagnosis(rule_diagnosis) else ""
    archive_status = "safe"
    reason = "ANN置信度和规则诊断未发现冲突"

    if ann_confidence < 0.75:
        archive_status = "needs_review"
        reason = "ANN置信度较低，需要人工审核"

    if ann_label == "地点で动词" and not can_archive_as_place_de_action(sentence):
        archive_status = "conflict"
        reason = "ANN标签为地点で动词，但句子不符合「で」表示动作发生地点的条件"

    if gemma_reports_ann_conflict(gemma_text) and not labels_compatible(ann_label, gemma_suggested_label):
        archive_status = "conflict"
        reason = "Gemma复核发现ANN标签可能错误"

    if gemma_suggested_label and not labels_compatible(ann_label, gemma_suggested_label):
        archive_status = "conflict"
        reason = "ANN标签与Gemma复核建议不一致"

    if is_existence_sentence(sentence):
        final_label = "存在句"
        final_diagnosis = ""
        archive_status = "safe"
        reason = "规则识别为存在句，使用最终标签入档"
    elif ann_label == "地点で动词" and can_archive_as_place_de_action(sentence):
        final_label = ann_label

    return {
        "sentence": sentence,
        "ann_label": ann_label,
        "ann_confidence": float(ann_confidence),
        "rule_diagnosis": rule_diagnosis,
        "gemma_suggested_label": gemma_suggested_label,
        "final_label": final_label,
        "final_diagnosis": final_diagnosis,
        "archive_status": archive_status,
        "reason": reason,
    }


def append_diagnosis_conflict(arbitration: dict[str, Any], status: str = "pending") -> None:
    CONFLICT_PATH.parent.mkdir(parents=True, exist_ok=True)
    exists = CONFLICT_PATH.exists()
    with CONFLICT_PATH.open("a", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=CONFLICT_FIELDS)
        if not exists:
            writer.writeheader()
        writer.writerow(
            {
                "timestamp": now_iso(),
                "sentence": arbitration.get("sentence", ""),
                "ann_label": arbitration.get("ann_label", ""),
                "ann_confidence": f"{float(arbitration.get('ann_confidence', 0.0) or 0.0):.4f}",
                "rule_diagnosis": arbitration.get("rule_diagnosis", ""),
                "gemma_suggested_label": arbitration.get("gemma_suggested_label", ""),
                "final_label": arbitration.get("final_label", ""),
                "final_diagnosis": arbitration.get("final_diagnosis", ""),
                "reason": arbitration.get("reason", ""),
                "status": status,
            }
        )
