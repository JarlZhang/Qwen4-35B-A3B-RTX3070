# 使用本地 Qwen4 运行 Codex CLI

[安装与构建](setup.md) · [配置模板](../configs/provider.toml) · [实际评测](long-tasks.md)

## 先分清三个组件

```mermaid
flowchart LR
    A["项目目录里的 Codex CLI"] -->|"Responses · HTTP 回环"| B["Basalt Python 服务"]
    B -->|"模板、前缀与采样"| C["C++ / CUDA 引擎"]
    C --> D["RTX 3070 · 热专家与 KV"]
    C --> E["系统内存 · 专家、嵌入表与 KV"]
    A -->|"沙箱内按授权执行"| F["读取、修改、构建、测试"]
```

Codex CLI 负责组织对话、选择工具、在沙箱内执行并决定何时发起压缩。Basalt 提供本机 Responses 接口，处理模板、模型推理和缓存。模型的工具调用、指令遵循和摘要质量决定任务能否继续。配置一个大窗口本身不能保证这些能力。

## 1. 使用 Ubuntu 原生 CLI

实测 `codex-cli 0.180.0`，架构为 Linux x86_64。在 Ubuntu 里检查路径，避免误用挂载的 Windows 入口。使用已有 CLI 时先记下版本。若已有 Linux 版 Node 和 npm，可以独立安装历史版本，避免改变全局设置。

```bash
npm install --prefix "$HOME/.local/qwen-cli" @openai/codex@0.180.0
export PATH="$HOME/.local/qwen-cli/node_modules/.bin:$PATH"
command -v codex
codex --version
```

参考 [CLI 对应版本](https://github.com/openai/codex/releases/tag/rust-v0.180.0) 与 [Codex 配置参考](https://developers.openai.com/codex/config-reference/)。后续 CLI 可能调整目录结构、请求元数据和压缩提示。若只更换客户端，先检查历史前缀能否命中。

## 2. 隔离配置

完成 [安装指南](setup.md) 后，从这个仓库的根目录执行。`CODEX_HOME` 仅对这个 shell 和它启动的进程生效。这里不复制现有的登录文件、会话或 MCP 配置。

```bash
export CODEX_HOME="$PWD/work/local/codex"
codex debug models
codex -p long400 debug prompt-input "检查备用窗口"
codex -p daily debug prompt-input "检查小窗口"
```

第一条调试命令应列出 `qwen4-35b-a3b-500k`。后两条仅渲染输入以验证配置解析，不能替代实际会话。调试信息可能含工作目录和项目指令，不要原样公开。

| 文件 | 作用 |
|---|---|
| `config.toml`、`models.json` | 日用默认 500K，声明 500,000，自动压缩设置 450,000 |
| `long400.config.toml`、`long400.models.json` | 旧长档，声明 475,136，自动压缩设置 420,000 |
| `daily.config.toml`、`daily.models.json` | 历史小档，声明 266,240，自动压缩设置 220,000 |
| 上一级的 `qwen4.json` | 三个模型别名，权重文件相同，每次服务一个生成请求 |

[provider.toml](../configs/provider.toml) 使用 `wire_api = "responses"`、`base_url = "http://127.0.0.1:8080/v1"`，关闭 WebSocket，发送 `X-Basalt-Compact: v1`。本地服务不要求 OpenAI 登录。若 CLI 意外要求云端登录，先检查当前终端的 `CODEX_HOME`、实际读取的配置和可执行文件版本。

## 3. 从只读任务开始

在同一终端切换到准备好的项目目录。先选有版本历史的副本，确定当前分支和初始差异。

```bash
git status --short
codex -s read-only "请只读检查仓库，指出构建入口、测试入口和一个有证据的边界问题，给出文件位置。"
```

确认模型确实调用读文件工具，给出的路径和函数名可定位。评估写入时先使用独立副本，再用 `codex` 启动。模板默认 `workspace-write`、`on-request`，关闭内置网络搜索和子代理。编辑后由独立终端检查 `git diff` 和项目自有测试。业务仓库的权限、构建脚本、网络和凭据仍需独立管理。

| 目的 | 命令 |
|---|---|
| 开发、编写测试 | `codex` |
| UI 密集任务对照 | `codex -p long400` |
| 旧小窗口基线 | `codex -p daily` |
| 在本地会话目录恢复对话 | `codex resume` |
| 单次只读评估 | `codex exec -s read-only "找出入口文件并列出可验证的依据"` |

恢复对话依赖会话记录。复用 GPU 和 RAM 里的 KV 还要求服务进程、模型和输入前缀符合条件。两者可以分开成功或失败。服务设置空闲 900 秒尝试休眠、1,800 秒卸载，切档与重载可能增加首字等待。

## 4. 如何读上下文数字

以日用 500K 为例，服务端上限 524,288，模型目录声明 500,000，有效比例 95%，会话报告 475,000。压缩配置 450,000，预留空间留给模板、工具返回和新生成。CLI 会结合预期用量提前触发，摘要请求长度不一定恰好等于该数字。

```text
单次输入 = 可复用前缀 + 新读 token
单次总占用还包括输出、推理与模板等开销
累计请求输入 = 各次请求的输入相加，重复历史会多次计入
```

用工具只取需要看的文件段落，比较改动时先让工具生成差异。把不可丢失的原始约束、修订和验收标准放入经过批准的交接文件。压缩后抽查最早的要求和最新的修订，尤其是数字、否定词、布尔值、空值和数组层级。明确要求不能落盘的内容不要交给会保留会话的客户端。

## 5. 一次小规模验收

1. **工具**。在副本中给出可验证的只读问题。检查工具日志与实际路径，区分猜测和执行。
2. **编程**。给出一个边界失败例，允许模型修改指定文件。检查失败能复现，独立运行测试，核对改动范围。
3. **多轮**。首轮给出编号和三项要求，中途只改其中一项。保持同一会话，触发真实压缩后只说“按最初约定交付”。分开检查原值、更新值和输出格式。
4. **端到端耗时**。记录每轮墙钟时间，另记摘要生成量、后续首字时间和反馈轮次。只测几十个 token 的回答容易受固定开销和推测命中影响。

完整的合成开发规格和可校验数据在[网关审计](../benchmarks/audit.md)。若接口对不上，先检查 `/health` 的模型名，再检查 `/v1/models`，最后查客户端请求中的模型别名和压缩协议。只对照吞吐图无法识别模板错位。
