#!/usr/bin/env bash
set -euo pipefail
umask 077
root=$(cd -- "$(dirname -- "$0")" && pwd -P)
if [[ -n ${QWEN_MODEL:-} && $QWEN_MODEL != /* ]]; then
    QWEN_MODEL="$PWD/$QWEN_MODEL"
fi
cd "$root"
if [[ ! -x bin/basalt ]]; then
    echo "Use start.sh from the Linux release archive. 请从免编译发行包运行。" >&2
    exit 1
fi
if [[ $(uname -sm) != "Linux x86_64" ]] || ! grep -qw avx2 /proc/cpuinfo; then
    echo "Requires Linux x86-64 with AVX2. 需要支持 AVX2 的 Linux x86-64。" >&2
    exit 1
fi
export PATH="/usr/lib/wsl/lib:/usr/bin:/bin:$PATH"
export LD_LIBRARY_PATH="/usr/lib/wsl/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
for tool in python3.12 curl nvidia-smi sha256sum; do
    command -v "$tool" >/dev/null || { echo "Missing / 缺少 $tool" >&2; exit 1; }
done
cap=$(nvidia-smi -i 0 --query-gpu=compute_cap --format=csv,noheader)
if [[ $cap != 8.6 ]]; then
    echo "GPU 0 must be SM 8.6. 需要 SM 8.6 显卡。 Detected $cap" >&2
    exit 1
fi
if [[ $# -gt 1 || ( $# == 1 && $1 != --check ) ]]; then
    echo "Usage: bash start.sh [--check]" >&2
    exit 2
fi
port=${QWEN_PORT:-8080}
if [[ ! $port =~ ^[1-9][0-9]{3,4}$ ]] || (( port < 1024 || port > 65535 )); then
    echo "QWEN_PORT must be 1024–65535" >&2
    exit 2
fi
if [[ -n ${QWEN_MODEL:-} && ( ! -f $QWEN_MODEL || $QWEN_MODEL != *.basalt ) ]]; then
    echo "QWEN_MODEL must point to an existing .basalt file. 请检查本地权重路径。" >&2
    exit 1
fi
mkdir -p .runtime
# 在本目录安装固定版本的工具和二进制依赖，不使用系统 pip。
uv="$root/.runtime/uv"
export UV_PROJECT_ENVIRONMENT="$root/.venv"
unset VIRTUAL_ENV PYTHONPATH PYTHONHOME
if [[ ! -f .runtime/ready || ! -x .venv/bin/python || ! -f .venv/lib/python3.12/site-packages/nvidia/cu13/lib/libcublas.so.13 ]]; then
    echo "Preparing the private runtime / 正在准备独立运行环境"
    curl --proto '=https' --proto-redir '=https' -fLsS --retry 3 -o .runtime/uv.whl https://files.pythonhosted.org/packages/82/2e/71128f4d8235d7d82560f0c9ab305f26880a2122e4402f464dff7aae14f1/uv-0.14.0-py3-none-manylinux2014_x86_64.manylinux_2_17_x86_64.whl
    echo 'db600d1278ae358b79cad74f956e1e147a9d234303dbf67c2749bb9f0446bb66  .runtime/uv.whl' | sha256sum -c -
    python3.12 -I - <<'PY'
from pathlib import Path
from zipfile import ZipFile
with ZipFile(".runtime/uv.whl") as wheel:
    Path(".runtime/uv").write_bytes(wheel.read("uv-0.14.0.data/scripts/uv"))
PY
    chmod 700 "$uv"
    "$uv" sync --frozen --no-build --no-dev --python /usr/bin/python3.12
    "$uv" pip install --python .venv/bin/python --no-deps --only-binary :all: --require-hashes -r configs/cublas.txt
    touch .runtime/ready
fi
export LD_LIBRARY_PATH="$root/.venv/lib/python3.12/site-packages/nvidia/cu13/lib:$LD_LIBRARY_PATH"
read -r expected file < configs/model.sha256
models="${XDG_DATA_HOME:-$HOME/.local/share}/qwen4-rtx3070/models"
model=${QWEN_MODEL:-"$models/$file"}
if [[ ! -f $model ]]; then
    mkdir -p "$models"
    echo "Downloading 35.46 GiB from Hugging Face / 正在下载模型，可中断续传"
    part="$model.part"
    size=38071519069
    have=0
    if [[ -f $part ]]; then have=$(stat -c %s "$part"); fi
    if (( $(df -B1 --output=avail "$models" | tail -1) < size - have )); then
        echo "Insufficient space / 模型所在磁盘空间不足" >&2
        exit 1
    fi
    if (( have < size )); then
        curl --proto '=https' --proto-redir '=https' --retry 4 -fL -C - -o "$part" "https://huggingface.co/r3v1/Qwen4-35B-A3B-abliterated-UD-Q4_K_XL-Basalt-Ada/resolve/eac52de2374dcb784650b73c3e4d9a9b4f0c7cd7/$file"
    fi
    echo "$expected  $part" | sha256sum -c - || { echo "Check the partial file / 请检查下载的 .part 文件" >&2; exit 1; }
    mv -nT -- "$part" "$model"
    [[ ! -e $part ]] || { echo "Concurrent model download / 另一个进程已写入权重" >&2; exit 1; }
    stat -Lc '%d %i %s %y %z' "$model" > .runtime/verified
fi
stamp=$(stat -Lc '%d %i %s %y %z' "$model")
if [[ ! -f .runtime/verified || $(cat .runtime/verified) != "$stamp" ]]; then
    echo "Checking model SHA-256 / 正在校验模型"
    echo "$expected  $model" | sha256sum -c -
    printf '%s\n' "$stamp" > .runtime/verified
fi
# 独立保存每个端口、模型路径对应的配置，不覆盖已有 Codex 会话。
key=$(printf '%s' "$model" | sha256sum | cut -c1-12)
local="$root/.runtime/$port-$key"
if [[ ! -e $local ]]; then
    python3.12 -I scripts/configure.py "$model" "$local" --port "$port"
fi
bin/basalt doctor --config "$local/qwen4.json"
printf 'Codex (optional / 可选)  export CODEX_HOME=%q\n' "$local/codex"
if [[ ${1:-} == --check ]]; then exit 0; fi
printf 'Local chat / 本地对话  http://127.0.0.1:%s/\n' "$port"
exec bin/basalt serve --config "$local/qwen4.json"
