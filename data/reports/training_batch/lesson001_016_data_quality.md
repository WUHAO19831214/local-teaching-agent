# ANN 批量训练样本质量报告

- 学科：japanese
- 课程：minna_no_nihongo
- 课次：001, 002, 003, 004, 005, 006, 007, 008, 009, 010, 011, 012, 013, 014, 015, 016
- 模式：apply-and-train
- 候选 CSV：/Users/wuhao/LocalProjects/Codex/macmini/local-teaching-agent/minna-no-nihongo-agent/data/review/batch_training_candidates_lesson001_016.csv
- 总样本数：787
- 可直接应用样本数：187
- 风险/待处理样本数：600
- 本次新增写入 training.csv：83
- training.csv 已有重复：104

## 每课样本数

- lesson 001: 41
- lesson 002: 52
- lesson 003: 52
- lesson 004: 33
- lesson 005: 27
- lesson 006: 59
- lesson 007: 48
- lesson 008: 59
- lesson 009: 48
- lesson 010: 57
- lesson 011: 52
- lesson 012: 52
- lesson 013: 43
- lesson 014: 67
- lesson 015: 42
- lesson 016: 55

## 每个 Label 样本数

- い形容词过去: 7
- い形容词连接: 5
- て形变化: 21
- な形容词连接: 4
- 三者以上选择: 6
- 不定表达: 5
- 二者比较: 8
- 交通手段: 9
- 价格询问: 4
- 位置表达: 9
- 做客寒暄: 10
- 先后顺序: 6
- 全面否定: 4
- 共同动作: 4
- 出租车表达: 9
- 初次拜访: 8
- 判断句: 4
- 判断回答: 8
- 动作名词: 9
- 动作对象: 7
- 动作愿望: 8
- 动作时间: 5
- 动作询问: 6
- 动作连接: 6
- 动词分类: 8
- 动词时态: 6
- 助词省略: 4
- 印象询问: 6
- 原因表达: 5
- 原因询问: 7
- 句末助词: 8
- 同类追加: 6
- 名词修饰: 10
- 名词否定: 6
- 名词形容动词过去: 6
- 名词省略: 7
- 名词连接: 4
- 告辞寒暄: 9
- 喜好能力: 7
- 地点で动词: 4
- 场所指示: 6
- 场所疑问词: 8
- 大约数量: 5
- 委婉拒绝: 11
- 存在句: 34
- 完成表达: 9
- 对象助词: 6
- 属性描述: 5
- 并列: 3
- 应答表达: 3
- 开场表达: 3
- 形容词: 4
- 形容词修饰名词: 7
- 形容词名词化: 4
- 形容词否定: 6
- 形容词谓语: 6
- 思考表达: 4
- 性质询问: 4
- 愿望表达: 6
- 所在替换: 6
- 所属产地: 7
- 指示代词: 6
- 指示词体系: 6
- 指示连体词: 5
- 授受表达: 14
- 提议表达: 15
- 操作说明: 11
- 放置场所: 3
- 敬意表达: 3
- 数量表达: 5
- 数量词位置: 5
- 数量询问: 4
- 方法询问: 4
- 旅行感想: 12
- 时间疑问词: 6
- 时间表达: 4
- 时间长度询问: 6
- 最高级表达: 11
- 正在进行: 6
- 比较表达: 4
- 点餐结账: 12
- 状态习惯身份: 14
- 现象主语: 4
- 理解确认: 8
- 疑问判断: 8
- 疑问词: 7
- 目的表达: 9
- 礼貌表达: 6
- 禁止表达: 4
- 种类询问: 4
- 称呼表达: 5
- 移动方向: 3
- 程度副词: 8
- 程度数量副词: 8
- 结果存在: 3
- 自我介绍: 8
- 许可表达: 8
- 询问商品位置: 11
- 询问家人: 10
- 询问营业时间: 6
- 语言表达: 6
- 请求指示: 7
- 购物表达: 11
- 起点出处: 4
- 起点终点: 5
- 转折表达: 5
- 选择疑问句: 4
- 邀请表达: 16
- 邮寄表达: 13
- 部分列举: 4
- 量词疑问: 8
- 限定表达: 3
- 频度表达: 3

## 质量标记

- explanation_maybe_meaning: 343
- possible_multi_label_conflict: 154
- label_not_in_registry: 443
- topic_label_not_for_ann: 147
- duplicate_text_label: 6

## 风险样本示例

| text | label | lesson | flags |
| --- | --- | --- | --- |
| わたしは会社員です。 | 判断句 | 001 | explanation_maybe_meaning |
| ミラーさんはIMCの社員です。 | 判断句 | 001 | explanation_maybe_meaning;possible_multi_label_conflict |
| あの方はミラーさんです。 | 判断句 | 001 | explanation_maybe_meaning;possible_multi_label_conflict |
| ミラーさんは学生ですか。 | 名词否定 | 001 | explanation_maybe_meaning;possible_multi_label_conflict |
| ワンさんは銀行員ですか。 | 名词否定 | 001 | explanation_maybe_meaning |
| ミラーさんは会社員ですか。 | 疑问判断 | 001 | label_not_in_registry |
| はい、会社員です。 | 疑问判断 | 001 | label_not_in_registry;possible_multi_label_conflict |
| ミラーさんはアメリカ人ですか。 | 疑问判断 | 001 | label_not_in_registry;explanation_maybe_meaning |
| はい、アメリカ人です。 | 疑问判断 | 001 | label_not_in_registry;explanation_maybe_meaning |
| ミラーさんは先生ですか。 | 疑问判断 | 001 | label_not_in_registry;explanation_maybe_meaning |
| いいえ、先生じゃありません。 | 疑问判断 | 001 | label_not_in_registry |
| あの方はどなたですか。 | 疑问判断 | 001 | label_not_in_registry;possible_multi_label_conflict |
| ワットさんです。さくら大学の先生です。 | 疑问判断 | 001 | label_not_in_registry;explanation_maybe_meaning;possible_multi_label_conflict |
| サントスさんも会社員です。 | 同类追加 | 001 | label_not_in_registry |
| ミラーさんは会社員です。グプタさんも会社員です。 | 同类追加 | 001 | label_not_in_registry;explanation_maybe_meaning |
| グプタさんは会社員ですか。 | 同类追加 | 001 | label_not_in_registry;explanation_maybe_meaning |
| はい、会社員です。 | 同类追加 | 001 | label_not_in_registry;explanation_maybe_meaning;possible_multi_label_conflict |
| カリナさんも会社員ですか。 | 同类追加 | 001 | label_not_in_registry;explanation_maybe_meaning |
| いいえ、学生です。 | 同类追加 | 001 | label_not_in_registry |
| ミラーさんはIMCの社員です。 | 名词修饰 | 001 | explanation_maybe_meaning;possible_multi_label_conflict |
| ワットさんはさくら大学の先生です。 | 名词修饰 | 001 | explanation_maybe_meaning |
| あの方はどなたですか。 | 名词修饰 | 001 | explanation_maybe_meaning;possible_multi_label_conflict |
| ワットさんです。さくら大学の先生です。 | 名词修饰 | 001 | explanation_maybe_meaning;possible_multi_label_conflict |
| あの方はミラーさんです。 | 称呼表达 | 001 | label_not_in_registry;possible_multi_label_conflict |
| テレーザちゃんは何歳ですか。 | 称呼表达 | 001 | label_not_in_registry;possible_multi_label_conflict |
| 9歳です。 | 称呼表达 | 001 | label_not_in_registry;explanation_maybe_meaning |
| ミラーさんは学生ですか。 | 称呼表达 | 001 | label_not_in_registry;possible_multi_label_conflict |
| いいえ、会社員です。 | 称呼表达 | 001 | label_not_in_registry;explanation_maybe_meaning |
| おはようございます。 | 自我介绍 | 001 | label_not_in_registry;topic_label_not_for_ann |
| 佐藤さん、こちらはマイク・ミラーさんです。 | 自我介绍 | 001 | label_not_in_registry;topic_label_not_for_ann |

## ANN 训练结果

- 样本数：684
- 标签数：113
- 训练集 accuracy：0.8977
