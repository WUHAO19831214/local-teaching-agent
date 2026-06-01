# 规范化 training.csv 重建报告

- 模式：apply-and-train
- 输出 clean training：/Users/wuhao/LocalProjects/Codex/macmini/local-teaching-agent/minna-no-nihongo-agent/data/review/clean_training_lesson001_016.csv
- 原始候选样本数：787
- clean_training 样本数：325
- 最终 label 数：45
- 被排除 topic 标签数量：158
- label_not_in_registry 数量：443
- 多标签冲突数量：14
- explanation 疑似句意警告：113
- 旧 training.csv 备份：/Users/wuhao/LocalProjects/Codex/macmini/local-teaching-agent/minna-no-nihongo-agent/data/backups/training_before_normalized_rebuild_20260523_221922.csv
- ANN 训练样本数：325
- ANN label 数：45
- ANN training accuracy：1.0000

## 每课样本数

- lesson 001: 12
- lesson 002: 26
- lesson 003: 7
- lesson 004: 23
- lesson 005: 24
- lesson 006: 43
- lesson 007: 18
- lesson 008: 16
- lesson 009: 5
- lesson 010: 36
- lesson 011: 8
- lesson 012: 22
- lesson 013: 15
- lesson 014: 32
- lesson 015: 26
- lesson 016: 12

## 每个 Label 样本数

| label | count |
| --- | ---: |
| い形容词过去 | 7 |
| い形容词连接 | 5 |
| て形变化 | 21 |
| な形容词连接 | 3 |
| 交通手段 | 9 |
| 位置表达 | 9 |
| 共同动作 | 4 |
| 判断句 | 4 |
| 动作名词 | 9 |
| 动作对象 | 7 |
| 动作时间 | 5 |
| 动词分类 | 3 |
| 动词时态 | 6 |
| 原因表达 | 5 |
| 句末助词 | 8 |
| 名词修饰 | 8 |
| 名词否定 | 6 |
| 名词省略 | 5 |
| 名词连接 | 4 |
| 地点で动词 | 4 |
| 存在句 | 34 |
| 并列 | 3 |
| 应答表达 | 3 |
| 形容词否定 | 6 |
| 形容词谓语 | 6 |
| 愿望表达 | 6 |
| 指示代词 | 6 |
| 指示连体词 | 5 |
| 授受表达 | 13 |
| 提议表达 | 14 |
| 数量表达 | 5 |
| 时间疑问词 | 6 |
| 最高级表达 | 11 |
| 比较表达 | 4 |
| 状态习惯身份 | 14 |
| 疑问词 | 5 |
| 目的表达 | 9 |
| 禁止表达 | 4 |
| 移动方向 | 3 |
| 许可表达 | 8 |
| 起点终点 | 5 |
| 转折表达 | 4 |
| 选择疑问句 | 4 |
| 邀请表达 | 12 |
| 频度表达 | 3 |

## 少于 3 条样本的 Label

- 暂无。

## 排除原因统计

- label_not_in_registry: 443
- topic_label_not_for_ann: 158
