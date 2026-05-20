from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


NODE_FIELDS = [
    "node_id",
    "node_type",
    "student_id",
    "name",
    "label",
    "pattern",
    "lesson",
    "subject",
    "course",
    "error_type",
    "diagnosis",
    "source_file",
    "sentence",
    "answer",
]

EDGE_FIELDS = ["source", "target", "edge_type", "weight", "metadata"]

NODE_TYPES = {"student", "knowledge", "error", "resource", "exercise"}

EDGE_TYPES = {
    "student_practiced_knowledge",
    "student_made_error",
    "error_related_to_knowledge",
    "knowledge_from_resource",
    "exercise_targets_knowledge",
    "knowledge_prerequisite",
}

PREREQUISITES = [
    ("名词を动词", "何をしますか"),
    ("地点へ行きます", "动词ませんか"),
    ("过去式", "过去式疑问句"),
]


@dataclass
class GraphNode:
    node_id: str
    node_type: str
    attrs: dict[str, Any] = field(default_factory=dict)

    def to_row(self) -> dict[str, str]:
        row = {field_name: "" for field_name in NODE_FIELDS}
        row["node_id"] = self.node_id
        row["node_type"] = self.node_type
        for key, value in self.attrs.items():
            if key in row:
                row[key] = str(value)
        return row


@dataclass
class GraphEdge:
    source: str
    target: str
    edge_type: str
    weight: float = 1.0
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_row(self) -> dict[str, str]:
        return {
            "source": self.source,
            "target": self.target,
            "edge_type": self.edge_type,
            "weight": f"{self.weight:.4f}",
            "metadata": str(self.metadata),
        }


def normalize_id_part(value: str) -> str:
    return (
        str(value)
        .strip()
        .replace(" ", "_")
        .replace("/", "_")
        .replace(":", "_")
        .replace("\n", "_")
    )


def student_node_id(student_id: str) -> str:
    return f"student:{normalize_id_part(student_id)}"


def knowledge_node_id(subject: str, course: str, lesson: str, label: str) -> str:
    return (
        f"knowledge:{normalize_id_part(subject)}:"
        f"{normalize_id_part(course)}:{normalize_id_part(lesson)}:{normalize_id_part(label)}"
    )


def error_node_id(error_type: str, diagnosis: str, label: str) -> str:
    short = normalize_id_part(diagnosis[:48])
    return f"error:{normalize_id_part(error_type)}:{normalize_id_part(label)}:{short}"


def resource_node_id(subject: str, course: str, lesson: str, source_file: str) -> str:
    return (
        f"resource:{normalize_id_part(subject)}:"
        f"{normalize_id_part(course)}:{normalize_id_part(lesson)}:{normalize_id_part(source_file)}"
    )


def exercise_node_id(lesson: str, label: str, sentence: str) -> str:
    return f"exercise:{normalize_id_part(lesson)}:{normalize_id_part(label)}:{normalize_id_part(sentence[:40])}"
