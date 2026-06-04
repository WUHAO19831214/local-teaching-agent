from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.ollama_client import (  # noqa: E402
    OLLAMA_BASE_URL,
    OLLAMA_SESSION,
    SYSTEM_PROMPT,
    build_teaching_prompt,
    check_ollama_available,
)


REPORT_DIR = PROJECT_ROOT / "data" / "reports" / "model_compare"
REPORT_JSON = REPORT_DIR / "debug_ollama_teaching_model.json"
REPORT_MD = REPORT_DIR / "debug_ollama_teaching_model.md"
QUALITY_CASES = [
    {
        "sentence": "京都へ行きます",
        "label": "移动方向",
        "explanation": "「へ」表示移动方向，意思是去京都。",
        "diagnosis": "未发现明显基础错误。",
    },
    {
        "sentence": "ジュースを飲みます",
        "label": "动作对象",
        "explanation": "「を」表示动作对象。",
        "diagnosis": "未发现明显基础错误。",
    },
    {
        "sentence": "マリアさん、このアイスクリーム、おいしいですよ。",
        "label": "句末助词",
        "explanation": "「よ」用于提醒、告知或强调。",
        "diagnosis": "未发现明显基础错误。",
    },
]


def str_to_bool(value: str) -> bool:
    normalized = str(value).strip().lower()
    if normalized in {"true", "1", "yes", "y"}:
        return True
    if normalized in {"false", "0", "no", "n"}:
        return False
    raise argparse.ArgumentTypeError("--stream 只能是 true 或 false")


def build_payload(
    model: str,
    sentence: str,
    label: str,
    explanation: str,
    diagnosis: str,
    stream: bool,
) -> dict[str, Any]:
    return {
        "model": model,
        "system": SYSTEM_PROMPT,
        "prompt": build_teaching_prompt(
            sentence=sentence,
            label=label,
            explanation=explanation,
            diagnosis=diagnosis,
        ),
        "stream": stream,
        "options": {
            "temperature": 0.2,
            "num_predict": 700,
        },
    }


def call_generate(payload: dict[str, Any], timeout: float) -> dict[str, Any]:
    started = time.perf_counter()
    first_token_time: float | None = None
    output_parts: list[str] = []
    error = ""
    status_code: int | None = None

    try:
        if payload["stream"]:
            with OLLAMA_SESSION.post(
                f"{OLLAMA_BASE_URL}/api/generate",
                json=payload,
                stream=True,
                timeout=timeout,
            ) as response:
                status_code = response.status_code
                response.raise_for_status()
                for line in response.iter_lines():
                    if not line:
                        continue
                    data = json.loads(line.decode("utf-8"))
                    chunk = str(data.get("response") or "")
                    if chunk and first_token_time is None:
                        first_token_time = time.perf_counter() - started
                    if chunk:
                        output_parts.append(chunk)
                    if data.get("done") is True:
                        break
        else:
            response = OLLAMA_SESSION.post(
                f"{OLLAMA_BASE_URL}/api/generate",
                json=payload,
                timeout=timeout,
            )
            status_code = response.status_code
            response.raise_for_status()
            data = response.json()
            output_parts.append(str(data.get("response") or ""))
    except Exception as exc:  # noqa: BLE001 - debug script should report exact failure.
        error = f"{type(exc).__name__}: {exc}"

    total_time = time.perf_counter() - started
    output = "".join(output_parts)
    if not error and not output:
        error = "模型未返回内容"
    return {
        "model": payload["model"],
        "endpoint": "/api/generate",
        "stream": bool(payload["stream"]),
        "status_code": status_code,
        "first_token_time": round(first_token_time, 2) if first_token_time is not None else None,
        "total_time": round(total_time, 2),
        "output_length": len(output),
        "output": output,
        "error": error,
    }


def evaluate_output(text: str) -> dict[str, Any]:
    simplified_markers = ["的", "语法", "句子", "为什么", "练习"]
    traditional_markers = ["語", "這", "麼", "嗎", "學", "點", "練"]
    meta_markers = ["首先", "关键点", "背景知识", "我的任务", "草拟", "最终决定", "用户的问题", "思考过程"]
    cantonese_markers = ["嘅", "咗", "係", "唔", "喺", "冇", "佢"]
    required_sections = ["1.", "2.", "3.", "4.", "5.", "6."]
    return {
        "uses_simplified_chinese": any(marker in text for marker in simplified_markers),
        "focuses_on_japanese_grammar": any(marker in text for marker in ["语法", "助词", "句子", "日语", "「"]),
        "follows_format": all(section in text for section in required_sections),
        "contains_reasoning_process": any(marker in text for marker in meta_markers),
        "contains_cantonese_or_traditional": any(marker in text for marker in cantonese_markers + traditional_markers),
    }


def run_case(
    model: str,
    sentence: str,
    label: str,
    explanation: str,
    diagnosis: str,
    stream: bool,
    timeout: float,
) -> dict[str, Any]:
    payload = build_payload(model, sentence, label, explanation, diagnosis, stream)
    call_result = call_generate(payload, timeout)
    return {
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "model": model,
        "sentence": sentence,
        "label": label,
        "explanation": explanation,
        "diagnosis": diagnosis,
        "endpoint": "/api/generate",
        "stream": stream,
        "system_prompt": SYSTEM_PROMPT,
        "user_prompt": payload["prompt"],
        "prompt_preview": payload["prompt"][:1000],
        **call_result,
        "quality_flags": evaluate_output(call_result["output"]),
    }


def write_report(results: list[dict[str, Any]]) -> None:
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    report = {
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "results": results,
    }
    REPORT_JSON.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    lines = [
        "# Ollama 教学模型真实调用调试报告",
        "",
        f"- 生成时间：{report['created_at']}",
        f"- 调用接口：`/api/generate`",
        "",
        "| 模型 | stream | 句子 | first token | total time | 输出长度 | 错误 |",
        "|---|---|---|---:|---:|---:|---|",
    ]
    for item in results:
        lines.append(
            "| {model} | {stream} | {sentence} | {first_token} | {total_time}s | {length} | {error} |".format(
                model=item["model"],
                stream=str(item["stream"]).lower(),
                sentence=item["sentence"],
                first_token=item["first_token_time"] if item["first_token_time"] is not None else "-",
                total_time=item["total_time"],
                length=item["output_length"],
                error=item["error"] or "否",
            )
        )

    for index, item in enumerate(results, start=1):
        flags = item["quality_flags"]
        lines.extend(
            [
                "",
                f"## 样本 {index}: {item['model']} / stream={str(item['stream']).lower()}",
                "",
                f"- 句子：{item['sentence']}",
                f"- 标签：{item['label']}",
                f"- first_token_time：{item['first_token_time'] if item['first_token_time'] is not None else '-'}",
                f"- total_time：{item['total_time']}s",
                f"- output_length：{item['output_length']}",
                f"- error：{item['error'] or '否'}",
                "",
                "### 输出质量观察",
                "",
                f"- 是否使用简体中文：{flags['uses_simplified_chinese']}",
                f"- 是否围绕日语语法解释：{flags['focuses_on_japanese_grammar']}",
                f"- 是否遵守格式：{flags['follows_format']}",
                f"- 是否输出思考过程：{flags['contains_reasoning_process']}",
                f"- 是否出现粤语、繁体或跑题风险：{flags['contains_cantonese_or_traditional']}",
                "",
                "### Prompt 前 1000 字",
                "",
                "```text",
                item["prompt_preview"],
                "```",
                "",
                "### Output 前 500 字",
                "",
                "```text",
                item["output"][:500] or "(无输出)",
                "```",
            ]
        )
    REPORT_MD.write_text("\n".join(lines), encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Debug real Ollama teaching prompt calls.")
    parser.add_argument("--model", default="gemma4:e4b")
    parser.add_argument("--sentence", default="京都へ行きます")
    parser.add_argument("--label", default="移动方向")
    parser.add_argument("--explanation", default="表示去某地。")
    parser.add_argument("--diagnosis", default="未发现明显基础错误。")
    parser.add_argument("--timeout", type=float, default=180.0)
    parser.add_argument("--stream", type=str_to_bool, default=False)
    parser.add_argument("--quality-suite", action="store_true")
    return parser.parse_args()


def print_result(result: dict[str, Any]) -> None:
    print(f"model: {result['model']}")
    print("endpoint: /api/generate")
    print(f"stream: {str(result['stream']).lower()}")
    print("prompt preview:")
    print(result["prompt_preview"])
    print(f"first_token_time: {result['first_token_time']}")
    print(f"total_time: {result['total_time']}")
    print(f"output_length: {result['output_length']}")
    print(f"error: {result['error'] or '-'}")
    print("output preview:")
    print((result["output"] or "")[:500])


def main() -> int:
    args = parse_args()
    if not check_ollama_available():
        print("error: 未检测到 Ollama 服务")
        return 1

    if args.quality_suite:
        results: list[dict[str, Any]] = []
        model_streams = {
            "gemma4:e4b": False,
            "gemma4:12b-mlx": True,
        }
        for model, stream in model_streams.items():
            for case in QUALITY_CASES:
                results.append(run_case(model=model, stream=stream, timeout=args.timeout, **case))
        write_report(results)
        print(f"Markdown 报告：{REPORT_MD}")
        print(f"JSON 报告：{REPORT_JSON}")
        return 0

    result = run_case(
        model=args.model,
        sentence=args.sentence,
        label=args.label,
        explanation=args.explanation,
        diagnosis=args.diagnosis,
        stream=args.stream,
        timeout=args.timeout,
    )
    write_report([result])
    print_result(result)
    print(f"Markdown 报告：{REPORT_MD}")
    print(f"JSON 报告：{REPORT_JSON}")
    return 0 if not result["error"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
