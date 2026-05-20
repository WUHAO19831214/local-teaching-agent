# GNN Learning Graph Baseline

本模块不替换 ANN。当前分工是：

- ANN：把学生输入句子识别为语法标签。
- GNN learning graph：把 student、knowledge、error、resource、exercise 建成关系图。
- Gemma：根据 ANN 标签和规则诊断生成中文教学解释。

第一版暂不训练复杂深度 GNN，而是使用可解释的图结构、规则推荐和 `networkx + numpy` 图传播 baseline。

## 输出

```text
data/graphs/nodes.csv
data/graphs/edges.csv
data/graphs/learning_graph.json
data/graphs/recommendations.json
```

## 命令

```bash
python scripts/build_learning_graph.py --student default_student
python scripts/recommend_next.py --student default_student
```

后续可以在这个图结构基础上升级为 PyTorch Geometric 或 DGL 的真实 GNN。
