from __future__ import annotations

from typing import Any


from textbook_parser.grounded_exercises import cloze, correction


def correction_variant(item: dict[str, str]) -> str:
    result = correction(item.get("sentence", ""))
    return result[0] if result else ""


def fill_blank_variant(item: dict[str, str]) -> dict[str, str] | None:
    sentence = item.get("sentence", "")
    result = cloze(sentence)
    if not result:
        return None
    prompt, target = result
    return {
        "prompt_sentence": prompt,
        "answer": sentence[target.start:target.end],
        "hint": target.explanation,
    }


def build_structured_exercises(examples: list[dict[str, Any]], lesson: str) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    seen: set[tuple[str, str, str]] = set()

    def append(prompt: str, answer: str, item: dict[str, Any], exercise_type: str) -> None:
        key = (exercise_type, prompt, answer)
        if key in seen:
            return
        seen.add(key)
        rows.append(
            {
                "prompt": prompt,
                "answer": answer,
                "label": str(item.get("label", "")),
                "pattern": str(item.get("pattern", "")),
                "lesson": str(lesson).removeprefix("lesson_").zfill(3),
                "type": exercise_type,
            }
        )

    for item in examples:
        sentence = str(item.get("sentence") or item.get("text") or "").strip()
        meaning = str(item.get("meaning") or "").strip()
        if not sentence:
            continue
        if meaning:
            append(f"请把下面中文翻译成日语：\n“{meaning}”", sentence, item, "translate_zh_to_ja")
        wrong = correction_variant({"sentence": sentence, "label": str(item.get("label", "")), "pattern": str(item.get("pattern", ""))})
        if wrong and wrong != sentence:
            append(f"请改正下面句子：\n{wrong}", sentence, item, "correction")
        blank = fill_blank_variant({"sentence": sentence, "label": str(item.get("label", "")), "pattern": str(item.get("pattern", ""))})
        if blank:
            append(
                f"请填写括号中的关键语法：\n{blank['prompt_sentence']}",
                blank["answer"],
                item,
                "fill_blank",
            )
    return rows
