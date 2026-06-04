from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.local_agent import LocalTeachingAgent
from app.ollama_client import ask_gemma, check_ollama_available, is_model_available


DEFAULT_INPUT = PROJECT_ROOT / "data" / "review" / "model_compare_samples_lesson001_016.csv"
DEFAULT_OUTPUT = (
    PROJECT_ROOT / "data" / "reports" / "model_compare" / "gemma4_e4b_vs_12b_mlx.md"
)
DEFAULT_SAMPLES = [
    ("京都へ行きます", "移动方向", "正确使用「へ」表示移动方向。"),
    ("京都を行きます", "移动方向", "目的地助词误用。"),
    ("学校行きます", "移动方向", "缺少目的地助词。"),
    ("ジュースを飲みます", "动作对象", "「を」表示动作对象。"),
    ("きのう何をしましたか", "过去式疑问句", "询问过去做了什么。"),
    ("サントスさんは学生じゃありません", "名词否定", "名词句否定。"),
    ("これはだれの傘ですか", "指示代词", "指示代词和所属疑问。"),
    ("この本はわたしのです", "指示连体词", "指示连体词修饰名词。"),
    ("マリアさん、このアイスクリーム、おいしいですよ", "句末助词", "句末「よ」提示或告知。"),
    ("毎朝6時に起きます", "动作时间", "具体时间后用「に」。"),
    ("銀行の休みは土曜日と日曜日です", "并列", "「と」连接两个名词。"),
]


def ensure_default_input(path: Path) -> None:
    if path.exists():
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["sentence", "target_label", "note"])
        writer.writerows(DEFAULT_SAMPLES)


def read_samples(path: Path) -> list[dict[str, str]]:
    ensure_default_input(path)
    with path.open("r", newline="", encoding="utf-8-sig") as f:
        return [
            {
                "sentence": str(row.get("sentence") or "").strip(),
                "target_label": str(row.get("target_label") or "").strip(),
                "note": str(row.get("note") or "").strip(),
            }
            for row in csv.DictReader(f)
            if str(row.get("sentence") or "").strip()
        ]


def compare_models(samples: list[dict[str, str]], models: list[str], timeout: float) -> dict[str, Any]:
    if not check_ollama_available():
        raise RuntimeError("未检测到 Ollama 服务，请先启动 Ollama 或运行 `ollama list`。")

    agent = LocalTeachingAgent()
    unavailable = [model for model in models if not is_model_available(model)]
    results: list[dict[str, Any]] = []
    summary = {
        model: {
            "total_elapsed": 0.0,
            "calls": 0,
            "failures": 0,
            "consecutive_failures": 0,
            "available": model not in unavailable,
        }
        for model in models
    }

    for sample in samples:
        sentence = sample["sentence"]
        prediction = agent.predict(sentence)
        label = sample["target_label"] or prediction.label
        explanation = agent.lookup_explanation(label)
        diagnosis = agent.rule_based_diagnosis(sentence, prediction.label)
        row: dict[str, Any] = {
            "sentence": sentence,
            "target_label": label,
            "note": sample.get("note", ""),
            "ann_label": prediction.label,
            "ann_confidence": prediction.confidence,
            "outputs": {},
        }
        for model in models:
            started = time.perf_counter()
            output = ""
            error = ""
            if summary[model]["consecutive_failures"] >= 2:
                error = "模型连续失败 2 次，已跳过后续样本，避免长时间卡住。"
            elif model in unavailable:
                error = f"本机未找到模型：{model}"
            else:
                try:
                    output = ask_gemma(
                        sentence=sentence,
                        label=label,
                        explanation=explanation,
                        diagnosis=diagnosis,
                        confidence=prediction.confidence,
                        model=model,
                        timeout=timeout,
                    ) or ""
                    if not output:
                        error = "模型未返回内容"
                except Exception as exc:  # noqa: BLE001 - keep comparison running.
                    error = f"{type(exc).__name__}: {exc}"
            elapsed = time.perf_counter() - started
            summary[model]["total_elapsed"] += elapsed
            summary[model]["calls"] += 1
            if error:
                summary[model]["failures"] += 1
                summary[model]["consecutive_failures"] += 1
            else:
                summary[model]["consecutive_failures"] = 0
            row["outputs"][model] = {
                "text": output,
                "elapsed_seconds": round(elapsed, 2),
                "error": error,
            }
        results.append(row)

    for model, item in summary.items():
        calls = int(item["calls"]) or 1
        item["average_elapsed_seconds"] = round(float(item["total_elapsed"]) / calls, 2)
        item["total_elapsed"] = round(float(item["total_elapsed"]), 2)
        item.pop("consecutive_failures", None)

    return {
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "models": models,
        "summary": summary,
        "samples": results,
    }


def manual_score_block() -> str:
    return """| 评分项 | 分数 |
|---|---|
| 中文解释是否准确 | 1-5 |
| 是否适合中国小学生理解 | 1-5 |
| 是否遵守简洁格式 | 1-5 |
| 是否避免输出思考过程 | 1-5 |
| 例句是否自然 | 1-5 |
| 是否稳定、不跑题 | 1-5 |
| 综合建议 | 保留 e4b / 切换 12b-mlx / 继续观察 |"""


def write_reports(report: dict[str, Any], md_path: Path) -> Path:
    md_path.parent.mkdir(parents=True, exist_ok=True)
    json_path = md_path.with_suffix(".json")
    json_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    lines = [
        "# Gemma 教学解释模型 A/B 对比",
        "",
        f"- 生成时间：{report['created_at']}",
        f"- 对比模型：{', '.join(report['models'])}",
        f"- 样本数量：{len(report['samples'])}",
        "",
        "## 汇总表",
        "",
        "| 模型 | 平均耗时 | 失败次数 | 人工评分平均值 | 优点 | 问题 | 建议 |",
        "|---|---:|---:|---|---|---|---|",
    ]
    for model in report["models"]:
        item = report["summary"][model]
        lines.append(
            f"| {model} | {item['average_elapsed_seconds']}s | {item['failures']} | 待填写 | 待填写 | 待填写 | 待填写 |"
        )

    for index, sample in enumerate(report["samples"], start=1):
        lines.extend(
            [
                "",
                f"## 样本 {index}: {sample['sentence']}",
                "",
                f"- 目标语法：{sample['target_label'] or '-'}",
                f"- ANN 初判：{sample['ann_label']}（{sample['ann_confidence']:.3f}）",
                f"- 备注：{sample['note'] or '-'}",
                "",
            ]
        )
        for model in report["models"]:
            output = sample["outputs"][model]
            lines.extend(
                [
                    f"### 模型：{model}",
                    "",
                    f"- 耗时：{output['elapsed_seconds']}s",
                    f"- 是否出错：{output['error'] or '否'}",
                    "",
                    "```text",
                    output["text"] or "(无输出)",
                    "```",
                    "",
                    manual_score_block(),
                    "",
                ]
            )

    md_path.write_text("\n".join(lines), encoding="utf-8")
    return json_path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Compare local Ollama teaching models.")
    parser.add_argument("--models", default="gemma4:e4b,gemma4:12b-mlx")
    parser.add_argument("--input", default=str(DEFAULT_INPUT))
    parser.add_argument("--output", default=str(DEFAULT_OUTPUT))
    parser.add_argument("--timeout", type=float, default=90.0)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    models = [item.strip() for item in args.models.split(",") if item.strip()]
    samples = read_samples(Path(args.input))
    report = compare_models(samples, models, timeout=args.timeout)
    json_path = write_reports(report, Path(args.output))
    print(f"样本数量：{len(samples)}")
    for model in models:
        item = report["summary"][model]
        print(f"{model}: 平均耗时 {item['average_elapsed_seconds']}s，失败 {item['failures']} 次")
    print(f"Markdown 报告：{args.output}")
    print(f"JSON 报告：{json_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
