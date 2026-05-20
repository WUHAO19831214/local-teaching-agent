from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

from gnn.build_learning_graph import GRAPHS_DIR, build_learning_graph
from gnn.graph_schema import PREREQUISITES
from gnn.simple_gnn_model import compute_risk_scores


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"

EXERCISE_BY_LABEL = {
    "地点へ行きます": "私は学校___行きます。",
    "名词を动词": "ジュース___飲みます。",
    "何をしますか": "きょう何___食べますか。",
    "过去式疑问句": "きのう何___しましたか。",
    "动词ませんか": "いっしょに京都へ行き___か。",
}


def read_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return default


def read_csv(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def prerequisite_map() -> dict[str, list[str]]:
    result: dict[str, list[str]] = {}
    for prerequisite, target in PREREQUISITES:
        result.setdefault(target, []).append(prerequisite)
    return result


def example_for_label(label: str) -> str:
    if label in EXERCISE_BY_LABEL:
        return EXERCISE_BY_LABEL[label]
    for row in read_csv(DATA_DIR / "training.csv"):
        if row.get("label") == label:
            return row.get("text", "")
    return "请用本课句型造一个新句子。"


def recommend_next(student_id: str = "default_student") -> dict[str, Any]:
    graph_path = GRAPHS_DIR / "learning_graph.json"
    if not graph_path.exists():
        graph = build_learning_graph(student_id)
    else:
        graph = read_json(graph_path, {})

    risk_scores = compute_risk_scores(graph)
    mastery = read_json(DATA_DIR / "students" / student_id / "mastery.json", {})
    prereqs = prerequisite_map()
    recommendations: list[dict[str, Any]] = []

    sorted_risks = sorted(
        risk_scores.values(),
        key=lambda item: item.get("risk_score", 0.0),
        reverse=True,
    )
    seen_targets: set[str] = set()
    for item in sorted_risks:
        label = item.get("label", "")
        if not label:
            continue
        mastery_item = mastery.get(label, {})
        mastery_level = int(mastery_item.get("mastery_level", 0) or 0)
        error_count = int(mastery_item.get("error_count", 0) or 0)
        risk = float(item.get("risk_score", 0.0))
        if risk <= 0.05 and error_count == 0 and mastery_level >= 4:
            continue

        target_label = label
        prereq_reason = ""
        for prereq in prereqs.get(label, []):
            prereq_level = int(mastery.get(prereq, {}).get("mastery_level", 0) or 0)
            if prereq_level < 3:
                target_label = prereq
                prereq_reason = f"；其先修知识「{prereq}」尚未稳定掌握"
                risk = min(1.0, risk + 0.12)
                break

        if error_count > 0:
            reason = f"该学生在「{label}」相关练习中累计出现 {error_count} 次错误{prereq_reason}。"
        elif mastery_level < 3:
            reason = f"该学生对「{label}」接触较少，mastery_level={mastery_level}{prereq_reason}。"
        else:
            reason = f"图传播模型显示「{label}」存在复习风险{prereq_reason}。"

        if target_label in seen_targets:
            continue
        seen_targets.add(target_label)
        recommendations.append(
            {
                "target_label": target_label,
                "reason": reason,
                "priority_score": round(risk, 4),
                "recommended_action": f"先复习「{target_label}」的核心用法，再做 3 道替换练习。",
                "example_exercise": example_for_label(target_label),
            }
        )

    if not recommendations:
        recommendations.append(
            {
                "target_label": "地点へ行きます",
                "reason": "当前没有明显高风险知识点，可继续保持本课移动方向表达练习。",
                "priority_score": 0.25,
                "recommended_action": "做 2 道「地点へ行きます」替换练习，并复述「へ」和「に」的区别。",
                "example_exercise": EXERCISE_BY_LABEL["地点へ行きます"],
            }
        )

    output = {
        "student_id": student_id,
        "graph_path": str(graph_path),
        "recommendations": recommendations[:5],
        "top_risk_knowledge": sorted_risks[:5],
    }
    GRAPHS_DIR.mkdir(parents=True, exist_ok=True)
    (GRAPHS_DIR / "recommendations.json").write_text(
        json.dumps(output, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return output


if __name__ == "__main__":
    result = recommend_next()
    for item in result["recommendations"]:
        print(f"{item['target_label']}: {item['priority_score']} - {item['reason']}")
