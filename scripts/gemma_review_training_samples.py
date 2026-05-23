from __future__ import annotations

import argparse
import csv
import json
import random
import re
import sys
from pathlib import Path
from typing import Any

import pandas as pd
import requests


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.ollama_client import DEFAULT_MODEL, OLLAMA_BASE_URL, check_ollama_available


REVIEW_DIR = PROJECT_ROOT / "data" / "review"
REPORT_DIR = PROJECT_ROOT / "data" / "reports" / "training_batch"
RISK_FLAGS = {
    "label_not_in_registry",
    "explanation_maybe_meaning",
    "possible_multi_label_conflict",
    "unknown_label",
}

OUTPUT_COLUMNS = [
    "text",
    "current_label",
    "current_pattern",
    "current_explanation",
    "gemma_suggested_label",
    "gemma_suggested_pattern",
    "gemma_comment",
    "review_status",
]


def clean(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, float) and pd.isna(value):
        return ""
    return str(value).strip()


def select_rows(df: pd.DataFrame, sample_rate: float, include_risky: bool) -> pd.DataFrame:
    selected_indices: set[int] = set()
    if include_risky and "quality_flags" in df.columns:
        for index, row in df.iterrows():
            flags = {flag for flag in clean(row.get("quality_flags")).split(";") if flag}
            if flags & RISK_FLAGS:
                selected_indices.add(index)
    sample_rate = max(0.0, min(1.0, sample_rate))
    rng = random.Random(42)
    for index in df.index:
        if rng.random() < sample_rate:
            selected_indices.add(int(index))
    return df.loc[sorted(selected_indices)].copy()


def build_prompt(row: pd.Series) -> str:
    return f"""请复核下面这条日语 ANN 训练样本是否适合作为语法标签分类训练数据。

请只输出 JSON，不要输出 Markdown。
JSON 字段：
gemma_suggested_label
gemma_suggested_pattern
gemma_comment
review_status

review_status 可取：
ok
needs_fix
reject

样本：
text: {clean(row.get("text"))}
current_label: {clean(row.get("label"))}
current_pattern: {clean(row.get("pattern"))}
current_explanation: {clean(row.get("explanation"))}
meaning: {clean(row.get("meaning"))}
quality_flags: {clean(row.get("quality_flags"))}
"""


def parse_jsonish(text: str) -> dict[str, str]:
    try:
        parsed = json.loads(text)
        if isinstance(parsed, dict):
            return {str(key): clean(value) for key, value in parsed.items()}
    except json.JSONDecodeError:
        pass
    match = re.search(r"\{.*\}", text, flags=re.S)
    if match:
        try:
            parsed = json.loads(match.group(0))
            if isinstance(parsed, dict):
                return {str(key): clean(value) for key, value in parsed.items()}
        except json.JSONDecodeError:
            pass
    return {
        "gemma_suggested_label": "",
        "gemma_suggested_pattern": "",
        "gemma_comment": clean(text),
        "review_status": "needs_fix",
    }


def ask_gemma_for_review(row: pd.Series, model: str, timeout: float = 90.0) -> dict[str, str]:
    payload = {
        "model": model,
        "system": "你是一名日语教材训练样本审核助手，只做抽样复核，不自动改训练集。",
        "prompt": build_prompt(row),
        "stream": False,
    }
    response = requests.post(f"{OLLAMA_BASE_URL}/api/generate", json=payload, timeout=timeout)
    response.raise_for_status()
    data = response.json()
    return parse_jsonish(clean(data.get("response")))


def output_paths(input_path: Path) -> tuple[Path, Path]:
    suffix = "lesson001_016"
    match = re.search(r"(lesson\d+_\d+)", input_path.stem)
    if match:
        suffix = match.group(1)
    return (
        REVIEW_DIR / f"gemma_training_review_{suffix}.csv",
        REPORT_DIR / f"gemma_training_review_{suffix}.md",
    )


def write_outputs(output_csv: Path, report_md: Path, rows: list[dict[str, str]], skipped_reason: str = "") -> None:
    output_csv.parent.mkdir(parents=True, exist_ok=True)
    with output_csv.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=OUTPUT_COLUMNS)
        writer.writeheader()
        for row in rows:
            writer.writerow({column: row.get(column, "") for column in OUTPUT_COLUMNS})

    report_md.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# Gemma4 训练样本抽样复核报告",
        "",
        f"- 输出 CSV：{output_csv}",
        f"- 复核样本数：{len(rows)}",
    ]
    if skipped_reason:
        lines.append(f"- 状态：{skipped_reason}")
    if rows:
        lines.extend(["", "## 复核结果", "", "| text | current_label | suggested_label | status | comment |", "| --- | --- | --- | --- | --- |"])
        for row in rows:
            lines.append(
                f"| {row['text']} | {row['current_label']} | {row['gemma_suggested_label']} | {row['review_status']} | {row['gemma_comment']} |"
            )
    report_md.write_text("\n".join(lines) + "\n", encoding="utf-8")


def review_samples(input_path: Path, sample_rate: float, include_risky: bool, model: str) -> tuple[Path, Path, int]:
    if not input_path.exists():
        raise FileNotFoundError(f"输入文件不存在：{input_path}")
    output_csv, report_md = output_paths(input_path)
    df = pd.read_csv(input_path, keep_default_na=False)
    selected = select_rows(df, sample_rate, include_risky)
    if selected.empty:
        write_outputs(output_csv, report_md, [], "没有抽中需要复核的样本。")
        return output_csv, report_md, 0
    if not check_ollama_available():
        write_outputs(output_csv, report_md, [], "未检测到 Ollama，已跳过 Gemma 抽样复核。")
        return output_csv, report_md, 0

    rows: list[dict[str, str]] = []
    for _, row in selected.iterrows():
        try:
            gemma = ask_gemma_for_review(row, model=model)
        except requests.RequestException as exc:
            gemma = {
                "gemma_suggested_label": "",
                "gemma_suggested_pattern": "",
                "gemma_comment": f"Gemma 调用失败：{exc}",
                "review_status": "needs_fix",
            }
        rows.append(
            {
                "text": clean(row.get("text")),
                "current_label": clean(row.get("label")),
                "current_pattern": clean(row.get("pattern")),
                "current_explanation": clean(row.get("explanation")),
                "gemma_suggested_label": clean(gemma.get("gemma_suggested_label")),
                "gemma_suggested_pattern": clean(gemma.get("gemma_suggested_pattern")),
                "gemma_comment": clean(gemma.get("gemma_comment")),
                "review_status": clean(gemma.get("review_status")) or "needs_fix",
            }
        )
    write_outputs(output_csv, report_md, rows)
    return output_csv, report_md, len(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description="用 Gemma4 对 ANN 批量训练样本做可选抽样复核。")
    parser.add_argument("--input", required=True)
    parser.add_argument("--sample-rate", type=float, default=0.1)
    parser.add_argument("--include-risky", action="store_true")
    parser.add_argument("--model", default=DEFAULT_MODEL)
    args = parser.parse_args()

    output_csv, report_md, count = review_samples(
        input_path=PROJECT_ROOT / args.input if not Path(args.input).is_absolute() else Path(args.input),
        sample_rate=args.sample_rate,
        include_risky=args.include_risky,
        model=args.model,
    )
    print("Gemma review complete.")
    print(f"Reviewed samples: {count}")
    print(f"Review CSV: {output_csv}")
    print(f"Report MD: {report_md}")


if __name__ == "__main__":
    main()
