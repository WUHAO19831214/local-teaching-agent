from __future__ import annotations

import argparse
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from gnn.build_learning_graph import GRAPHS_DIR, build_learning_graph
from gnn.graph_recommender import recommend_next


def main() -> None:
    parser = argparse.ArgumentParser(description="Recommend next learning focus from GNN graph baseline.")
    parser.add_argument("--student", default="default_student")
    args = parser.parse_args()

    graph = build_learning_graph(args.student)
    result = recommend_next(args.student)
    print(f"图节点数量：{graph['node_count']}")
    print(f"图边数量：{graph['edge_count']}")
    print("推荐学习重点：")
    for item in result["recommendations"]:
        print(f"- {item['target_label']} | priority={item['priority_score']}")
        print(f"  理由：{item['reason']}")
        print(f"  行动：{item['recommended_action']}")
        print(f"  练习：{item['example_exercise']}")
    print(f"recommendations: {GRAPHS_DIR / 'recommendations.json'}")


if __name__ == "__main__":
    main()
