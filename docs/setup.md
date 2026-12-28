# 从一台 Windows 主机到第一次本地推理

[返回首页](../README.md) · [RTX 3070 推荐配置](rtx-3070.md) · [接入 Codex](codex.md) · [实验配置](engine.md)

以下命令按 PowerShell 与 Bash 分开。已有正常工作的 WSL2 和 NVIDIA 环境可以从第三节开始。本项目没有安装或改动宿主机驱动的脚本。

## 1. 先估算资源

| 资源 | 本次观察 | 准备环境时的含义 |
|---|---|---|
| CPU | Ryzen 7 3800X，8 核 16 线程，AVX2 | 量化专家的部分计算落在 CPU。日用配置为 7 个池工作线程加主线程 |
| 显卡 | RTX 3070 8 GiB，SM 86，功耗上限 220 W | 桌面也占显存。保留 512 MiB，关闭其他占用显存的推理任务 |
| 传输 | 一次测得内存读约 37.9 GB/s，PCIe 4.0 x16 主机到设备 26.4 GB/s | CPU 型号、内存通道和插槽带宽都会影响结果 |
| 主机 | DDR4-3200 64 GB | WSL 上限 44 GB，交换区 8 GB。20 GB 是名义余量，实际可用内存会变化 |
| 存储 | 发行版位于第二块 SSD，模型和源码在 Linux 文件系统内 | 文件映射的嵌入表被回收后会重新读盘。不要把 SSD 吞吐当内存带宽 |
| Q4 权重 | 38,071,519,069 B，约 35.46 GiB | 日常只需这一个文件 |
| STQ 对照包 | 26,498,930,153 B，约 24.68 GiB | 两个包合计约 64.57 GB，日常构建不需要 STQ |

早期 Q4 加载后，Ubuntu 整体约用 36–37 GiB，桌面与引擎合计约 7.2 GiB 显存。长上下文和编译有新的峰值，早期数值不能当作固定预算。建议单包实验至少准备 **60 GiB 可用空间**，再根据编译副本、CUDA 工具链、缓存和日志增加余量。这个数字是规划建议，未测出硬下限。

## 2. WSL2 和 GPU

在 PowerShell 中检查已有发行版。列表的 VERSION 列应为 2。

```powershell
wsl.exe --version
wsl.exe --list --verbose
Get-PhysicalDisk | Select-Object FriendlyName, MediaType, Size
Get-Volume | Select-Object DriveLetter, SizeRemaining, Size
```

对于新的独立发行版，可在支持 `--location` 的 WSL 中指定 SSD 目录。下面的 D 盘只是示例。已有同名发行版请直接使用，先用 `wsl.exe --help` 确认所装版本支持的参数。

```powershell
wsl.exe --install -d Ubuntu-24.04 --location D:\WSL\Ubuntu-24.04
wsl.exe -d Ubuntu-24.04
```

想复现内存预算时，将下面两项合并进 Windows 用户目录的 `.wslconfig`。该文件作用于共享 WSL2 虚拟机，Docker Desktop 等可能同时使用资源。改动需要在 WSL 虚拟机重新启动后验证。重启前保存所有发行版中的工作。

```ini
[wsl2]
memory=44GB
swap=8GB
```

WSL 内执行检查。

```bash
uname -m
free -h
swapon --show
df -h "$HOME"
nvidia-smi
```

WSL 使用 Windows 主机提供的 GPU 驱动。在 Ubuntu 内安装面向 WSL 的 CUDA Toolkit，避免安装会带入 Linux 显卡驱动的元包。若 `nvidia-smi` 未在 PATH 中，试用 `/usr/lib/wsl/lib/nvidia-smi`。参考 [Microsoft WSL 命令](https://learn.microsoft.com/en-us/windows/wsl/basic-commands)、[内存与交换区配置](https://learn.microsoft.com/en-us/windows/wsl/wsl-config) 和 [NVIDIA CUDA on WSL](https://docs.nvidia.com/cuda/wsl-user-guide/index.html)。

## 3. 构建依赖

| 组件 | 复测环境 |
|---|---|
| OS / Python | Ubuntu 24.04 x86_64 / Python 3.12 |
| C/C++ | GCC/G++ 13.3 |
| CUDA 编译器 | nvcc 13.0.88 |
| 驱动 / cuBLAS | 581.57 / 13.0.2.14 |
| 构建工具 | CMake 3.31.10，Ninja 1.13.2 |
| 引擎 | Basalt-Ampere `v0.11.0-ampere.2`，仅编译 `qwen4exp` |

Ubuntu 常用依赖如下。已经具备相应版本时跳过安装。CUDA 13 工具链和 cuBLAS 需根据 [NVIDIA 的安装选择器](https://developer.nvidia.com/cuda-downloads) 单独安装。需要同时具备编译器、头文件、运行库和 cuBLAS，只有 `nvidia-smi` 不够。

```bash
sudo apt-get update
sudo apt-get install -y git build-essential python3 python3-venv curl ca-certificates bubblewrap
python3 -m venv "$HOME/.venvs/qwen-build"
source "$HOME/.venvs/qwen-build/bin/activate"
python -m pip install 'cmake==3.31.10' 'ninja==1.13.2' uv
cmake --version
ninja --version
g++ --version
nvcc --version
uv --version
```

若使用 NVIDIA 默认前缀，可以在当前 shell 中设置下面的环境变量。自定义工具链请按实际位置替换。包括运行服务的新终端也要能找到 cuBLAS。

```bash
export CUDA_HOME=/usr/local/cuda-13.0
export CUDACXX="$CUDA_HOME/bin/nvcc"
export PATH="$CUDA_HOME/bin:/usr/lib/wsl/lib:$PATH"
export LD_LIBRARY_PATH="$CUDA_HOME/lib64:/usr/lib/wsl/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
python3 -c 'import ctypes; ctypes.CDLL("libcublas.so.13"); print("cuBLAS OK")'
```

## 4. 获取源码和构建

```bash
cd "$HOME"
git clone https://github.com/JarlZhang/Qwen4-35B-A3B-RTX3070.git
cd Qwen4-35B-A3B-RTX3070
sha256sum -c patches/SHA256SUMS
bash scripts/prepare.sh daily work/daily
git -C work/daily rev-parse HEAD
git -C work/daily diff --stat
JOBS=4 bash scripts/build.sh work/daily
```

第一条 Git 输出应为 `3c7a824a8379f064be0337824e4f35287141f5be`。日用版应显示 19 个有改动的文件。`prepare.sh` 拒绝覆盖现有目录。需要重试编译时只重跑 `build.sh`。构建脚本在引擎目录以 `uv sync --frozen --python 3.12` 使用上游的依赖锁文件，随后运行以下核心命令。

```bash
# 仅用于解释脚本，在引擎源码目录执行
cmake -S . -B build -G Ninja -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_CUDA_ARCHITECTURES=86 -DBASALT_MODELS=qwen4exp \
  -DCMAKE_CXX_FLAGS=-mtune=znver2 -DBASALT_PYTHON_ENV=OFF \
  -DBUILD_TESTING=ON -DBASALT_BUILD_BENCH=ON
cmake --build build --parallel 4
```

`-mtune=znver2` 是为 Zen 2 调度指令。`86` 选择 Ampere SM 86，A100 等同属 Ampere 的其他架构不能直接套用。构建出的 `bin/basalt` 会用同一源码树中的 `serve/` 和 `.venv/`，请保留整个目录。不要把手头已有的发行包 Python 服务与这里的候选二进制混用。

## 5. 权重

阅读 [Q4 社区包模型卡和许可](https://huggingface.co/r3v1/Qwen4-35B-A3B-abliterated-UD-Q4_K_XL-Basalt-Ada)。文件名、格式和校验值缺一不可。相同模型名的 GGUF 和其他 Basalt 转换包可能有不同的模板或布局。

```bash
# 在本项目根目录执行。已下载时只做校验。
ROOT="$PWD"
mkdir -p "$HOME/models"
FILE=Qwen4-35B-A3B-abliterated-UD-Q4_K_XL.basalt
MODEL="$HOME/models/$FILE"
URL="https://huggingface.co/r3v1/Qwen4-35B-A3B-abliterated-UD-Q4_K_XL-Basalt-Ada/resolve/main/$FILE"
curl --fail --location --continue-at - --output "$MODEL" "$URL"
(cd "$HOME/models" && sha256sum -c "$ROOT/configs/model.sha256")
```

若哈希不符，请先检查是否下载了指针文件、分片、错误页面，或发布方已更新文件。本项目记录的是实验文件哈希。不要将新文件的测试数字直接混入历史数据。

## 6. 生成配置并启动

```bash
python3 scripts/configure.py "$MODEL" work/local
work/daily/bin/basalt doctor --config "$PWD/work/local/qwen4.json"
work/daily/bin/basalt serve --config "$PWD/work/local/qwen4.json"
```

`configure.py` 将权重绝对路径写入新的 `work/local/qwen4.json`，把独立 CLI 配置写入 `work/local/codex/`。它只验证文件存在和后缀，内容核验由上一步的 SHA-256 完成。移动目录后请重新生成。服务只监听 `127.0.0.1:8080`，无需云端密钥。保持本终端运行，在另一个终端检查。

```bash
curl --noproxy '*' -fsS http://127.0.0.1:8080/health
curl --noproxy '*' -fsS http://127.0.0.1:8080/v1/models
curl --noproxy '*' -fsS http://127.0.0.1:8080/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{"model":"qwen4-35b-a3b-500k","messages":[{"role":"user","content":"只输出 17 与 25 的和。"}],"max_tokens":128,"reasoning_effort":"none","temperature":0}'
```

预期健康检查中 `status` 为 `ok`，模型加载完成时 `loaded` 为真、`loading` 为假。最后一条的正文应为 42。首次加载与从休眠唤醒都会增加等待。用 `Ctrl+C` 停止自己的前台服务，会打断未完成的请求。

## 7. 常见问题

| 现象 | 先做的检查 |
|---|---|
| 编译时找不到 nvcc | 检查 `CUDACXX` 和实际 CUDA 前缀。首次 CMake 配置会缓存编译器路径 |
| CMake 配置长时间停在探测依赖 | WSL 继承的 Windows PATH 可能使跨文件系统探测变慢。优先使用 Linux 的工具目录，确认 `which cmake ninja nvcc` |
| `ptxas` 或 `cc1plus` 被系统终止 | 将 `JOBS` 调到 2，检查可用内存与系统日志。大型 CUDA 翻译单元可能持续数分钟 |
| 编译成功但找不到 cuBLAS | 在启动服务的同一终端运行上面的 `ctypes.CDLL` 检查，确认是 13 系列库 |
| 端口占用 | 先检查 `ss -ltnp`。不要对正在使用的模型服务再启动一个副本 |
| 显存或预填充缓冲分配失败 | 查看桌面和其他 GPU 进程。先验证小窗口，再尝试长窗口，保留分配日志 |
| 短问答可用，长任务忽然变慢 | 对照 `free -h`、`vmstat 5` 和服务端新读量，分开看交换压力、重新预填充和解码 |

下一步可按 [Codex 使用说明](codex.md) 验证工具、跨请求复用与自动压缩。
