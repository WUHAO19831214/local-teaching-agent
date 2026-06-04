from __future__ import annotations

import json
from typing import Any

import requests

from config import DEFAULT_TEACHING_MODEL


OLLAMA_BASE_URL = "http://127.0.0.1:11434"
DEFAULT_MODEL = DEFAULT_TEACHING_MODEL
OLLAMA_SESSION = requests.Session()
OLLAMA_SESSION.trust_env = False

SYSTEM_PROMPT = """你是一名温和、简洁的日语初级教师。请用中文解释日语句子。面向中国小学生或初级学习者，只讲 N5-N4 水平。不要长篇大论。必须结合 ANN 识别出的语法标签和规则诊断。
请复核 ANN 识别标签是否合理；如果合理，说明为什么合理；如果不合理，指出更合适的标签和理由，并明确写“ANN识别错误”。
只输出给学生看的最终答案。禁止输出思考过程、分析过程、推理过程。不要出现“首先、关键点、背景知识、我的任务、草拟、最终决定、用户的问题”等元话语。
不要输出 LaTeX，不要输出 $\\text{へ}$ 这类格式。日语助词请写成「へ」「に」「を」这样的普通文本格式。输出应适合 Markdown 和 Word。
输出格式固定为：
1. 句子意思
2. 语法点
3. 为什么这样用
4. 识别结果复核
5. 类似例句
6. 小练习"""


def generation_options() -> dict[str, Any]:
    return {
        "temperature": 0.2,
        "num_predict": 700,
    }


def should_use_internal_stream(model: str) -> bool:
    return model == "gemma4:12b-mlx"


def check_ollama_available(timeout: float = 2.0) -> bool:
    """Return True when the local Ollama service responds to /api/tags."""
    try:
        response = OLLAMA_SESSION.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=timeout)
        response.raise_for_status()
        return True
    except requests.RequestException:
        return False


def list_ollama_models(timeout: float = 2.0) -> list[str]:
    """Return locally available Ollama model names, or an empty list."""
    try:
        response = OLLAMA_SESSION.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=timeout)
        response.raise_for_status()
    except requests.RequestException:
        return []

    payload: dict[str, Any] = response.json()
    return [model.get("name", "") for model in payload.get("models", []) if model.get("name")]


def is_model_available(model: str = DEFAULT_MODEL, timeout: float = 2.0) -> bool:
    return model in list_ollama_models(timeout=timeout)


def build_teaching_prompt(
    sentence: str,
    label: str,
    explanation: str,
    diagnosis: str | None = None,
    confidence: float | None = None,
) -> str:
    confidence_line = f"ANN置信度：{confidence:.3f}\n" if confidence is not None else ""
    return f"""句子：{sentence}
ANN识别标签：{label}
{confidence_line}基础解释：{explanation}
规则诊断：{diagnosis or "未发现明显基础错误。"}

请按系统提示词规定的 6 项格式输出。每一项尽量 1-2 句；小练习只出题，不要给不确定的答案。"""


def ask_gemma(
    sentence: str,
    label: str,
    explanation: str,
    diagnosis: str | None = None,
    confidence: float | None = None,
    model: str = DEFAULT_MODEL,
    timeout: float = 180.0,
) -> str | None:
    """Ask local Ollama for a short teaching explanation.

    Returns None when Ollama is unavailable or the request fails.
    """
    if not check_ollama_available():
        return None

    if should_use_internal_stream(model):
        return ask_gemma_stream_text(
            sentence=sentence,
            label=label,
            explanation=explanation,
            diagnosis=diagnosis,
            confidence=confidence,
            model=model,
            timeout=timeout,
        )

    payload = {
        "model": model,
        "system": SYSTEM_PROMPT,
        "prompt": build_teaching_prompt(
            sentence=sentence,
            label=label,
            explanation=explanation,
            diagnosis=diagnosis,
            confidence=confidence,
        ),
        "stream": False,
        "options": generation_options(),
    }

    try:
        response = OLLAMA_SESSION.post(
            f"{OLLAMA_BASE_URL}/api/generate",
            json=payload,
            timeout=timeout,
        )
        response.raise_for_status()
    except requests.RequestException:
        return None

    data: dict[str, Any] = response.json()
    return data.get("response")


def ask_gemma_stream_text(
    sentence: str,
    label: str,
    explanation: str,
    diagnosis: str | None = None,
    confidence: float | None = None,
    model: str = DEFAULT_MODEL,
    timeout: float = 180.0,
) -> str | None:
    """Read Ollama stream internally and return the combined text."""
    payload = {
        "model": model,
        "system": SYSTEM_PROMPT,
        "prompt": build_teaching_prompt(
            sentence=sentence,
            label=label,
            explanation=explanation,
            diagnosis=diagnosis,
            confidence=confidence,
        ),
        "stream": True,
        "options": generation_options(),
    }

    chunks: list[str] = []
    try:
        with OLLAMA_SESSION.post(
            f"{OLLAMA_BASE_URL}/api/generate",
            json=payload,
            stream=True,
            timeout=timeout,
        ) as response:
            response.raise_for_status()
            for line in response.iter_lines():
                if not line:
                    continue
                try:
                    data: dict[str, Any] = json.loads(line.decode("utf-8"))
                except json.JSONDecodeError:
                    continue
                chunk = data.get("response")
                if chunk:
                    chunks.append(str(chunk))
                if data.get("done") is True:
                    break
    except requests.RequestException:
        return None

    return "".join(chunks) or None


def ask_gemma_stream(
    sentence: str,
    label: str,
    explanation: str,
    diagnosis: str | None = None,
    model: str = DEFAULT_MODEL,
    timeout: float = 120.0,
):
    """Yield Gemma response chunks from the local Ollama streaming API."""
    if not check_ollama_available():
        yield "未检测到 Ollama，当前使用 ANN-only 模式。"
        return

    payload = {
        "model": model,
        "system": SYSTEM_PROMPT,
        "prompt": build_teaching_prompt(
            sentence=sentence,
            label=label,
            explanation=explanation,
            diagnosis=diagnosis,
        ),
        "stream": True,
        "options": generation_options(),
    }

    try:
        with OLLAMA_SESSION.post(
            f"{OLLAMA_BASE_URL}/api/generate",
            json=payload,
            stream=True,
            timeout=timeout,
        ) as response:
            response.raise_for_status()
            for line in response.iter_lines():
                if not line:
                    continue
                try:
                    data: dict[str, Any] = json.loads(line.decode("utf-8"))
                except json.JSONDecodeError:
                    continue

                chunk = data.get("response")
                if chunk:
                    yield chunk
                if data.get("done") is True:
                    return
    except requests.RequestException:
        yield "Ollama 调用失败，当前使用 ANN-only 模式。"


def generate_teaching_explanation(
    sentence: str,
    label: str,
    confidence: float,
    explanation: str,
    diagnosis: str,
    model: str = DEFAULT_MODEL,
    timeout: float = 180.0,
) -> str | None:
    """Backward-compatible non-streaming wrapper."""
    return ask_gemma(
        sentence=sentence,
        label=label,
        explanation=explanation,
        diagnosis=diagnosis,
        confidence=confidence,
        model=model,
        timeout=timeout,
    )
