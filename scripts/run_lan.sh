#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

cd "${PROJECT_ROOT}"

if [[ ! -d ".venv" ]]; then
  echo "未找到 .venv，请先创建虚拟环境并安装依赖。"
  exit 1
fi

source ".venv/bin/activate"

LAN_IP="$(ipconfig getifaddr en0 2>/dev/null || true)"
if [[ -z "${LAN_IP}" ]]; then
  LAN_IP="$(ipconfig getifaddr en1 2>/dev/null || true)"
fi

echo "Mac mini 当前局域网 IP：${LAN_IP:-未检测到}"
echo "iPad 请在同一 Wi-Fi 下打开："
echo "http://${LAN_IP:-<上方IP>}:7860"
echo

python3 web/app.py --host 0.0.0.0 --port 7860
