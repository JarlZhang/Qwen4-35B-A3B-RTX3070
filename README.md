# Qwen4-35B-A3B 在 RTX 3070 8 GB 上的推荐配置

**Ryzen 7 3800X · RTX 3070 8 GB · DDR4-3200 64 GB · SSD · WSL2 Ubuntu 24.04**

这台机器上用 Codex 写代码，我会选 **UD-Q4_K_XL 权重、INT8 KV、MTP 4、7 个 CPU 工作线程，默认 500K，450K 自动压缩**。同机长任务对照中，500K 的开发和 UI 普通请求分别解码 **63.1 和 62.2 token/s**，两项事实核对均为 **107/107**。如果主要工作是反复编写和运行浏览器测试，可以切换到 400K。

[完整推荐参数](docs/rtx-3070.md) · [安装与构建](docs/setup.md) · [Codex 接入](docs/codex.md) · [配置文件](configs/engine.json) · [实测依据](docs/long-tasks.md)

## 同款硬件怎么配

| 位置 | 推荐值 | 选择依据 |
|---|---|---|
| 主机 | WSL 内存上限 `44GB`，交换区 `8GB`，模型放 Linux 文件系统所在的 SSD | 权重约 35.46 GiB，需要系统内存和显存协同工作 |
| 权重 | [r3v1 UD-Q4_K_XL](https://huggingface.co/r3v1/Qwen4-35B-A3B-abliterated-UD-Q4_K_XL-Basalt-Ada) 的 `.basalt` 文件 | 主要开发、UI 和长上下文验证都用这份权重 |
| 引擎 | [Basalt-Ampere](https://github.com/dunkman/Basalt-Ampere/releases/tag/v0.11.0-ampere.2) + 本仓库 `daily` 三份补丁，`sm_86`、`znver2` | 包含 3800X 量化内核、3070 显存调度和跨请求缓存改动 |
| CPU | `pool-workers=7`，`prefill-cpu-share=0.6`，`prefill=auto` | 给主线程留出一个物理核的运算余量，预填充由 CPU 和 GPU 分担 |
| 显存 | `kv=int8`，`kv-resident=20480`，专家缓存自动，预留 `512 MiB` | 只把部分 KV 放在显存里，给热专家和临时缓冲留空间 |
| 主存 | 预留 `3072 MiB`，检查点池 `320 MiB`，`prompt-cache=3` | 控制检查点占用，支持复用较早的输入 |
| 生成 | `drafter=mtp`，`spec=4`，`max-running=1`，努力程度 `low` | 同机混合基准中，窗口 4 的加权解码快于 6 和 8 |
| Codex | `500000` 声明，`475000` 有效，`450000` 触发压缩，`X-Basalt-Compact: v1` | 给工具结果和后续生成留空间，摘要请求可以复用历史前缀 |

**同配置直接用下方命令。** [引擎模板](configs/engine.json)与本机日用文件逐字节相同，生成脚本会将模型路径换成你的绝对路径。[参数说明](docs/rtx-3070.md)列出其余开关、取舍和实测资源峰值。以上推荐以单用户连续编程、验收正确和保留初始要求为目标，适用范围限于这套硬件和已测负载。

## 启动推荐配置

先按[安装指南](docs/setup.md)准备驱动、CUDA 13、cuBLAS、GCC 13、CMake 3.30+、Ninja、uv、Python 3.12 和上述权重。在 WSL 的 Ubuntu 终端中执行。第一次构建会拉取锁定的上游源码，配置写入独立目录。

```bash
git clone https://github.com/JarlZhang/Qwen4-35B-A3B-RTX3070.git
cd Qwen4-35B-A3B-RTX3070

# 按实际位置修改模型所在目录
MODEL_DIR="$HOME/models"
MODEL="$MODEL_DIR/Qwen4-35B-A3B-abliterated-UD-Q4_K_XL.basalt"
ROOT="$PWD"
(cd "$MODEL_DIR" && sha256sum -c "$ROOT/configs/model.sha256")
sha256sum -c patches/SHA256SUMS

# 校验通过后构建一次
bash scripts/prepare.sh daily work/daily
JOBS=4 bash scripts/build.sh work/daily
python3 scripts/configure.py "$MODEL" work/local
work/daily/bin/basalt doctor --config "$PWD/work/local/qwen4.json"

# 以后从仓库根目录启动服务只需要这一条
work/daily/bin/basalt serve --config "$PWD/work/local/qwen4.json"
```

只需要本地推理接口时，到这里即可。地址为 `http://127.0.0.1:8080/v1`，模型名为 `qwen4-35b-a3b-500k`。使用 [Codex CLI](docs/codex.md) 时，另开终端回到仓库根目录，检查服务后再进入自己的项目。

```bash
curl --noproxy '*' -fsS http://127.0.0.1:8080/health
export CODEX_HOME="$PWD/work/local/codex"
# 切换到目标项目目录后，先只读检查
codex -s read-only
```

| 任务 | 启动命令 | 引擎上限 | CLI 声明 | 有效窗口 | 自动压缩设置 |
|---|---|---:|---:|---:|---:|
| **日常开发、跨文件修复、严格交接** | `codex` | 524,288 | 500,000 | 475,000 | 450,000 |
| 浏览器测试、反馈与返工 | `codex -p long400` | 491,520 | 475,136 | 451,379 | 420,000 |
| 复现早期小窗口实验 | `codex -p daily` | 294,912 | 266,240 | 252,928 | 220,000 |

以上命令沿用同一个 `CODEX_HOME`。构建时的 `daily` 是含三档的日用引擎。**启动默认 500K 时直接运行 `codex`**，加 `-p daily` 会选到历史小档。切换别名可能重新加载模型，写入任务先阅读[权限说明](SECURITY.md)。

## 为什么默认选 500K

两档都通过代码和浏览器验收。500K 在开发任务上快了 28.9 秒，保留的字段更完整。400K 在 UI 任务上少返工一次，快了 177.5 秒。需要程序直接读取交付结果时，我优先看字段和层级是否正确。

| 同一组长任务 | 400K | 500K |
|---|---:|---:|
| 修复并发与 HTTP 异常 | 19 分 59 秒 | **19 分 30 秒** |
| 编写 UI 自动化并处理 CI 反馈 | **26 分 35 秒** | 29 分 32 秒 |
| 合计 | **46 分 34 秒** | 49 分 02 秒 |
| 自动压缩，开发 / UI | 3 / 4 | 3 / 3 |
| 普通请求解码，开发 / UI（token/s） | 62.7 / 62.8 | 63.1 / 62.2 |
| 开发事实核对 | 104/107 | **107/107** |
| 开发独立回归、最终交接 | 35/35、7/7 | 35/35、7/7 |
| Chromium 正常用例、故障检出 | 6/6、10/10 | 6/6、10/10 |
| UI 事实核对，允许解包 / 只取顶层 | 107/107、56/107 | **107/107、107/107** |

每档各一次开发和一次 UI，每项分 41 批累计输入约 147.7 万材料 token，含约 95 万合成材料 token。为便于对照，四次都固定了种子和初始专家预算。日用保留自动专家缓存，详情见[对照条件](docs/rtx-3070.md)和[逐请求数据](benchmarks/data/requests.csv)。UI 的 400K 回答有 17 批增加了外层编号，解包后事实全部正确。这个样本不足以预测每次交付的快慢。

> [!NOTE]
> 62–63 token/s 是上述长任务中非摘要请求的加权解码速度。它不包含预填充、执行工具和等待测试的时间。单路常规生成目标 126 token/s 尚未达到。1M 容量实验出现了顺序和精确检索错误，所以日用配置保留在 500K。

## 复核本机表现

在仓库根目录用 `python3 benchmarks/report.py` 离线复算 23 条会话、977 轮、1,198 次请求和 87 次自动压缩。服务空闲时可运行[两会话切换](benchmarks/README.md#本机复测两会话切换)，需要完整开发任务可生成[20,400 行合成审计流水](benchmarks/audit.md)。[发布验证记录](docs/validation.md)说明哪些版本已重新构建和测试。

## 源码改了什么

| 改动 | 读代码从这里开始 | 最直接的证据 |
|---|---|---|
| Zen 2 量化内核、Ampere KV 槽位 | [01 · AVX2 与 CUDA](patches/daily/01-zen2-sm86.patch) | 745 槽固定对照，46.72 → 49.59 token/s |
| 会话间逐层交换 KV，回收嵌入表文件页 | [02 · 跨请求缓存](patches/daily/02-session-kv.patch) | 两会话首次读完后的四次切换，164.86 → 5.63 秒 |
| 弹性索引、专家预读、摘要前缀命中 | [03 · 预填充与 Responses](patches/daily/03-prefill-responses.patch) | 早期 400K 项目中，摘要首字 305.9 → 6.0 / 3.7 秒 |
| 跨压缩交接确认、有限摘录和旧快照处理 | [候选 · handoff](patches/experimental/handoff.patch) | 42 轮核查，源码改动使总耗时下降 13.98% |
| 500K 专项内存布局 | [实验 · ampere500](patches/experimental/ampere500.patch) | 首批读入更快，配对开发和 UI 合计慢 9.3%，未采用 |
| 长历史分组读取和页复用 | [实验 · capacity](patches/experimental/capacity.patch) | 接口输入接近 1M，速度和检索质量有代价 |

每行基线和工作负载不同，收益不能相乘。`prepare.sh` 校验上游 [3c7a824](https://github.com/dunkman/Basalt-Ampere/commit/3c7a824a8379f064be0337824e4f35287141f5be) 后应用前三份补丁。三个实验版本各自从日用版派生，详见[构建组合和回退](docs/engine.md)。

`handoff`、`ampere500` 和 `capacity` 都是单独的实验分支。交接优化的[固定 42 轮对照](docs/long-tasks.md)曾节约 15.51% 时间，尚未完成真实开发和 UI 复验。日用引擎没有默认启用这三个分支。

## 复现与参与

- [从 32K 到 500K 的实验记录](docs/history.md) 包含两种社区权重、写作与编程、独立开发、缓存优化、质量检查和失败方案。
- [长任务与自动压缩](docs/long-tasks.md) 说明为何快一次、少一次压缩或多一次命中都不等于整体更好。
- [容量实验](docs/capacity.md) 对照配置上限与实际填充，记录 800K 和 1M 的显存、速度与召回。
- [数据字典与复算方法](benchmarks/README.md) 列出脱敏范围。真实项目的源文件、界面截图、对话正文和原始日志留在本地。
- [参与方式](CONTRIBUTING.md) · [隐私和使用边界](SECURITY.md) · [版本记录](CHANGELOG.md)

## 来源与许可

上游依次为 [Basalt](https://github.com/jesdga95/basalt)、[Basalt-Ada](https://github.com/KurrynDev13/Basalt-Ada) 和 [Basalt-Ampere](https://github.com/dunkman/Basalt-Ampere)。引擎源自上游，本仓库维护面向该硬件组合的增量改动。感谢上游维护者与社区基准贡献者。

模型信息见 [Qwen 官方模型卡](https://huggingface.co/Qwen/Qwen4-35B-A3B)。实测使用 [r3v1 的 Q4 社区包](https://huggingface.co/r3v1/Qwen4-35B-A3B-abliterated-UD-Q4_K_XL-Basalt-Ada)，早期另测 [svpak STQ](https://huggingface.co/svpak/Qwen4-35B-A3B-Uncensored-STQ-12GB-16GB-Basalt)。社区包对拒答行为的描述没有在此单独测量。

本仓库按 [MIT](LICENSE) 发布。另见 [来源说明](NOTICE.md) 与上游 [第三方许可](THIRD_PARTY_LICENSES)。模型权重、CUDA 组件和 Codex CLI 需单独获取，各自遵循原许可。
