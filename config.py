from __future__ import annotations

import os


DEFAULT_TEACHING_MODEL = os.environ.get("TEACHING_MODEL", "gemma4:e4b") or "gemma4:e4b"

AVAILABLE_TEACHING_MODELS = [
    {
        "id": "gemma4:e4b",
        "name": "Gemma4 E4B（稳定旧方案）",
        "description": "原项目默认模型，速度和稳定性已验证。",
    },
    {
        "id": "gemma4:12b-mlx",
        "name": "Gemma4 12B MLX（新方案）",
        "description": "新安装模型，用于教学解释质量对比。",
    },
]


def available_teaching_model_ids() -> set[str]:
    return {str(item["id"]) for item in AVAILABLE_TEACHING_MODELS}


def resolve_teaching_model(model: str | None = None) -> str:
    candidate = (model or DEFAULT_TEACHING_MODEL or "gemma4:e4b").strip()
    return candidate if candidate in available_teaching_model_ids() else "gemma4:e4b"

