# 部署 Linux 预编译版

[English](deployment.md) · [简体中文](deployment.zh-CN.md) · [评测数据](../README.zh-CN.md) · [v0.2.0](https://github.com/JarlZhang/Qwen4-35B-A3B-RTX3070/releases/tag/v0.2.0)

**环境就绪后一条命令启动。** 包内有已优化的文本推理引擎、设备助手、Python 服务、网页和三档上下文配置。第一次联网获取 Python 依赖、cuBLAS 和 Q4 权重。本地对话无需编译器、完整 CUDA 工具链、Node.js 或 Codex 账号。

## 1. 检查环境

- 实测为 WSL2 中的 Ubuntu 24.04 x86-64。在 Linux 终端执行，优先使用 SSD 上的 Linux 文件系统。发行包不能在 Windows 原生运行。原生 Linux 尚未单独实测。
- CPU 支持 AVX2，编号 0 的 NVIDIA 显卡计算能力必须是 **8.6**，驱动 R580 或更新。实测卡为 RTX 3070 8 GB。SM 8.0、8.9 和 12.x 需要其他构建。WSL 使用 Windows 主机显卡驱动。
- 测试主机为 64 GB 内存，WSL 上限 44 GB，交换区 8 GB。单个模型、运行库与缓存建议留 45 GiB 可用空间，工作文件另留余量。这些是规划建议。
- 先阅读 [Q4 模型卡](https://huggingface.co/r3v1/Qwen4-35B-A3B-abliterated-UD-Q4_K_XL-Basalt-Ada)和[分发声明](../NOTICE.zh-CN.md)。未指定已有权重时，首次将下载 **35.46 GiB 权重**。需要连接 GitHub Releases、PyPI、files.pythonhosted.org、Hugging Face 及其下载 CDN。

```bash
uname -m
nvidia-smi --query-gpu=index,name,compute_cap,driver_version,memory.free --format=csv
free -h
df -h "$HOME"
```

在 WSL 中，NVIDIA 命令可能位于 `/usr/lib/wsl/lib`。缺少基础命令时先安装以下软件。启动器使用普通用户运行。

```bash
sudo apt-get update
sudo apt-get install -y ca-certificates curl python3.12 tar xz-utils coreutils
```

## 2. 一条命令启动

在用户主目录执行。先验证脚本再运行。[安装器源码](../scripts/install.sh)固定了发行包哈希，不写入现有 Codex 主目录。如果已有模型，请**先**按下文设置 `QWEN_MODEL`，再执行此命令。

```bash
curl -fL --retry 3 https://github.com/JarlZhang/Qwen4-35B-A3B-RTX3070/releases/download/v0.2.0/install.sh -o qwen4-rtx3070-v0.2.0.sh && echo '8ca8e4fde4d5de3964cabf37b23d05d5a0d5cea041942b8f57d9f7e1d00ff9cd  qwen4-rtx3070-v0.2.0.sh' | sha256sum -c - && bash qwen4-rtx3070-v0.2.0.sh
```

**可选设置**，只对当前终端生效。指定的本地文件必须匹配[权重 SHA-256](../configs/model.sha256)。自定义端口也会同步到生成的客户端配置。

```bash
export QWEN_MODEL="$HOME/models/Qwen4-35B-A3B-abliterated-UD-Q4_K_XL.basalt"
export QWEN_PORT=18080
```

也可手动下载[预编译压缩包](https://github.com/JarlZhang/Qwen4-35B-A3B-RTX3070/releases/download/v0.2.0/qwen4-35b-a3b-rtx3070-v0.2.0-linux-x86_64-sm86.tar.xz)和[校验清单](https://github.com/JarlZhang/Qwen4-35B-A3B-RTX3070/releases/download/v0.2.0/SHA256SUMS)。放在同一个新目录后执行以下命令。GitHub 自动提供的源码压缩包不含二进制。

```bash
name=qwen4-35b-a3b-rtx3070-v0.2.0-linux-x86_64-sm86
grep -F "  $name.tar.xz" SHA256SUMS | sha256sum -c - &&
  tar -xJf "$name.tar.xz" && bash "$name/start.sh"
```

## 3. 验收与使用

保留前台终端，加载完成后访问默认端口的[本地对话](http://127.0.0.1:8080/)。文本接口只监听本机回环地址，默认无密钥。请勿直接暴露到网络。修改端口后请替换链接中的端口。

```bash
base="http://127.0.0.1:${QWEN_PORT:-8080}"
curl --noproxy '*' -fsS "$base/health"
curl --noproxy '*' -fsS "$base/v1/chat/completions" \
  -H 'Content-Type: application/json' \
  -d '{"model":"qwen4-35b-a3b-500k","messages":[{"role":"user","content":"Return only the integer result of 17 + 25."}],"temperature":0,"reasoning_effort":"none","max_tokens":64}'
```

观察 `loaded: true`、524,288 上限和答案 `42`。启动器会打印可选的 `export CODEX_HOME=...`。如需 Codex CLI 0.180.0，请单独安装，将打印的 export 复制到另一个 Linux 终端，进入项目副本先运行 `codex -s read-only`。`codex` 默认 500K，`codex -p long400` 为 400K，`codex -p daily` 为旧小档。生成配置在未选择只读时允许写工作区。

## 重启、诊断和移除

用 Ctrl+C 停止本次前台服务。以后执行下方最后一条命令即可再次启动。新终端要重新设置自定义变量。`--check` 会准备完整依赖和模型，检查后退出，不启动服务。首次使用校验过的 uv 0.14.0、上游锁文件和固定的 NVIDIA cuBLAS 13.0.2.14。

```bash
home="${XDG_DATA_HOME:-$HOME/.local/share}/qwen4-rtx3070"
app="$home/qwen4-35b-a3b-rtx3070-v0.2.0-linux-x86_64-sm86"
bash "$app/start.sh" --check
bash "$app/start.sh"
```

- 中断后重跑，启动器将续传权重的 `.part` 文件。若哈希校验失败，检查并另行保存异常分片后重试。不要跳过校验。
- 可能出现 WSL 锁页内存或缺少 FFmpeg 的警告。实测范围限于文本。如启动失败，请检查编号 0 显卡、可用内存、交换区、端口占用和驱动版本。避免同时加载多个模型服务。
- 安装器将压缩包和版本目录放在 `$home` 下，自动下载的权重在 `$home/models`。私有 `.runtime` 目录可能含 Codex 会话。卸载时先停止服务并备份状态，只移除无需保留的版本目录和压缩包。共享权重按需保留。安装器不会注册服务或安装驱动。

自行构建可参考[安装与编译](setup.md)和[客户端配置](codex.md)。
