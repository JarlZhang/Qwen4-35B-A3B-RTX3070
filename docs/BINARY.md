# Qwen4-35B-A3B · RTX 3070 · v0.2.0

[English guide](https://github.com/JarlZhang/Qwen4-35B-A3B-RTX3070/blob/v0.2.0/docs/deployment.md) · [中文部署指南](https://github.com/JarlZhang/Qwen4-35B-A3B-RTX3070/blob/v0.2.0/docs/deployment.zh-CN.md)

From the extracted directory, run `bash start.sh`. Linux x86-64, AVX2, Ubuntu 24.04, Python 3.12, curl, a working NVIDIA R580+ driver and an SM 8.6 GPU are required. First launch downloads binary dependencies and a **35.46 GiB** third-party model. Read [the model card](https://huggingface.co/r3v1/Qwen4-35B-A3B-abliterated-UD-Q4_K_XL-Basalt-Ada) and the bundled notices before use. Keep the extracted directory private. Settings and local CLI state live under `.runtime`.

在解压目录运行 `bash start.sh`。要求 Linux x86-64、AVX2、Ubuntu 24.04、Python 3.12、curl、可用的 NVIDIA R580 或更新驱动及 SM 8.6 显卡。首次联网下载运行依赖和 **35.46 GiB** 第三方权重。使用前请阅读上方模型卡和随包声明。请勿共享含本机配置与会话的 `.runtime` 目录。

- Local chat / 本地对话 · `http://127.0.0.1:8080/`
- Existing file / 复用已有权重 · `QWEN_MODEL=/absolute/path/to/model.basalt bash start.sh`
- Alternate port / 其他端口 · `QWEN_PORT=18080 bash start.sh`
- Prepare and check, including downloads / 准备并检查，包含下载 · `bash start.sh --check`
- Stop the foreground process / 停止本次前台进程 · `Ctrl+C`

The binary includes modified Basalt and NVIDIA runtime components. Original work is 0BSD. See `NOTICE.md`, `NOTICE.zh-CN.md`, `LICENSES/Basalt-MIT.txt`, `LICENSES/NVIDIA-CUDA.txt` and `THIRD_PARTY_LICENSES` in this archive.
