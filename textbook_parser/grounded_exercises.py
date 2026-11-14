"""Conservative, source-preserving exercise rules shared with the ESP32 bridge.

These are explicit editing spans, not a Japanese tokenizer. A rule that cannot
identify its target returns no exercise. In particular は/が/も are not globally
interchangeable and a random particle is never a correction oracle.
"""
from __future__ import annotations

from dataclasses import dataclass
import re

CONTENT_VERSION = "grounded-20261024-v1"
BLANK = "（　）"
DESIRE_OBJECT = re.compile(
    r"(?:すし|寿司|日本料理|水|ジュース|ビール|コーヒー|お茶|紅茶|パン|ごはん|"
    r"靴|服|車|本|新聞|映画|音楽|日本語|英語|何)(?P<slot>[をが])"
    r"(?=(?:食べ|飲み|買い|見|読み|聞き)たい(?:です|ん))"
)


@dataclass(frozen=True)
class Target:
    start: int
    end: int
    answers: tuple[str, ...]
    wrongs: tuple[str, str]
    label: str
    explanation: str


def answer_variants(sentence: str) -> set[str]:
    """Only approve local, simple transitive ～たい objects; never replace all が."""
    variants = {sentence}
    match = DESIRE_OBJECT.search(sentence)
    if match:
        for particle in ("を", "が"):
            variants.add(sentence[:match.start("slot")] + particle + sentence[match.end("slot"):])
    return variants


def grammar_target(sentence: str) -> Target | None:
    # Priority follows the actual predicate, never the first particle in the string.
    rules = (
        (DESIRE_OBJECT, ("を", "が"), ("へ", "で"),
         "动作愿望", "想吃、喝等的对象可用「を／が」；不是方向「へ」。"),
        (r"が(?=(?:欲しい|ほしい)です)", ("が",), ("を", "へ"),
         "愿望表达", "想要某物：名词＋「が欲しいです」。"),
        (r"(?<=[べみい見強物ー])に(?=(?:行き|来|帰り)ま)", ("に",), ("を", "で"),
         "目的表达", "去做某事：动词去「ます」或活动名词＋「に」＋行く等。"),
        (r"(?<=(?:日本|東京|京都|大阪|神戸|沖縄|学校|会社|銀行))[へに](?=(?:行き|来|帰り)(?:ま|たい))", ("へ", "に"), ("を", "で"),
         "移动方向", "这些句子的目的地可用「へ／に」；勿改动作对象的助词。"),
        (r"たいです", ("たいです",), ("ますたいです", "たいますです"),
         "动作愿望", "动词去掉「ます」再接「たいです」，不是「ますたい」。"),
        (r"たくないです", ("たくないです",), ("たいないです", "たいません"),
         "愿望否定", "「たい」按い形容词变化：不想做用「たくないです」。"),
        (r"てください", ("てください",), ("ますください", "てますください"),
         "请求表达", "请求做某事用「て形＋ください」。"),
        (r"てもいいです", ("てもいいです",), ("ますもいいです", "てますいいです"),
         "许可表达", "许可用「て形＋もいいです」。"),
        (r"てはいけません", ("てはいけません",), ("ますはいけません", "てますいけません"),
         "禁止表达", "禁止用「て形＋はいけません」。"),
        (r"ないでください", ("ないでください",), ("ないてください", "ませんでください"),
         "否定请求", "请求不要做某事用「ない形＋でください」。"),
        (r"なければなりません", ("なければなりません",), ("ないければなりません", "なければなりますです"),
         "义务表达", "必须做某事用「なければなりません」。"),
        (r"なくてもいいです", ("なくてもいいです",), ("ないてもいいです", "なくてもいますです"),
         "不必表达", "不必做某事用「なくてもいいです」。"),
    )
    for pattern, answers, wrongs, label, explanation in rules:
        match = re.search(pattern, sentence)
        if match:
            # Purpose に needs a known action/activity immediately before it.
            if label == "目的表达" and not sentence[:match.start()].endswith(
                ("食べ", "飲み", "買い", "見", "習い", "勉強", "買い物", "スキー")
            ):
                continue
            start, end = match.span("slot") if "slot" in match.re.groupindex else match.span()
            return Target(start, end, answers, wrongs, label, explanation)
    return None


def correction(sentence: str) -> tuple[str, Target] | None:
    target = grammar_target(sentence)
    if target is None:
        return None
    wrong = sentence[:target.start] + target.wrongs[0] + sentence[target.end:]
    return wrong, target


def recall_target(sentence: str) -> Target | None:
    """Source recall is explicitly distinguished from grammaticality judgment."""
    match = re.search(r"(?:じゃありません|ではありません|ませんでした|でした|ません|ます|です)(?=[かねよ]?[。？?]?$)", sentence)
    if not match:
        return None
    token = match.group()
    choices = [x for x in ("です", "でした", "じゃありません", "ます", "ました", "ません") if x != token]
    return Target(match.start(), match.end(), (token,), tuple(choices[:2]), "教材原句",
                  "按教材原句复现句末形式；其他时态或语气并非一律语法错误。")


def cloze(sentence: str) -> tuple[str, Target] | None:
    target = grammar_target(sentence) or recall_target(sentence)
    if target is None:
        return None
    return sentence[:target.start] + BLANK + sentence[target.end:], target
