from __future__ import annotations

from copy import deepcopy


STRUCTURED_LESSON_FIELDS = [
    "subject",
    "course",
    "lesson",
    "title",
    "source_files",
    "vocabulary",
    "grammar_points",
    "examples",
    "dialogues",
    "exercises",
    "training_candidates",
    "notes",
]

VOCABULARY_FIELDS = [
    "word",
    "reading",
    "meaning",
    "part_of_speech",
    "lesson",
    "source_text",
]

GRAMMAR_POINT_FIELDS = [
    "label",
    "pattern",
    "explanation",
    "examples",
    "negative_examples",
    "common_errors",
    "lesson",
]

EXAMPLE_FIELDS = [
    "sentence",
    "meaning",
    "label",
    "pattern",
    "lesson",
    "source_section",
]

EXERCISE_FIELDS = [
    "prompt",
    "answer",
    "label",
    "pattern",
    "lesson",
    "type",
]

TRAINING_CANDIDATE_FIELDS = [
    "text",
    "label",
    "explanation",
    "pattern",
    "lesson",
    "subject",
    "course",
    "source",
    "status",
]

CORE_GRAMMAR_LABELS = [
    "名词を动词",
    "名词をします",
    "何をしますか",
    "地点で动词",
    "地点へ行きます",
    "动词ませんか",
    "动词ましょう",
    "过去式",
    "过去式疑问句",
]

STANDARD_LABELS = CORE_GRAMMAR_LABELS + [
    "名词否定",
    "unknown",
]

LABEL_INFO = {
    "名词否定": {
        "pattern": "NはNじゃありません",
        "explanation": "「じゃありません」表示名词谓语句的否定。",
    },
    "名词を动词": {
        "pattern": "NをVます",
        "explanation": "「を」标记动作对象，后接礼貌形动词。",
    },
    "名词をします": {
        "pattern": "Nをします",
        "explanation": "「Nをします」表示做某项活动、运动、任务或事情。",
    },
    "何をしますか": {
        "pattern": "何をVますか",
        "explanation": "「何を」用于询问动作对象。",
    },
    "地点で动词": {
        "pattern": "場所でVます",
        "explanation": "「で」表示动作发生的地点。",
    },
    "地点へ行きます": {
        "pattern": "場所へ行きます",
        "explanation": "「へ」表示移动方向，后接「行きます」表示去某地。",
    },
    "动词ませんか": {
        "pattern": "Vませんか",
        "explanation": "「ませんか」用于邀请或提议对方一起做某事。",
    },
    "动词ましょう": {
        "pattern": "Vましょう",
        "explanation": "「ましょう」用于提出一起做某事或回应提议。",
    },
    "过去式": {
        "pattern": "Vました",
        "explanation": "「ました」表示过去发生的动作。",
    },
    "过去式疑问句": {
        "pattern": "何をしましたか",
        "explanation": "「何をしましたか」用于询问过去做了什么。",
    },
    "unknown": {
        "pattern": "unknown",
        "explanation": "规则暂未识别该句子的教学标签。",
    },
}

LESSON_006_VOCABULARY_HINTS = {
    "ジュース": {"reading": "", "meaning": "果汁", "part_of_speech": "名词"},
    "パン": {"reading": "", "meaning": "面包", "part_of_speech": "名词"},
    "本": {"reading": "ほん", "meaning": "书", "part_of_speech": "名词"},
    "手紙": {"reading": "てがみ", "meaning": "信", "part_of_speech": "名词"},
    "サッカー": {"reading": "", "meaning": "足球", "part_of_speech": "名词"},
    "テニス": {"reading": "", "meaning": "网球", "part_of_speech": "名词"},
    "宿題": {"reading": "しゅくだい", "meaning": "作业", "part_of_speech": "名词"},
    "電話": {"reading": "でんわ", "meaning": "电话", "part_of_speech": "名词"},
    "京都": {"reading": "きょうと", "meaning": "京都", "part_of_speech": "地名"},
    "学校": {"reading": "がっこう", "meaning": "学校", "part_of_speech": "名词"},
    "駅": {"reading": "えき", "meaning": "车站", "part_of_speech": "名词"},
    "新聞": {"reading": "しんぶん", "meaning": "报纸", "part_of_speech": "名词"},
    "デパート": {"reading": "", "meaning": "百货商店", "part_of_speech": "名词"},
    "紅茶": {"reading": "こうちゃ", "meaning": "红茶", "part_of_speech": "名词"},
    "昼ごはん": {"reading": "ひるごはん", "meaning": "午饭", "part_of_speech": "名词"},
    "飲みます": {"reading": "のみます", "meaning": "喝", "part_of_speech": "动词"},
    "食べます": {"reading": "たべます", "meaning": "吃", "part_of_speech": "动词"},
    "読みます": {"reading": "よみます", "meaning": "读", "part_of_speech": "动词"},
    "書きます": {"reading": "かきます", "meaning": "写", "part_of_speech": "动词"},
    "します": {"reading": "", "meaning": "做", "part_of_speech": "动词"},
    "買います": {"reading": "かいます", "meaning": "买", "part_of_speech": "动词"},
    "買いました": {"reading": "かいました", "meaning": "买了", "part_of_speech": "动词"},
    "行きます": {"reading": "いきます", "meaning": "去", "part_of_speech": "动词"},
    "行きました": {"reading": "いきました", "meaning": "去了", "part_of_speech": "动词"},
    "休みましょう": {"reading": "やすみましょう", "meaning": "休息吧", "part_of_speech": "动词"},
}


def normalize_lesson(lesson: str | int) -> str:
    value = str(lesson).strip().removeprefix("lesson_")
    return value.zfill(3) if value.isdigit() else value


def empty_structured_lesson(subject: str, course: str, lesson: str) -> dict[str, object]:
    return {
        "subject": subject,
        "course": course,
        "lesson": normalize_lesson(lesson),
        "title": "",
        "source_files": [],
        "vocabulary": [],
        "grammar_points": [],
        "examples": [],
        "dialogues": [],
        "exercises": [],
        "training_candidates": [],
        "notes": [],
    }


def label_info(label: str) -> dict[str, str]:
    return deepcopy(LABEL_INFO.get(label, LABEL_INFO["unknown"]))


def grammar_point(label: str, lesson: str, examples: list[str] | None = None) -> dict[str, object]:
    info = label_info(label)
    return {
        "label": label,
        "pattern": info["pattern"],
        "explanation": info["explanation"],
        "examples": examples or [],
        "negative_examples": [],
        "common_errors": [],
        "lesson": normalize_lesson(lesson),
    }

