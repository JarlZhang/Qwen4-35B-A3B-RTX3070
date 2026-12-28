#!/usr/bin/env bash
set -euo pipefail
cd -- "${1:?请指定 prepare.sh 生成的源码目录}"
if [[ ! -f src/models/qwen4exp/qwen4exp.cmake || ! -f uv.lock ]]; then
    echo "找不到 Qwen4 引擎源码或依赖锁文件" >&2
    exit 2
fi
uv sync --frozen --python 3.12
export PATH="$PWD/.venv/bin:$PATH"
cmake -S . -B build -G Ninja -DCMAKE_BUILD_TYPE=Release \
    -DCMAKE_CUDA_ARCHITECTURES=86 -DBASALT_MODELS=qwen4exp \
    -DCMAKE_CXX_FLAGS=-mtune=znver2 -DBASALT_PYTHON_ENV=OFF \
    -DBUILD_TESTING=ON -DBASALT_BUILD_BENCH=ON
cmake --build build --parallel "${JOBS:-4}"
