# Deploy the prebuilt Linux server

[English](deployment.md) · [简体中文](deployment.zh-CN.md) · [Results](../README.md) · [v0.2.0](https://github.com/JarlZhang/Qwen4-35B-A3B-RTX3070/releases/tag/v0.2.0)

**One command after prerequisites.** The archive includes the patched text engine, device helper, Python server, web client and settings for three context tiers. Python dependencies, cuBLAS and the Q4 weights are downloaded on first use. You do not need a compiler, the CUDA Toolkit, Node.js or a Codex account for local chat.

## 1. Check the host

- Tested on Ubuntu 24.04 x86-64 under WSL2. Use the Linux terminal, preferably on the Linux SSD filesystem. This archive is not a Windows executable. Native Linux was not independently tested.
- AVX2 CPU, an NVIDIA GPU with compute capability **8.6** at index 0 and an R580 or newer driver. Only the RTX 3070 8 GB was measured. SM 8.0, 8.9 and 12.x require a different build. WSL uses the Windows NVIDIA driver.
- Test host: 64 GB system RAM, 44 GB WSL limit, 8 GB swap. Budget 45 GiB of free Linux storage for one model, the runtime and caches. Keep more room for work files. These are planning figures, not hard minimums.
- Read the [Q4 model card](https://huggingface.co/r3v1/Qwen4-35B-A3B-abliterated-UD-Q4_K_XL-Basalt-Ada) and [license notices](../NOTICE.md). First run downloads **35.46 GiB of weights** unless a local copy is specified. Allow access to GitHub Releases, PyPI, files.pythonhosted.org and Hugging Face including its download CDN.

```bash
uname -m
nvidia-smi --query-gpu=index,name,compute_cap,driver_version,memory.free --format=csv
free -h
df -h "$HOME"
```

In WSL the NVIDIA tool may be under `/usr/lib/wsl/lib`. If the basic Ubuntu commands are missing, install them once. The launcher itself runs as an ordinary user.

```bash
sudo apt-get update
sudo apt-get install -y ca-certificates curl python3.12 tar xz-utils coreutils
```

## 2. Start with one command

Run this from your home directory. It verifies the installer before execution. The [installer source](../scripts/install.sh) pins the archive digest. This command never modifies your existing Codex home. If you already have the model, set `QWEN_MODEL` as shown below **before** running the command.

```bash
curl -fL --retry 3 https://github.com/JarlZhang/Qwen4-35B-A3B-RTX3070/releases/download/v0.2.0/install.sh -o qwen4-rtx3070-v0.2.0.sh && echo '8ca8e4fde4d5de3964cabf37b23d05d5a0d5cea041942b8f57d9f7e1d00ff9cd  qwen4-rtx3070-v0.2.0.sh' | sha256sum -c - && bash qwen4-rtx3070-v0.2.0.sh
```

**Optional overrides** for this terminal. The local file must match the published [model SHA-256](../configs/model.sha256). A custom port also updates the generated provider.

```bash
export QWEN_MODEL="$HOME/models/Qwen4-35B-A3B-abliterated-UD-Q4_K_XL.basalt"
export QWEN_PORT=18080
```

You can also download the [archive](https://github.com/JarlZhang/Qwen4-35B-A3B-RTX3070/releases/download/v0.2.0/qwen4-35b-a3b-rtx3070-v0.2.0-linux-x86_64-sm86.tar.xz) and [checksums](https://github.com/JarlZhang/Qwen4-35B-A3B-RTX3070/releases/download/v0.2.0/SHA256SUMS) manually. Run the following in a new directory containing both. GitHub’s automatic source ZIP and tarball omit the binaries.

```bash
name=qwen4-35b-a3b-rtx3070-v0.2.0-linux-x86_64-sm86
grep -F "  $name.tar.xz" SHA256SUMS | sha256sum -c - &&
  tar -xJf "$name.tar.xz" && bash "$name/start.sh"
```

## 3. Verify and use

Keep the terminal open. When loading finishes, open [local chat](http://127.0.0.1:8080/) on the default port. The text API listens only on loopback and has no key by default. Do not expose it to the network. For a different port substitute the value you chose.

```bash
base="http://127.0.0.1:${QWEN_PORT:-8080}"
curl --noproxy '*' -fsS "$base/health"
curl --noproxy '*' -fsS "$base/v1/chat/completions" \
  -H 'Content-Type: application/json' \
  -d '{"model":"qwen4-35b-a3b-500k","messages":[{"role":"user","content":"Return only the integer result of 17 + 25."}],"temperature":0,"reasoning_effort":"none","max_tokens":64}'
```

Look for `loaded: true`, a 524,288 limit and the answer `42`. The launcher prints an optional `export CODEX_HOME=...` command. To use Codex CLI 0.180.0, install it separately, copy the printed export into a second Linux terminal, switch to a project copy and use `codex -s read-only` first. Plain `codex` selects 500K, `codex -p long400` selects 400K and `codex -p daily` selects the legacy small tier. Generated settings allow workspace writes unless you select read-only mode.

## Restart, diagnosis and removal

Stop your foreground server with Ctrl+C. Repeat the last command below to start again. Reapply any custom variables in new terminals. `--check` prepares the full runtime and model, then exits without serving. Downloads use verified uv 0.14.0, the upstream frozen lockfile and a pinned NVIDIA cuBLAS 13.0.2.14 wheel.

```bash
home="${XDG_DATA_HOME:-$HOME/.local/share}/qwen4-rtx3070"
app="$home/qwen4-35b-a3b-rtx3070-v0.2.0-linux-x86_64-sm86"
bash "$app/start.sh" --check
bash "$app/start.sh"
```

- If the transfer breaks, rerun the installer. The launcher resumes the model’s `.part` file. If a checksum fails, inspect the partial file and move it aside before retrying. Never skip the checksum.
- A WSL pinned-memory warning or missing FFmpeg may appear. The tested path is text only. If startup fails, check GPU 0, available RAM, swap, port ownership and driver version. Avoid simultaneous inference servers.
- The installer keeps its archive and version directory below `$home`. Automatic model downloads live under `$home/models`. The private `.runtime` directory may contain Codex sessions. To uninstall, stop the server, back up that state and remove only the version directory and archive you intend to retire. Keep shared weights if needed. No service or driver is registered.

For source builds see [build instructions](../CONTRIBUTING.md) and the [detailed Chinese setup](setup.md).
