from __future__ import annotations

import csv
import json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from gnn.graph_schema import (
    EDGE_FIELDS,
    NODE_FIELDS,
    PREREQUISITES,
    GraphEdge,
    GraphNode,
    error_node_id,
    exercise_node_id,
    knowledge_node_id,
    resource_node_id,
    student_node_id,
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
GRAPHS_DIR = DATA_DIR / "graphs"


def now_iso() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def read_csv(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def read_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return default


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows


def add_node(nodes: dict[str, GraphNode], node: GraphNode) -> None:
    if node.node_id not in nodes:
        nodes[node.node_id] = node
    else:
        nodes[node.node_id].attrs.update({key: value for key, value in node.attrs.items() if value != ""})


def add_edge(edges: dict[tuple[str, str, str], GraphEdge], edge: GraphEdge) -> None:
    key = (edge.source, edge.target, edge.edge_type)
    if key in edges:
        edges[key].weight += edge.weight
        edges[key].metadata.update(edge.metadata)
    else:
        edges[key] = edge


def material_lessons() -> list[tuple[str, str, str, Path]]:
    lessons: list[tuple[str, str, str, Path]] = []
    materials_dir = DATA_DIR / "materials"
    for lesson_dir in sorted(materials_dir.glob("*/*/lesson_*")):
        if lesson_dir.is_dir():
            relative = lesson_dir.relative_to(materials_dir)
            if len(relative.parts) == 3:
                subject, course, lesson_folder = relative.parts
                lessons.append((subject, course, lesson_folder.removeprefix("lesson_"), lesson_dir))
    return lessons


def build_learning_graph(student_id: str = "default_student") -> dict[str, Any]:
    nodes: dict[str, GraphNode] = {}
    edges: dict[tuple[str, str, str], GraphEdge] = {}
    knowledge_by_label: dict[str, str] = {}
    knowledge_meta: dict[str, dict[str, str]] = {}

    student_path = DATA_DIR / "students" / student_id
    profile = read_json(student_path / "profile.json", {})
    current_subject = profile.get("current_subject", "japanese")
    current_course = profile.get("current_course", "minna_no_nihongo")
    current_lesson = profile.get("current_lesson", "006")
    sid = student_node_id(student_id)
    add_node(
        nodes,
        GraphNode(
            sid,
            "student",
            {
                "student_id": student_id,
                "name": profile.get("name", student_id),
            },
        ),
    )

    def ensure_knowledge(
        label: str,
        pattern: str = "",
        lesson: str = "",
        subject: str = "",
        course: str = "",
    ) -> str:
        if not label:
            return ""
        subject_value = subject or current_subject
        course_value = course or current_course
        lesson_value = lesson or current_lesson
        node_id = knowledge_node_id(subject_value, course_value, lesson_value, label)
        add_node(
            nodes,
            GraphNode(
                node_id,
                "knowledge",
                {
                    "label": label,
                    "pattern": pattern,
                    "lesson": lesson_value,
                    "subject": subject_value,
                    "course": course_value,
                },
            ),
        )
        knowledge_by_label.setdefault(label, node_id)
        knowledge_meta[label] = {
            "label": label,
            "pattern": pattern,
            "lesson": lesson_value,
            "subject": subject_value,
            "course": course_value,
        }
        return node_id

    for row in read_csv(DATA_DIR / "training.csv"):
        ensure_knowledge(row.get("label", ""), row.get("pattern", ""), row.get("lesson", ""))
        if row.get("text", "") and row.get("label", ""):
            exercise_id = exercise_node_id(row.get("lesson", ""), row.get("label", ""), row.get("text", ""))
            add_node(
                nodes,
                GraphNode(
                    exercise_id,
                    "exercise",
                    {
                        "sentence": row.get("text", ""),
                        "answer": row.get("text", ""),
                        "label": row.get("label", ""),
                        "lesson": row.get("lesson", ""),
                    },
                ),
            )
            kid = ensure_knowledge(row.get("label", ""), row.get("pattern", ""), row.get("lesson", ""))
            add_edge(edges, GraphEdge(exercise_id, kid, "exercise_targets_knowledge", 1.0))

    candidate_path = DATA_DIR / "review" / "candidate_training_samples.csv"
    for row in read_csv(candidate_path):
        ensure_knowledge(
            row.get("label", ""),
            row.get("pattern", ""),
            row.get("lesson", ""),
            row.get("subject", ""),
            row.get("course", ""),
        )

    for subject, course, lesson, lesson_dir in material_lessons():
        resource_id = resource_node_id(subject, course, lesson, "source.md")
        add_node(
            nodes,
            GraphNode(
                resource_id,
                "resource",
                {
                    "subject": subject,
                    "course": course,
                    "lesson": lesson,
                    "source_file": str((lesson_dir / "source.md").relative_to(PROJECT_ROOT)),
                },
            ),
        )
        for row in read_csv(lesson_dir / "grammar.csv") + read_csv(lesson_dir / "sentences.csv"):
            label = row.get("label", "")
            if not label:
                continue
            kid = ensure_knowledge(label, row.get("pattern", ""), row.get("lesson", lesson), subject, course)
            add_edge(edges, GraphEdge(kid, resource_id, "knowledge_from_resource", 1.0))

    mastery = read_json(student_path / "mastery.json", {})
    for label, item in mastery.items():
        kid = ensure_knowledge(label)
        add_edge(
            edges,
            GraphEdge(
                sid,
                kid,
                "student_practiced_knowledge",
                float(item.get("total_count", 0) or 0),
                {
                    "correct_count": item.get("correct_count", 0),
                    "error_count": item.get("error_count", 0),
                    "mastery_level": item.get("mastery_level", 0),
                },
            ),
        )

    error_counts: dict[tuple[str, str, str], int] = defaultdict(int)
    for row in read_csv(student_path / "error_log.csv"):
        if row.get("status") in {"needs_review", "quarantined", "ignored"}:
            continue
        label = row.get("final_label") or row.get("predicted_label", "")
        diagnosis = row.get("final_diagnosis") or row.get("diagnosis", "")
        error_type = row.get("error_type", "grammar")
        if not label or not diagnosis:
            continue
        error_counts[(error_type, diagnosis, label)] += 1

    for (error_type, diagnosis, label), count in error_counts.items():
        eid = error_node_id(error_type, diagnosis, label)
        add_node(
            nodes,
            GraphNode(
                eid,
                "error",
                {
                    "error_type": error_type,
                    "diagnosis": diagnosis,
                    "label": label,
                },
            ),
        )
        kid = ensure_knowledge(label)
        add_edge(edges, GraphEdge(sid, eid, "student_made_error", float(count)))
        add_edge(edges, GraphEdge(eid, kid, "error_related_to_knowledge", 1.0))

    interactions = read_jsonl(student_path / "interaction_log.jsonl")
    practiced_counts: dict[str, int] = defaultdict(int)
    for item in interactions:
        if item.get("archive_status", "safe") != "safe":
            continue
        label = str(item.get("final_label") or item.get("predicted_label", ""))
        if label:
            practiced_counts[label] += 1
    for label, count in practiced_counts.items():
        kid = ensure_knowledge(label)
        add_edge(edges, GraphEdge(sid, kid, "student_practiced_knowledge", float(count)))

    for prerequisite, target in PREREQUISITES:
        pre_id = ensure_knowledge(prerequisite)
        target_id = ensure_knowledge(target)
        add_edge(edges, GraphEdge(pre_id, target_id, "knowledge_prerequisite", 1.0))

    node_rows = [node.to_row() for node in sorted(nodes.values(), key=lambda item: item.node_id)]
    edge_rows = [edge.to_row() for edge in sorted(edges.values(), key=lambda item: (item.source, item.target, item.edge_type))]
    graph = {
        "built_at": now_iso(),
        "student_id": student_id,
        "nodes": node_rows,
        "edges": edge_rows,
        "node_count": len(node_rows),
        "edge_count": len(edge_rows),
    }

    GRAPHS_DIR.mkdir(parents=True, exist_ok=True)
    with (GRAPHS_DIR / "nodes.csv").open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=NODE_FIELDS)
        writer.writeheader()
        writer.writerows(node_rows)
    with (GRAPHS_DIR / "edges.csv").open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=EDGE_FIELDS)
        writer.writeheader()
        writer.writerows(edge_rows)
    (GRAPHS_DIR / "learning_graph.json").write_text(
        json.dumps(graph, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return graph


if __name__ == "__main__":
    result = build_learning_graph()
    print(f"Nodes: {result['node_count']}")
    print(f"Edges: {result['edge_count']}")
    print(f"Saved: {GRAPHS_DIR / 'learning_graph.json'}")
