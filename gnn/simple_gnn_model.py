from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import networkx as nx
import numpy as np


PROJECT_ROOT = Path(__file__).resolve().parents[1]
GRAPHS_DIR = PROJECT_ROOT / "data" / "graphs"


def load_graph(path: Path | None = None) -> dict[str, Any]:
    graph_path = path or GRAPHS_DIR / "learning_graph.json"
    if not graph_path.exists():
        return {"nodes": [], "edges": []}
    return json.loads(graph_path.read_text(encoding="utf-8"))


def build_networkx_graph(graph: dict[str, Any]) -> nx.DiGraph:
    nx_graph = nx.DiGraph()
    for node in graph.get("nodes", []):
        nx_graph.add_node(node["node_id"], **node)
    for edge in graph.get("edges", []):
        try:
            weight = float(edge.get("weight", 1.0))
        except (TypeError, ValueError):
            weight = 1.0
        nx_graph.add_edge(edge["source"], edge["target"], edge_type=edge.get("edge_type", ""), weight=weight)
    return nx_graph


def compute_risk_scores(graph: dict[str, Any] | None = None) -> dict[str, dict[str, Any]]:
    graph_data = graph or load_graph()
    nx_graph = build_networkx_graph(graph_data)
    knowledge_nodes = [
        (node_id, attrs)
        for node_id, attrs in nx_graph.nodes(data=True)
        if attrs.get("node_type") == "knowledge"
    ]
    if not knowledge_nodes:
        return {}

    raw_scores: dict[str, float] = {node_id: 0.0 for node_id, _ in knowledge_nodes}
    mastery_levels: dict[str, float] = {node_id: 0.0 for node_id, _ in knowledge_nodes}

    for source, target, attrs in nx_graph.edges(data=True):
        edge_type = attrs.get("edge_type")
        weight = float(attrs.get("weight", 1.0))
        if edge_type == "student_practiced_knowledge" and target in raw_scores:
            mastery_levels[target] = max(mastery_levels[target], min(5.0, np.log1p(weight)))
        elif edge_type == "student_made_error":
            for _, knowledge, rel_attrs in nx_graph.out_edges(target, data=True):
                if rel_attrs.get("edge_type") == "error_related_to_knowledge" and knowledge in raw_scores:
                    raw_scores[knowledge] += weight

    for pre, target, attrs in nx_graph.edges(data=True):
        if attrs.get("edge_type") == "knowledge_prerequisite" and target in raw_scores and pre in raw_scores:
            if raw_scores[target] > 0 and mastery_levels.get(pre, 0.0) < 2.0:
                raw_scores[pre] += raw_scores[target] * 0.35

    max_score = max(raw_scores.values()) if raw_scores else 0.0
    scores: dict[str, dict[str, Any]] = {}
    for node_id, attrs in knowledge_nodes:
        base = raw_scores.get(node_id, 0.0)
        normalized = float(base / max_score) if max_score else 0.0
        mastery_penalty = max(0.0, (5.0 - mastery_levels.get(node_id, 0.0)) / 5.0)
        risk_score = round(min(1.0, (normalized * 0.75) + (mastery_penalty * 0.25)), 4)
        scores[node_id] = {
            "node_id": node_id,
            "label": attrs.get("label", ""),
            "lesson": attrs.get("lesson", ""),
            "subject": attrs.get("subject", ""),
            "course": attrs.get("course", ""),
            "risk_score": risk_score,
            "raw_error_signal": round(base, 4),
            "mastery_signal": round(mastery_levels.get(node_id, 0.0), 4),
        }
    return scores
