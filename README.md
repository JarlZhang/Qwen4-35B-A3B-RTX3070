# Qwen4-35B on 8GB

**用一张 RTX 3070 8 GB 和 64 GB 系统内存，在 WSL2 上跑本地 Qwen4-35B-A3B，接入 Codex CLI，测量从第一次读代码到多次压缩后交付的全过程。**

[安装与构建](docs/setup.md) · [Codex 接入](docs/codex.md) · [源码导读](docs/engine.md) · [历次实验](docs/history.md) · [长任务评测](docs/long-tasks.md) · [800K 与 1M](docs/capacity.md) · [数据与复算](benchmarks/README.md)

8 GB 是显存。模型文件约 36 GiB，依赖 CPU、系统内存和 SSD 共同工作。以下结果来自一台 Ryzen 7 3800X 主机，Ubuntu 24.04 运行在 WSL2 中，内存上限 44 GB。服务为本机文本推理，单并发。

这是基于 [Basalt-Ampere v0.11.0-ampere.2](https://github.com/dunkman/Basalt-Ampere/releases/tag/v0.11.0-ampere.2) 的社区补丁集。它包含实际使用的 C++、CUDA、Python 改动、固定上游版本的构建脚本、引擎和 Codex 配置、可复算的测量数据，以及能独立生成的合成任务。权重由模型发布者提供，项目没有训练或发布新的模型。

## 先看实际交付

日常以 **500K** 启动。如果工作集中在浏览器用例编写、失败反馈和返工，可以试 **400K**。两档在本机都能完成跨多次自动压缩的工作。单从 token/s 很难判断哪档会先交付。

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

每档各一次开发和一次 UI。每项分 41 批累计输入约 147.7 万材料 token，含项目源码、变更、浏览器记录和约 95 万 token 的合成材料。400K 多压缩一次，少返工一次，合计少用 148.6 秒。500K 在这组交接中保留了更多原始字段。详情见[分层评分和失败样本](docs/long-tasks.md)及[逐请求数据](benchmarks/data/requests.csv)。

> [!IMPORTANT]
> 126 token/s 的单路常规生成目标没有达到。1M 实验最高实际输入 1,047,255 token，出现了顺序和精确检索错误。日用版默认 500K，自动压缩设置为 450,000。请勿把累计输入、实际单轮输入和配置上限混用。

## 离线复算

无需显卡或模型即可复算。使用 Python 3.12 和 Git，在 Linux 终端执行。

```bash
git clone https://github.com/JarlZhang/qwen4-35b-8gb.git
cd qwen4-35b-8gb
sha256sum -c patches/SHA256SUMS
python3 benchmarks/report.py
```

脚本会核对最后一轮研究的 **23 条会话、977 轮、1,198 次请求、87 次自动压缩**，列出七档阈值、真实项目用时、候选版本、早期基准和容量上限。要复现早期公开任务，可按[十轮网关审计](benchmarks/audit.md)生成与原实验逐字节一致的 20,400 行合成数据。

如果已经运行本地服务，可用[两会话交替测试](benchmarks/README.md#本机复测两会话切换)测自己的缓存命中和切换时间。首次整理时做过的编译、接口回归和数据校验见[发布验证记录](docs/validation.md)。

## 运行日用版

以下命令假设已准备好驱动、CUDA 13、cuBLAS、GCC 13、CMake 3.30+、Ninja、uv 和 Python 3.12。首次安装 WSL、获取权重、校验文件、排查库路径，请按[完整安装指南](docs/setup.md)进行。源码和模型建议放在 WSL 的 Linux 文件系统内。

```bash
# 在仓库根目录执行。新目录才会被使用。
bash scripts/prepare.sh daily work/daily
JOBS=4 bash scripts/build.sh work/daily

# 先从下方模型卡取得文件。下面的路径可替换为自己的文件位置。
MODEL="$HOME/models/Qwen4-35B-A3B-abliterated-UD-Q4_K_XL.basalt"
python3 scripts/configure.py "$MODEL" work/local
work/daily/bin/basalt doctor --config "$PWD/work/local/qwen4.json"
work/daily/bin/basalt serve --config "$PWD/work/local/qwen4.json"
```

另开终端，在仓库根目录执行。第一条命令检查服务是否就绪，最后一条在目标项目目录运行。示例只允许读取，写入开发任务请先阅读[沙箱和权限说明](docs/codex.md)。

```bash
curl --noproxy '*' -fsS http://127.0.0.1:8080/health
export CODEX_HOME="$PWD/work/local/codex"
# 进入目标项目后启动，实测 CLI 版本为 0.180.0
codex -s read-only
```

| 启动命令 | 引擎上限 | CLI 声明 | 有效窗口 | 自动压缩设置 |
|---|---:|---:|---:|---:|
| `codex` | 524,288 | 500,000 | 475,000 | 450,000 |
| `codex -p long400` | 491,520 | 475,136 | 451,379 | 420,000 |
| `codex -p daily` | 294,912 | 266,240 | 252,928 | 220,000 |

`daily` 是早期小窗口的兼容档名。构建命令中的 `daily` 指日用引擎，支持表中全部三档。切换别名可能重新加载模型。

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

## 哪项改动最值得继续验证

![42 轮固定核查总时间、摘要时间与系统换出量](docs/assets/handoff.svg)

在同样的材料、种子、专家预算和 400,000 压缩阈值下，源码优化加 128 MiB 空闲快照预热上限，把总时间从 967.492 秒降至 817.393 秒，下降 **15.51%**。三组仍有交接错误。候选还没有完成真实项目开发和 UI 复验，默认构建不会带上它。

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
