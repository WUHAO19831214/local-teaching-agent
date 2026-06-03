# 本地启动与项目目录说明

## 1. 正式项目目录

以后只认下面这个目录作为正式运行项目：

```bash
/Users/wuhao/LocalProjects/Codex/macmini/local-teaching-agent/minna-no-nihongo-agent
```

不要把正式项目放到 iCloud、Documents、Desktop 或网盘同步目录中运行。

## 2. Mac mini 启动方式

在 Mac mini 终端执行：

```bash
cd /Users/wuhao/LocalProjects/Codex/macmini/local-teaching-agent/minna-no-nihongo-agent
./scripts/run_lan.sh
```

如果电脑重启、终端关闭或服务停止，就重新执行上面的命令。

## 3. 访问方式

Mac mini 本机访问：

```text
http://127.0.0.1:7860
```

iPad / Mac Air 在同一局域网访问：

```text
http://Mac mini 当前局域网IP:7860
```

查看 Mac mini 当前局域网 IP：

```bash
ipconfig getifaddr en0
```

## 4. 常见检查命令

检查 7860 端口是否已有服务：

```bash
lsof -iTCP:7860 -sTCP:LISTEN
```

检查本机网页是否可访问：

```bash
curl -I http://127.0.0.1:7860/
```

检查 Git 工作区状态：

```bash
git status
```

## 5. 两台电脑协作原则

- Mac mini 是主运行机器。
- Mac Air 不要直接使用 iCloud 同步目录运行项目。
- Mac Air 如需开发，应从 GitHub 单独 clone 一份项目。
- 两台电脑通过 GitHub 同步代码。
- `.venv/`、学生数据、sessions、运行缓存不要通过 iCloud 同步。
- 换电脑前先执行 `git status`，必要时 commit 或 stash。

## 6. 教材和数据主要位置

| 位置 | 用途 | 是否建议手工编辑 |
|---|---|---|
| `data/materials/japanese/minna_no_nihongo/` | UI 导入的教材档案 | 可谨慎编辑 |
| `data/structured/japanese/minna_no_nihongo/` | 每课结构化资料、例句、语法、练习候选 | 可谨慎编辑 |
| `data/training.csv` | ANN 正式训练集 | 谨慎编辑，改后需要重训 |
| `data/label_registry.json` | 标签字典 | 可谨慎编辑 |
| `data/label_alias_map.json` | 标签归一化映射 | 可谨慎编辑 |
| `data/review/` | 教师审核、候选样本、诊断冲突 | 半自动生成，谨慎编辑 |
| `data/students/` | 学生学情、互动、错误复习记录 | 程序运行数据，不建议手工改 |
| `data/graphs/` | GNN 学习图与推荐结果 | 程序运行数据，不建议手工改 |

