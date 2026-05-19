# macOS App 封装准备

第一版 UI 已经可以通过本地 Flask 服务运行：

```bash
scripts/run_ui.sh
```

后续可以用 Automator 或 Platypus 把 `scripts/run_ui.sh` 封装成一个 macOS App。

## Automator 方案

1. 打开 Automator。
2. 新建“应用程序”。
3. 添加“运行 Shell 脚本”。
4. 写入：

```bash
/Users/wuhao/LocalProjects/Codex/macmini/local-teaching-agent/minna-no-nihongo-agent/scripts/run_ui.sh
```

5. 保存为 `Minna no Nihongo Agent.app`。
6. 启动 App 后，在浏览器访问 `http://127.0.0.1:7860`。

## Platypus 方案

1. 安装 Platypus。
2. App Name 填写 `Minna no Nihongo Agent`。
3. Script Path 选择 `scripts/run_ui.sh`。
4. Interface 可先选择 `Text Window`，便于观察 Flask 日志。
5. 打包后启动，再访问 `http://127.0.0.1:7860`。

## 注意

- 不要把项目移动到 iCloud、桌面、文稿或网盘同步目录。
- `.venv`、学生档案和会话日志只保留在本机，不提交到 GitHub。
- 如果未来要做真正桌面 App，可再评估 pywebview、Tauri 或原生 Swift 包壳。
