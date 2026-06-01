from __future__ import annotations

import re
from typing import Any


def correction_variant(item: dict[str, str]) -> str:
    sentence = item.get("sentence", "")
    label = item.get("label", "")
    pattern = item.get("pattern", "")
    context = f"{label} {pattern}"
    if not sentence:
        return ""

    if any(token in context for token in ("移动方向", "地点へ行きます")):
        replaced = re.sub(r"[へに](?=(?:行|来|帰)き?ま)", "を", sentence, count=1)
        if replaced != sentence:
            return replaced
    if any(token in context for token in ("地点で动词", "动作场所", "工具手段", "交通手段")) and "で" in sentence:
        return sentence.replace("で", "に", 1)
    if any(token in context for token in ("动作对象", "名词を动词")) and "を" in sentence:
        return sentence.replace("を", "", 1)
    if any(token in context for token in ("动作时间", "名詞（時間）に")):
        replaced = re.sub(
            r"([0-9０-９一二三四五六七八九十百半]+時(?:半|[0-9０-９一二三四五六七八九十]+分)?|[0-9０-９一二三四五六七八九十]+月[0-9０-９一二三四五六七八九十]+日)に",
            r"\1",
            sentence,
            count=1,
        )
        if replaced != sentence:
            return replaced
    if any(token in context for token in ("起点终点", "から", "まで")) and "から" in sentence and "まで" in sentence:
        return sentence.replace("まで", "", 1)
    if any(token in context for token in ("并列", "名詞1と名詞2")) and "と" in sentence:
        return sentence.replace("と", "を", 1)
    if any(token in context for token in ("名词否定", "否定判断")):
        if "じゃありません" in sentence:
            return sentence.replace("じゃありません", "ありません", 1)
        if "ではありません" in sentence:
            return sentence.replace("ではありません", "ありません", 1)
    if any(token in context for token in ("指示连体词", "连体指示词")):
        for correct, wrong in (("この", "これ"), ("その", "それ"), ("あの", "あれ")):
            if correct in sentence:
                return sentence.replace(correct, wrong, 1)
    if label == "指示代词":
        for correct, wrong in (("これ", "この"), ("それ", "その"), ("あれ", "あの")):
            if correct in sentence:
                return sentence.replace(correct, wrong, 1)
    if any(token in context for token in ("授受表达", "あげます", "もらいます")) and "に" in sentence:
        return sentence.replace("に", "を", 1)
    if any(token in context for token in ("邀请表达", "ませんか")) and "ませんか" in sentence:
        return sentence.replace("ませんか", "ますか", 1)
    if any(token in context for token in ("提议表达", "ましょう")) and "ましょう" in sentence:
        return sentence.replace("ましょう", "ます", 1)
    if any(token in context for token in ("请求表达", "请求指示", "て形ください")) and "てください" in sentence:
        return sentence.replace("てください", "ますください", 1)
    if any(token in context for token in ("许可表达", "てもいい")) and "てもいい" in sentence:
        return sentence.replace("てもいい", "てはいけない", 1)
    if any(token in context for token in ("禁止表达", "てはいけません")) and "てはいけません" in sentence:
        return sentence.replace("てはいけません", "てもいいです", 1)
    if any(token in context for token in ("句末助词", "終助詞")):
        for token in ("ね", "よ"):
            if sentence.endswith(f"{token}。"):
                return sentence[: -2] + "。"
            if sentence.endswith(token):
                return sentence[:-1]
    if any(token in context for token in ("场所指示", "指示词体系")):
        for correct, wrong in (("ここ", "これ"), ("そこ", "それ"), ("あそこ", "あれ")):
            if correct in sentence:
                return sentence.replace(correct, wrong, 1)
    if any(token in context for token in ("场所疑问词", "どこ", "どちら")):
        if "どこ" in sentence:
            return sentence.replace("どこ", "何", 1)
        if "どちら" in sentence:
            return sentence.replace("どちら", "何", 1)
    if any(token in context for token in ("所属产地", "名词修饰")) and "の" in sentence:
        return sentence.replace("の", "", 1)
    if any(token in context for token in ("形容词否定", "くないです", "じゃありません")):
        if "くないです" in sentence:
            return sentence.replace("くないです", "いじゃありません", 1)
        if "じゃありません" in sentence:
            return sentence.replace("じゃありません", "くないです", 1)
    if any(token in context for token in ("形容词修饰名词", "な形容詞な名詞")):
        match = re.search(r"([\u3040-\u30ff\u4e00-\u9fff]+)な([\u3040-\u30ff\u4e00-\u9fff]+)", sentence)
        if match:
            return sentence[: match.start()] + match.group(1) + match.group(2) + sentence[match.end():]
    if any(token in context for token in ("转折表达", "〜が")) and "が、" in sentence:
        return sentence.replace("が、", "、", 1)
    if any(token in context for token in ("对象助词", "喜好能力")) and "が" in sentence:
        return sentence.replace("が", "を", 1)
    if any(token in context for token in ("原因表达", "〜から")) and "から" in sentence:
        return sentence.replace("から", "", 1)
    if any(token in context for token in ("原因询问", "どうして")) and "どうして" in sentence:
        return sentence.replace("どうして", "何", 1)
    if any(token in context for token in ("存在表达", "存在场所", "所在表达", "位置表达")) and "に" in sentence:
        return sentence.replace("に", "で", 1)
    if any(token in context for token in ("部分列举", "名詞1や名詞2")) and "や" in sentence:
        return sentence.replace("や", "", 1)
    if any(token in context for token in ("数量词位置", "数量詞")):
        match = re.search(r"を([0-9０-９一二三四五六七八九十]+(?:つ|人|枚|台|本|個|回))", sentence)
        if match:
            return sentence[: match.start()] + match.group(1) + "を" + sentence[match.end():]
    if any(token in context for token in ("时间长度询问", "どのくらい")) and "どのくらい" in sentence:
        return sentence.replace("どのくらい", "何くらい", 1)
    if any(token in context for token in ("大约数量", "ぐらい")) and "ぐらい" in sentence:
        return sentence.replace("ぐらい", "だけぐらい", 1)
    if any(token in context for token in ("限定表达", "だけ")) and "だけ" in sentence:
        return sentence.replace("だけ", "しか", 1)
    if any(token in context for token in ("愿望表达", "欲しい")) and "が" in sentence:
        return sentence.replace("が", "を", 1)
    if any(token in context for token in ("动作愿望", "たいです")) and "たいです" in sentence:
        return sentence.replace("たいです", "ますたいです", 1)
    if any(token in context for token in ("目的表达", "に行きます")) and "に行き" in sentence:
        return sentence.replace("に行き", "を行き", 1)
    if any(token in context for token in ("动作连接", "て形、")) and "て、" in sentence:
        return sentence.replace("て、", "ます、", 1)
    if any(token in context for token in ("い形容词连接", "くて")) and "くて" in sentence:
        return sentence.replace("くて", "いで", 1)
    if any(token in context for token in ("な形容词连接", "名词连接")) and "で" in sentence:
        return sentence.replace("で", "な", 1)
    if any(token in context for token in ("先后顺序", "て形から")) and "てから" in sentence:
        return sentence.replace("てから", "てまで", 1)
    if any(token in context for token in ("属性描述", "名詞1は名詞2が")) and "が" in sentence:
        return sentence.replace("が", "を", 1)
    if any(token in context for token in ("起点出处", "場所を出ます", "乗り物を降ります")) and "を" in sentence:
        return sentence.replace("を", "に", 1)
    if any(token in context for token in ("方法询问", "どうやって")) and "どうやって" in sentence:
        return sentence.replace("どうやって", "何", 1)
    if any(token in context for token in ("三者以上选择", "どれ", "どの名詞")):
        if "どれ" in sentence:
            return sentence.replace("どれ", "どこ", 1)
        if "どの" in sentence:
            return sentence.replace("どの", "どこ", 1)
    if label == "过去式疑问句" and "何をしましたか" in sentence:
        return sentence.replace("何をしましたか", "何しましたか", 1)
    return ""


def fill_blank_variant(item: dict[str, str]) -> dict[str, str] | None:
    sentence = item.get("sentence", "")
    label = item.get("label", "")
    pattern = item.get("pattern", "")
    context = f"{label} {pattern}"
    if not sentence:
        return None

    if "から" in sentence and "まで" in sentence:
        return {
            "prompt_sentence": sentence.replace("から", "（　）", 1).replace("まで", "（　）", 1),
            "answer": "から／まで",
            "hint": "请填写表示起点和终点的助词。",
        }
    if "と" in sentence and ("名詞1と名詞2" in context or "並列" in context or "并列" in context):
        return {
            "prompt_sentence": sentence.replace("と", "（　）", 1),
            "answer": "と",
            "hint": "请填写连接两个名词的助词。",
        }
    if "時間" in context or "时间" in context or "动作时间" in context:
        match = re.search(
            r"([0-9０-９一二三四五六七八九十百半]+時(?:半|[0-9０-９一二三四五六七八九十]+分)?|[0-9０-９一二三四五六七八九十]+月[0-9０-９一二三四五六七八九十]+日)に",
            sentence,
        )
        if match:
            return {
                "prompt_sentence": sentence[: match.end() - 1] + "（　）" + sentence[match.end():],
                "answer": "に",
                "hint": "具体时间后常用「に」表示动作发生时间。",
            }

    verb_endings = [
        ("ませんでした", "ませんでした", "请填写动词的礼貌过去否定形式。"),
        ("ません", "ません", "请填写动词的礼貌否定形式。"),
        ("ました", "ました", "请填写动词的礼貌过去形式。"),
        ("ます", "ます", "请填写动词的礼貌现在/习惯形式。"),
    ]
    if any(key in context for key in ("動詞", "动词", "时态", "状態", "状态")):
        for token, answer, hint in verb_endings:
            if sentence.endswith(f"{token}。") or sentence.endswith(token):
                return {
                    "prompt_sentence": re.sub(
                        f"{re.escape(token)}。?$",
                        "（　）。" if sentence.endswith("。") else "（　）",
                        sentence,
                        count=1,
                    ),
                    "answer": answer,
                    "hint": hint,
                }

    for ending, answer, hint in (
        ("ですよ。", "よ", "请填写表示提醒、告知或强调的句末助词。"),
        ("ますよ。", "よ", "请填写表示提醒、告知或强调的句末助词。"),
        ("ですね。", "ね", "请填写表示确认、共感或寻求认同的句末助词。"),
        ("ますね。", "ね", "请填写表示确认、共感或寻求认同的句末助词。"),
    ):
        if sentence.endswith(ending):
            return {
                "prompt_sentence": sentence[: -2] + "（　）。",
                "answer": answer,
                "hint": hint,
            }

    for token, answer in (
        ("ませんか", "ませんか"),
        ("ましょう", "ましょう"),
        ("じゃありません", "じゃありません"),
        ("この", "この"),
        ("それ", "それ"),
        ("へ", "へ"),
        ("に", "に"),
        ("を", "を"),
    ):
        if token in sentence:
            return {
                "prompt_sentence": sentence.replace(token, "（　）", 1),
                "answer": answer,
                "hint": "可以只填写括号中的关键语法，也可以写完整句。",
            }
    return None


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
