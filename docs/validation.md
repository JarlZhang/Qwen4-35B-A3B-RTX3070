# 发布验证记录

[项目首页](../README.md) · [构建步骤](setup.md) · [补丁组合](engine.md) · [数据字典](../benchmarks/README.zh-CN.md)

## 0.2.0 预编译包

在原来的日用源码树上关闭构建机 CUDA RUNPATH，重新构建相关 CUDA 目标和程序，移除不需要的符号。归档只包含文本服务需要的两个可执行文件、服务资源、配置、启动器、依赖锁和许可材料。未包括模型权重、已安装的 Python 环境或客户端会话。归档包含 174 个文件，大小 63,511,736 字节。

实测时使用空白依赖缓存和独立安装目录。启动器通过校验的 uv wheel 安装 9 项服务依赖与独立的 cuBLAS wheel。测试包和正式归档分别使用本机环回端口 18976 和 18979。正式归档从带空格的新路径启动，模型健康检查返回已加载、上限 524,288，网页 HTTP 200。两次都向文本接口询问 17 加 25，仅收到答案 42，然后退出临时服务。

两次均复用经过 SHA-256 校验的本地权重。远程模型端点核对了固定修订号、响应长度和文件哈希，没有重新下载 35.46 GiB，也没有在预编译包上重跑长任务。检查记录中有 WSL 锁页内存提示和 FFmpeg 缺失提示。实测范围仅为文本。

## 0.1.0 源码归档

2026 年 12 月 28 日，在进行过原实验的同一台机器上重新取回固定上游，分别在四个新目录应用仓库中的补丁。既有的模型服务、项目副本和实验源码保持原样。此次检查回答两个问题。读者能否重建用过的代码，公开表格是否能算出文中的结果。

## 源码、构建与接口

| 版本 | 这次实际完成的验证 | 还缺少的验证 |
|---|---|---|
| `daily` | 固定上游应用 3 份补丁，改动 19 个文件。完成 Release 构建，`serve --help` 可执行，`doctor` 通过。CPU 标签的 194 项 CTest 全部通过，选取的 Python 测试 233 项全部通过 | 没有在新二进制上重新跑完整 GPU 数值回归、长任务或 UI |
| `handoff` | 应用补丁后逐文件比对本机最后一版候选源码。相同的 233 项 Python 测试全部通过 | 这次没有重编候选版。历史 42 轮实验仍需真实开发与 UI 复验 |
| `ampere500` | 补丁应用通过，专项改动与实验时留存的三个文件相同 | 没有重新编译或重跑旧实验 |
| `capacity` | 对照实验源码，另加一行 CMake 源文件登记。重新构建 `basalt`、`basalt-device`、`basalt-bench`，800K 和 1M 两个配置均通过 `doctor` | 未在本次构建上重新填充长上下文。1M 仅有历史直接接口测量 |

上游锁定为 [3c7a824](https://github.com/dunkman/Basalt-Ampere/commit/3c7a824a8379f064be0337824e4f35287141f5be)。日用补丁应用后，Git 2.43.0 的 `git diff` 输出与当时日用源码的差异文件逐字节一致。以下命令在本机给出 `f407e6eb183c546443277bd628ca9b0aefce0bd7491de9b933dd3aea4f0b76d5`。Git 版本、差异算法、换行符和对象 ID 缩写长度会影响文本哈希，跨环境先校验仓库内的补丁本身。

```bash
sha256sum -c patches/SHA256SUMS
git -C work/daily rev-parse HEAD
git -C work/daily diff --check
git -C work/daily diff --no-color --no-ext-diff --abbrev=7 | sha256sum
```

日用版使用[构建脚本](../scripts/build.sh)的 Release、SM 86 和 `qwen4exp` 设置，构建时有未使用变量、函数和参数警告。容量版使用相同配置，只构建表中的三个目标。若只需检查容量版的链接，可在已配置的引擎源码树执行以下命令。

```bash
cmake --build build --parallel 4 --target basalt basalt-device basalt-bench
```

接口回归使用[源码导读末尾的命令](engine.md#检查改动)，包括 Responses、工具、思考预算和模板编码。运行时指定了匹配的 `BASALT_QWEN4_TEMPLATE`，文件 SHA-256 为 `50383841da44f207c2963a785171af043576cd160e905140878537cf72dd4e78`。这些是上游的接口测试，没有请求真实模型生成答案。`doctor` 检查驱动、库、解释器、文件与端口等前置条件，无法代替显存分配和实际推理。

## 权重和 CLI

- 重新读取了本机约 35.46 GiB 的 Q4 文件，`sha256sum -c` 与 [model.sha256](../configs/model.sha256) 一致。仓库不包含该文件。
- 由[配置脚本](../scripts/configure.py)生成七种服务配置。将主机相关的文件路径单独处理后，核对模型别名、上下文、预热、专家预算和端口等设置。
- [引擎模板](../configs/engine.json)与本机日用服务的 JSON 文件逐字节一致。默认生成后，三个模型条目都指向同一份权重。复核了客户端的默认模型名、努力程度、上下文、压缩设置和协议。
- 用 Codex CLI 0.180.0 读取六套带客户端的模型目录，并检查了日用配置的 `long400` 和 `daily` 旧档。`1m` 只生成服务端配置。检查没有执行项目任务。

## 数据与测量工具

[离线复算](../benchmarks/report.py)核对最后一轮的 23 次会话、977 轮、1,198 次请求、87 次自动压缩，以及输入、复用、输出、耗时和评分关系。合成审计的八批输入与历史文件逐字节相同。公开的 [KV 切换脚本](../benchmarks/kv_switch.py)另外使用本机模拟接口检查 A/B 交替、历史追加、汇总和答错时退出的行为。它没有参与历史数字的生成，也没有在此次整理中调用真实模型。

```bash
# 项目根目录
ROOT="$PWD"
sha256sum -c benchmarks/SHA256SUMS
python3 benchmarks/report.py
python3 benchmarks/generate_audit.py work/verify-audit
(cd work/verify-audit && sha256sum -c "$ROOT/benchmarks/audit.sha256")
```

原始代码、对话和浏览器记录含私有资料，未随仓库提供。外部复核可以检查汇总关系、构建源码和运行公开实验。真实项目的独立重跑需要自行准备可分发的项目和验收用例。
