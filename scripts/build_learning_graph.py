from __future__ import annotations

import argparse
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from gnn.build_learning_graph import GRAPHS_DIR, build_learning_graph


def main() -> None:
    parser = argparse.ArgumentParser(description="Build local learning graph for GNN baseline.")
    parser.add_argument("--student", default="default_student")
    args = parser.parse_args()

    graph = build_learning_graph(args.student)
    print(f"图节点数量：{graph['node_count']}")
    print(f"图边数量：{graph['edge_count']}")
    print(f"learning_graph: {GRAPHS_DIR / 'learning_graph.json'}")


if __name__ == "__main__":
    main()
