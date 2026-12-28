# 引擎源码和版本选择

[安装](setup.md) · [日用配置](../configs/engine.json) · [性能演进](history.md) · [长任务](long-tasks.md)

## 版本树

```text
dunkman/Basalt-Ampere @ 3c7a824a8379f064be0337824e4f35287141f5be
└── 01-zen2-sm86
    └── 02-session-kv
        └── 03-prefill-responses                       daily
            ├── handoff                                交接候选
            ├── ampere500                              500K 布局对照
            └── capacity + capacity-build              大窗口分页实验
```

[准备脚本](../scripts/prepare.sh) 使用带标签的浅克隆，校验实际提交，再依次执行 `git apply --check` 和 `git apply`。在源码树中用 `git diff` 对照上游。容量版还新增 `compact.cu`，应用补丁后它显示为未跟踪文件，可直接查看。不要只将 `git diff` 另存为自制容量补丁，否则会漏掉新文件。

版本选择与配置选择是两件事。下面每一行是一条可以单独运行的路线，不能把几个研究补丁叠到同一个目录。`h400`、`z400`、`v400` 用的是 **400,000 自动压缩设置**。它们沿用 500K 别名，区别于 `-p long400`。

| `prepare.sh` 版本 | `configure.py --profile` | 协议 | 用途 |
|---|---|---|---|
| `daily` | `daily`（默认） | v1 | 正式三档 |
| `daily` | `h400` | v1 | 固定种子和专家预算的 42 轮基线 |
| `handoff` | `z400` | v3 | 同样预算，只换源码 |
| `handoff` | `v400` | v3 | 再限制空闲快照预热为 128 MiB |
| `ampere500` | `ampere500` | v1 | 仅 500K 别名开启专用布局 |
| `capacity` | `800k` | v1 | 884,736 引擎，CLI 设置 815,000 压缩 |
| `capacity` | `1m` | 服务端 | 1,048,576 上限，仅直接接口 |

例如准备最后一版交接实验。先完成[依赖和权重检查](setup.md)，令 `MODEL` 指向权重。所有 8080 端口的版本都应依次单独运行，不要让实验程序影响正在工作的服务。

```bash
bash scripts/prepare.sh handoff work/handoff
JOBS=4 bash scripts/build.sh work/handoff
python3 scripts/configure.py "$MODEL" work/v400 --profile v400
work/handoff/bin/basalt doctor --config "$PWD/work/v400/qwen4.json"
work/handoff/bin/basalt serve --config "$PWD/work/v400/qwen4.json"
```

在另一终端设 `export CODEX_HOME="$PWD/work/v400/codex"` 后直接用 `codex`，不带 `-p`。回退时先让本次实验完成，停止此前台服务。再从原来的 `work/daily` 和 `work/local` 启动，并重新设好 `CODEX_HOME`。代码和配置不会自动替换，旧会话的内存缓存也不会跨进程恢复。

## 01 · 让 CPU 和显卡各做合适的工作

[查看补丁](../patches/daily/01-zen2-sm86.patch) · [早期同机测量](../benchmarks/data/micro.csv)

- `src/kernels/cpu/kq_avx2_kquants.inc` 用 AVX2 同时解开 Q4_K 块头中的八个尺度和八个最小值，保留后续累加次序。块布局有编译期检查。早期 Q5_K 解包重写没有稳定收益，未合入。
- `src/kernels/cpu/native_expert.cpp` 调整单 token 时 Q4_K、Q5_K、Q6_K 的行内核选择。该改动不会减少路由到的专家。
- `src/models/qwen4exp/kernels/kv_stream.cu` 对候选线程使用 warp 投票和位计数。先算 warp 内排位，再累加前面 warp 的总数。环形索引在可证明只越界一次的位置做条件回绕。
- `src/core/ram_table.cpp` 最初提供 `ple_pageable=1`，让 CPU 访问的嵌入表使用可换页内存，减少对锁页预算的竞争。后续 02 加入只读文件映射，日用配置使用值 2。

## 02 · 跨请求恢复

[查看补丁](../patches/daily/02-session-kv.patch) · [两条会话的切换数据](../benchmarks/data/switch.csv) · [本机复测](../benchmarks/README.zh-CN.md#本机复测两会话切换)

单模型单槽依次收到 A、B、A。重新发送会话历史时，A 的共同前缀可能很长。如果恢复 A 时内存同时塞不下 A 和 B 的完整快照，B 下一次回来又需要重读。大部分等待发生在输入阶段。

```mermaid
sequenceDiagram
    participant S as 会话调度
    participant G as 活跃槽 B
    participant M as RAM 中的 A
    S->>S: 校验前缀、位置、形状及逐层峰值
    loop 每层
      G->>S: 先保存这一层的 B
      M->>G: 恢复这一层的 A
      S->>M: 回收完整块，移交已保存的 B
    end
    S->>S: 全部成功后移交检查点和运行状态
```

入口在 `src/program/serve/session_request.cpp`，恢复协调见 `request_restore.cpp`。模型适配层通过 `include/basalt/model/adapter.hpp` 分派到 `src/models/qwen4exp/serve/slots.cpp`。

逐层交换要求独占快照、批量 1、单卡、流式缓存和充足空间等条件。先预验所有层，恢复时回收完整 16 MiB 块。无法使用该路径时回到原有处理，部分层失败时放弃不完整的状态。映射嵌入表可回收约 10.73 GiB 的文件页，后续缺页会重新读盘。

**适用边界**。改写历史、替换系统提示、切换模型、重载进程或改变模板都可能破坏命中。即使应用层认为是同一个任务，引擎仍从 token 内容确认可复用长度。

## 03 · 让摘要请求复用已处理的输入

[查看补丁](../patches/daily/03-prefill-responses.patch) · [同机基准](../benchmarks/data/tuning.csv)

Codex 的常规请求常带有工具定义，压缩请求的工具表可能为空。工具描述位于模板前部，删去它会改变后面的输入前缀。旧配置的一次 389,294 token 摘要请求复用为零，预填充耗时 303.6 秒。

`serve/api/responses.py` 和 `serve/handler_chat.py` 用 `X-Basalt-Compact: v1` 显式启用兼容处理。模型、安装、线程、窗口与上下文编号要匹配，已有输入和指令还要通过摘要值核验。服务最多记八份工具定义，每份最多 64 KiB。命中时只恢复历史输入模板，摘要请求仍无工具执行权。检测到工具事件会终止摘要。元数据不合、输入改变、缺少空间时使用原流程。

其余改动减少长窗口的常驻显存成本。

| 参数 | 实测值 | 工作方式 |
|---|---|---|
| `kv`、`kv-resident` | `int8`、20,480 | 保留显存热槽，完整历史有主存支持。20,480 不是截断长度 |
| `elastic_index` | 1 | 位置表和索引随实际使用量映射，让专家先利用空闲显存 |
| `prefill`、`read_ring` | `auto`、34 | 约束预取深度，按剩余空间选择预填充分块，不需要回退层时省去相应临时矩阵 |
| `warm_by_layer` | 1 | 在层内专家布局通过检查时，按该层偏移和长度预读 |
| `drafter`、`spec` | `mtp`、4 | 保留主模型校验。窗口 4 来自本机重复测量 |
| `pool-workers`、`prefill-cpu-share` | 7、0.6 | 为主线程和系统保留处理能力 |
| RAM / VRAM 预留 | 3,072 / 512 MiB | 为工作缓冲及其他进程留空间。系统负载高时仍可能交换 |
| `prompt-cache`、`checkpoint-pool-mib` | 3、320 | 历史检查点与快照预算分别控制，不能按条数推断显存 |

## 候选 handoff · 处理压缩之后的恢复

[查看补丁](../patches/experimental/handoff.patch) · [逐次压缩](../benchmarks/data/compactions.csv) · [隔离与切换](../benchmarks/data/replay.csv)

v1 已经解决了一类摘要输入重读。这里继续处理 **摘要生成长度** 和 **摘要返回后旧分支的大块复制**。

1. 客户端仍由 Codex 自己决定什么时候压缩。仅对匹配元数据的低努力自动摘要使用简短交接提示和已闭合的空思考段。没有显式温度时使用 0.2。开发任务照常使用 low。
2. v3 可将首轮可见请求、最近更正和短结构化答复与摘要并列。首问约 1,100 字符，修订至多 4 条，单条短答至多 240 字符，短答总计上限 48 条、2,800 字符。序列化超过 6,400 字符则撤回这一段。超大输入、显式输出预算等条件会限制该功能。
3. 成功生成后，服务只为候选交接登记一次性标记和可见摘要的 SHA-256 指纹。下一请求来自同一线程的新窗口、内容吻合且标记有效时，底层才允许省掉退役分支的整份复制。插入其他请求会使确认失效。
4. `src/program/serve/request_restore.cpp` 在交接时比较短检查点和当前上下文。特定分支的候选长度不超过 4,096、活跃历史至少 65,536 时，避免为较小的额外命中换入整份快照。前缀仍需逐 token 检查。
5. `v400` 比 `z400` 多限制一项空闲快照预热。128 MiB 不限制活跃 KV 容量，首次需要保存另一条长会话时仍可能付出额外开销。

`v2-kv` 和 `v2` 是实验中的消融协议。历史版本有迭代，仅改变当前请求头不能恢复旧二进制的所有行为。`v3` 的历史短答可能包含错误或敏感信息，关键词过滤无法提供保密保证。它也依赖特定版本的客户端元数据和提示文本。见[使用边界](../SECURITY.md)。

## 两个独立容量分支

- [ampere500](../patches/experimental/ampere500.patch) 仅在相应开关打开时改变旋转表和索引临时矩阵布局。查询批量起点由 256 改为 128。该方案曾改善前两批材料的预填充，但整项开发和 UI 合计更慢。
- [capacity](../patches/experimental/capacity.patch) 将深历史临时缓存按组装入，附带 [CMake 接入补丁](../patches/experimental/capacity-build.patch)。只在已检查的 Qwen4 布局上实验。请先阅读[容量限制](capacity.md)。

## 检查改动

在准备好的引擎目录执行。测试使用上游已有套件，耗时、跳过项和转换所需内存会随环境变化。

```bash
git diff --check
export PATH="$PWD/.venv/bin:$PATH"
ctest --test-dir build -L cpu --output-on-failure -j 4
.venv/bin/python -m unittest serve.tests.test_{responses,response_generation,qwen4_dialect,qwen4_encoder,reasoning_effort,budget_wrap,thinking_budget,thinking_budget_dialects,protocol_facts,text_prompt}
```

若已合法取得匹配的聊天模板，可在运行 Python 测试前设置 `BASALT_QWEN4_TEMPLATE` 为该文件路径。没有该模板时相关用例可能被跳过。核对实际执行数量和 `SKIP`，切勿把上游全部测试都当作本项目已运行的测试。
