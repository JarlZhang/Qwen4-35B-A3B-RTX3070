<div align="center">

# Qwen4-35B-A3B · RTX 3070 8 GB

**500K local coding on a Ryzen 7 3800X with 64 GB of DDR4**

[![Release](https://img.shields.io/badge/release-v0.2.0-176457)](https://github.com/JarlZhang/Qwen4-35B-A3B-RTX3070/releases/tag/v0.2.0)
![GPU](https://img.shields.io/badge/CUDA_13-SM_86-405481)
![Host](https://img.shields.io/badge/Ubuntu_24.04-WSL2-963d23)
[![Original work](https://img.shields.io/badge/original_work-0BSD-445063)](LICENSE)

**English** · [简体中文](README.zh-CN.md) · [Deployment guide](docs/deployment.md) · [Data](benchmarks/README.md) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md)

</div>

Can a 2020-era 8 GB GPU and an older eight-core CPU finish a software task after several context compactions? On this machine, **yes**. In the 500K pair, ordinary requests decoded at **63.1 tok/s for development** and **62.2 tok/s for browser test authoring**. Both tasks retained all 107 scored facts after three compactions apiece. The 400K pair finished **148.6 seconds sooner** overall, with more output-format errors.

This repository publishes the C++ / CUDA and Python changes, an SM 86 Linux build, the exact engine and Codex CLI settings, and sanitized per-request results. The model is an existing community Q4 pack. All measurements below come from one host. Each comparison states its workload because reading a prompt, generating code and replaying a known sequence have different costs.

| Question | Measured answer |
|---|---|
| How much fits? | 500,000 declared / 475,000 effective for daily coding. 808,322 actual input in a Codex development run. 1,047,255 at the direct API, with recall errors. |
| What changed in the engine? | 46.72 → 49.59 tok/s in a fixed 745-slot comparison. Four warm A/B session switches fell from 164.86 s to 5.63 s. |
| How fast is cold input? | 280,878 fresh tokens at 2,684.7 tok/s. A separate 400,025-token fill reached 2,434.7 tok/s. |
| What passed? | Both long-task tiers passed 35/35 development checks and 6/6 normal browser runs, and detected 10/10 injected UI faults. |
| Where is the evidence? | 21 CSV tables. The final series contains 23 sessions, 977 turns, 1,198 requests and 87 automatic compactions across different tasks. |

## Test platform

| Component | Measured setup |
|---|---|
| GPU | GeForce RTX 3070 · 8,192 MiB · Ampere SM 8.6 · 220 W · driver 581.57 |
| CPU | AMD Ryzen 7 3800X · Zen 2 · 8C/16T · AVX2 |
| RAM | 64 GB DDR4-3200 · one measured host read 37.9 GB/s |
| PCIe | 4.0 ×16 · host to device 26.4 GB/s |
| OS | Windows · WSL2 · Ubuntu 24.04 x86-64 · SSD-backed Linux filesystem |
| WSL | 44 GB limit, 8 GB swap. Windows and desktop applications share the machine. |
| Build | GCC 13.3 · nvcc 13.0.88 · cuBLAS 13.0.2.14 · Python 3.12 · CMake 3.31.10 · Ninja 1.13.2 |
| Engine | [Basalt-Ampere v0.11.0-ampere.2](https://github.com/dunkman/Basalt-Ampere/commit/3c7a824a8379f064be0337824e4f35287141f5be) + [daily patches](patches/daily) · `qwen4exp` · `sm_86` · `-mtune=znver2` |
| Weights | [Qwen4-35B-A3B](https://huggingface.co/Qwen/Qwen4-35B-A3B) · [r3v1 abliterated UD-Q4_K_XL](https://huggingface.co/r3v1/Qwen4-35B-A3B-abliterated-UD-Q4_K_XL-Basalt-Ada) · 35.46 GiB · [SHA-256](configs/model.sha256) |
| Client | Codex CLI 0.180.0 · Responses API · text only, one active generation |

The 35.46 GiB pack exceeds VRAM. Hot experts and part of KV stay on the GPU. CPU workers compute a share of streamed experts, RAM backs longer histories, and a read-only embedding mapping lets the OS reclaim file pages. Whole-card readings include the desktop. The results do not establish identical performance on other 8 GB cards.

## Recommended settings and what they control

For mixed development and strict handoffs, keep **500K**. For repeated Playwright feedback, **400K** is worth testing. Both use the same [engine configuration](configs/engine.json), [provider](configs/provider.toml) and [model catalog template](configs/catalog.json).

| Parameter | Daily value | Purpose |
|---|---|---|
| `gpu` / `max-running` | `0` / `1` | One active stream on one GPU |
| `pool-workers` | `7` | Leaves scheduling capacity for the host loop |
| `prefill` / `prefill-cpu-share` | `auto` / `0.6` | Adaptive chunks, CPU share of streamed prompt experts |
| `kv` / `kv-resident` | `int8` / `20480` | GPU cells per relevant attention layer. Longer histories stream from RAM. |
| `vram-reserve-mib` / `ram-reserve-mib` | `512` / `3072` | Working room for GPU buffers and host allocations |
| `expert-cache` / `seed` | automatic / unset | Adapt to available VRAM. Matched trials fixed both, as noted below. |
| `ple-io` / `ple_pageable` | `ram` / `2` | File-backed read-only embedding table |
| `read_ring` / `elastic_index` / `warm_by_layer` | `34` / `1` / `1` | Bounded prefetch, elastic index and layer-aware warming |
| `drafter` / `spec` | `mtp` / `4` | Speculative window with target verification |
| `prompt-cache` / `checkpoint-pool-mib` | `3` / `320` | Per-conversation checkpoints and shared pool budget |
| `conversation-cache-mib` | `0` | No extra ordinary parking budget. Active prefixes and idle slots follow separate rules. |
| `idle-sleep` / `idle-unload` | `900` / `1800` s | Idle sleep and unload thresholds |
| `reasoning-effort` / `model_reasoning_effort` | `low` / `low` | Server and CLI defaults for the project tasks |
| `X-Basalt-Compact` / `supports_websockets` | `v1` / `false` | Reuse compatible tool prefixes on summary requests over HTTP |
| `stream_idle_timeout_ms` / request and stream retries | `600000` / `2` / `2` | Allow long input processing |

| Tier | Engine max | CLI declaration | Effective (95%) | Compaction setting |
|---|---:|---:|---:|---:|
| **500K** | 524,288 | 500,000 | 475,000 | 450,000 |
| 400K | 491,520 | 475,136 | 451,379 | 420,000 |
| Legacy small | 294,912 | 266,240 | 252,928 | 220,000 |
| 800K experiment | 884,736 | 868,352 | 824,934 | 815,000 |
| 1M experiment | 1,048,576 | Direct API | — | — |

Tier names are shorthand. The CLI may compact early to leave room for tools and output. A **400,000 compaction threshold** on the 500K model alias is a separate experiment from the **400K tier**.

## What changed in the source

| Patch | Change | Comparison on this host |
|---|---|---|
| [01 · Zen 2 / SM 86](patches/daily/01-zen2-sm86.patch) | AVX2 Q4_K unpacking, single-token expert kernels, warp votes for KV slot selection | 745 slots fixed, ABBA. 46.72 → 49.59 tok/s (+6.1%). |
| [02 · Session KV](patches/daily/02-session-kv.patch) | Swap one layer at a time, reclaim complete 16 MiB blocks, map embedding pages read-only | Warm A/B switches, 48.36% → 99.98% prefix reuse. Cold reads cost more. |
| [03 · Prefill / Responses](patches/daily/03-prefill-responses.patch) | Map indexes as needed, prefetch by layer, reuse compatible tool definitions during compaction | Summary time to first token, 305.9 → 6.0 / 3.7 s. Writing the summary still took 46–48 s. |
| [handoff](patches/experimental/handoff.patch) | One-use resume check, bounded visible excerpts, skip retired KV copies on a verified match | 42 fixed turns took 13.98% less time. Experimental. |
| [ampere500](patches/experimental/ampere500.patch) | Alternative 500K prefill layout | Faster first reads, 9.3% longer for paired tasks. Rejected. |
| [capacity](patches/experimental/capacity.patch) | Group deep history and stage selected KV pages in batches of up to 64 queries | Approx. 1,056 → 265 MiB per-layer history scratch at 1M. Experimental. |

Only 01–03 ship in the daily binary. The other three are independent research variants. Each row has its own baseline. Multiplying the gains would be misleading.

## Prefill, decode and precision

### Quantization and short requests

| Pack · one pass | Chat | Structured | Prose | 16K prefill |
|---|---:|---:|---:|---:|
| UD-Q4_K_XL · 35.46 GiB | 72.9 | 89.6 | 80.5 | 2,876.2 |
| [STQ 2.50](https://huggingface.co/svpak/Qwen4-35B-A3B-Uncensored-STQ-12GB-16GB-Basalt) · 24.68 GiB | 71.7 | 96.0 | 64.5 | 2,565.9 |

Rates in tok/s. Both used INT8 KV, MTP 8 and seed 1. Q4 used 7 workers, STQ 12, and a download ran during STQ. This comparison cannot isolate quantization effects. [CSV](benchmarks/data/micro.csv)

| Q4 short requests | Technical writing | Python | Fiction | Weighted decode | Including waits |
|---|---:|---:|---:|---:|---:|
| 32K | 69.20 | 72.05 | 75.27 | 72.09 | 64.7 |
| 294,912 | 66.60 | 73.67 | 69.11 | 69.67 | 63.9 |

Each cell in the three task columns covers 3 × 400 output tokens. Thinking off, temperature 0.7, seeds 451–453, cold prefixes. Memory layout changed between deployments. The separate 280,878-token cold log read took **104.7 s to first token** and found all three anomalies. [CSV](benchmarks/data/early.csv)

### Speculative window sweep

| 491,520 engine limit | Chat | JSON | Prose | Weighted decode | Prefill |
|---|---:|---:|---:|---:|---:|
| Before tuning · MTP 8 | 57.44 | 67.70 | 64.70 | 65.86 | 1,527 |
| MTP 8 | 65.18 | 81.08 | 73.59 | 77.83 | 3,069 |
| MTP 6 | 66.69 | 81.68 | 72.01 | 78.30 | 3,197 |
| MTP 4 | **68.03** | 85.08 | 75.74 | 81.49 | 3,249 |
| **MTP 4 + layer prefetch** | 66.50 | **88.86** | **77.98** | **84.18** | **3,286** |

Two passes per row, 33,323 fresh input tokens per prefill. JSON accounted for roughly three quarters of generated tokens. Layer prefetch improved the mix but slightly reduced chat speed. We did **not** achieve 126 tok/s on ordinary generation. A 136.97 tok/s CPU scheduling trial emitted token ID 0 for all 1,200 positions and was discarded. [CSV](benchmarks/data/tuning.csv)

**Numerical checks.** The fixed-slot comparison produced identical FP32 log probabilities at all 63,569,920 values checked across 256 positions. With dynamic scheduling, 8,093 of 8,448 top choices matched across versions. Top-1 hits moved from 6,713 to 6,717. Relative perplexity changed by −0.238% (95% paired bootstrap interval −0.625% to +0.143%, 20,000 resamples). The interval crosses zero. General losslessness is unproven. [CSV](benchmarks/data/loss.csv)

## KV reuse and the cost of compaction

![Six requests across two sessions. Higher cold read cost and faster warm switches.](docs/assets/kv-switch.svg)

| Two sessions, 180,414 and 192,564 initial tokens | Before | After |
|---|---:|---:|
| First two reads | 168.29 s | 202.82 s |
| Next four switches | 164.86 s | **5.63 s** |
| Prefix reuse on switches | 48.36% | **99.98%** |
| All six requests | 333.15 s | **208.45 s** |

Only the six comparable calls are counted. Twelve extra post-change switches remain in the CSV. On a separate 389,294-token summary, the old service reused no prefix. Two optimized runs read only 651 and 119 new tokens. [CSV](benchmarks/data/switch.csv)

### Ten-turn development audit

| Stage | Elapsed | Compactions | Input reuse | Prefill | Generated |
|---|---:|---:|---:|---:|---:|
| Original small | 91:25 | 3 | 4.49% | 4,203.8 s | 68,669 |
| Small + KV exchange | 18:59 | 3 | 76.44% | 657.9 s | 24,833 |
| Tuned small | 16:50 | 3 | 88.62% | 290.3 s | 42,433 |
| Original 400K | 24:23 | 1 | 82.67% | 842.2 s | 31,275 |
| Tuned 400K A | 11:43 | 1 | 89.42% | 281.9 s | 20,894 |
| Tuned 400K B | 18:56 | 1 | 94.50% | 306.8 s | 45,779 |

The first two completed runs both passed 42/42 checks. Median time to first token dropped from 60.8 s to 2.6 s, while decode barely changed (61.68 → 61.34 tok/s). The faster run also made 48 requests instead of 68 and generated 43,836 fewer tokens. Including an aborted 34:50 attempt raises the retry cost to 53:49. Only the fixed A/B comparison above controls the request sequence.

Synthetic fixture: 20,400 lines, 20,384 unique valid records, 8 invalid, 8 duplicates, 155 errors, 360 slow requests, 514 distinct alerts and 714 ms p95. [CSV](benchmarks/data/audit.csv)

## Development, writing and real browser tests

### Early capability checks

| Task | Elapsed | Independent result |
|---|---:|---|
| CSV aggregation | 70 s | 10/10 including rounding, duplicate orders and quoted fields |
| Interval merge fix | 49 s | 9/9 fixed and 500/500 randomized, after correcting its own patch |
| Merchant email / meeting minutes | 16 / 14 s | Correct action items and separation of proposed and confirmed decisions |
| Constrained fiction | 48 s | Length and ending correct, one unexplained continuity change |
| Long task, one compaction | 304 s | 229,371 before → 4,170 after. Continued using tools and passed checks. |
| Eight-turn handoff | 241.3 s | 229,489 → 45,788. Recovered revisions but repeated a simulated confidential field. |

A seven-turn stress run with a 65,536 threshold compacted three times. It kept old and revised commitments but invented one impact statement. Writing checks were qualitative. We did not test refusal rates.

<details>
<summary><strong>28 coding runs, 7 tasks × 2 tiers × 2 orders</strong></summary>

| Elapsed (s) | Small A | 400K A | Small B | 400K B |
|---|---:|---:|---:|---:|
| Concurrency and cleanup | 109.255 | 111.430 | 124.773 | 205.450 |
| HTTP failures | 206.818 | 46.513 | 61.877 | 48.155 |
| Resume preflight | 200.674 | 231.540 | 136.304 | 163.301 |
| Java build diagnosis | 75.556 | 85.308 | 41.318 | 182.764 |
| Stable deduplication | 60.917 | 21.861 | 80.494 | 57.539 |
| Reproduce regression | 186.005 | 78.732 | 220.263 | 170.258 |
| Set difference | 41.226 | 51.584 | 79.002 | 119.847 |

Both passed 14/14. The small tier won eight pairs but took 27:04 in total against 26:14 for 400K. Peak input was only 33,384 tokens. No compactions occurred. [CSV](benchmarks/data/coding.csv)

</details>

### Nine-stage UI authoring with browser feedback

| Series | Write + retry | Diagnosis + handoff | Total | Compactions | First pass | Faults caught | Replay |
|---|---:|---:|---:|---:|---:|---:|---:|
| Small A | 26:34 | 04:53 | 31:27 | 4 | 7/9 | 26/26 | 16/16 |
| 400K A | 16:52 | 03:27 | 20:19 | 1 | 3/9 | 26/26 | 14/16 |
| Small B | 24:03 | 02:43 | 26:46 | 3 | 7/9 | 25/26 | 16/16 |
| 400K B | 14:16 | 03:20 | 17:36 | 1 | 7/9 | 26/26 | 16/16 |

The 400K pair used 34.9% less time and generated 48.6% fewer tokens. About 185 s of the 1,218 s saved came from summary generation. The shorter UI-only runs took 1,253.751 s on small and 720.697 / 658.507 s on 400K. Those are separate trials. [UI](benchmarks/data/ui.csv) · [With handoff](benchmarks/data/ui-long.csv)

### Near the first compaction boundary

| Version | Development | UI | Total | Compactions, dev / UI |
|---|---:|---:|---:|---:|
| 400K | 356.225 s | 749.495 s | 1,105.720 s | 1 / 1 |
| 500K | 303.411 s | 1,135.353 s | 1,438.764 s | 0 / 1 |
| ampere500 | 356.700 s | 1,216.384 s | 1,573.084 s | 0 / 1 |

All three passed 35 code checks, 6 clean UI runs and 10 injected faults. Avoiding one compaction saved 52.8 s in the 500K development run. UI rework erased that lead. At 409,592 tokens the experimental layout raised active slots from 840 to 889, yet paired work took 134.3 s longer than 500K. Across 18 fixed calls per group, the change was 6.4% slower after a long task and 3.6% faster after reloading. All 72 responses passed. [Paired tasks](benchmarks/data/first500.csv) · [Fixed calls](benchmarks/data/fixed500.csv)

## 400K vs 500K across repeated compactions

Each task received **41 batches totaling 1,476,957 material tokens**. Of these, 525,193 came from code, changes and browser evidence. The other 951,764 were primarily synthetic logs and checks. These are cumulative materials. No single request held the entire set. Each tier ran once per task with seed 20261228, initial expert setting 1132 and protocol v1.

| Metric | Dev 400K | Dev 500K | UI 400K | UI 500K |
|---|---:|---:|---:|---:|
| Elapsed incl. feedback (s) | 1,199.007 | **1,170.127** | **1,594.541** | 1,772.005 |
| Turns / requests | 44 / 64 | 44 / 65 | 45 / 89 | 46 / 102 |
| Peak input | 442,880 | 448,815 | 425,343 | 444,165 |
| New input | 1,614,657 | 1,651,809 | 1,692,263 | 1,663,839 |
| Input reused | 90.10% | 89.41% | 91.12% | 93.13% |
| Generated tokens | 31,383 | 30,035 | 52,089 | 61,307 |
| Non-summary decode (tok/s) | 62.7 | **63.1** | **62.8** | 62.2 |
| Prefill (s) | 662.9 | 658.1 | 714.7 | 721.4 |
| Compactions / summary time (s) | 3 / 96.58 | 3 / 124.68 | 4 / 133.83 | 3 / 96.82 |
| Sum of first-token waits after compaction (s) | 130.7 | 110.3 | 169.9 | 133.3 |
| Peak card VRAM (MiB) | 7,395 | 7,402 | 7,393 | 7,394 |
| Min available WSL RAM (GiB) | 5.57 | 9.40 | 5.93 | 9.61 |
| Peak swap use (GiB) | 5.92 | 4.47 | 7.16 | 6.21 |
| Peak GPU °C / average W | 58 / 157.8 | 58 / 163.8 | 57 / 151.3 | 57 / 148.7 |
| Recorded OOMs | 0 | 0 | 0 | 0 |
| Facts, normalized | 104/107 | **107/107** | 107/107 | 107/107 |
| Facts, top-level only | 104/107 | **107/107** | 56/107 | **107/107** |
| Code tests / handoff | 35/35 · 7/7 | 35/35 · 7/7 | — | — |
| Browser passes / faults caught | — | — | 6/6 · 10/10 | 6/6 · 10/10 |

**Development.** Restore correct concurrency cleanup and HTTP error handling. The unmodified control failed 9 checks. One 400K response dropped three fields in the same log record. Both final code changes passed independent TypeScript and regression checks.

**Browser automation.** Write Playwright tests for skipped upload chunks, retry after a 503 and an HTTP 200 business error. Real Chromium ran against local fixtures at normal speed and with 65 ms delay. The 400K session needed one retry and 500K needed two. In 17 batches, 400K wrapped otherwise correct fields under a record ID. The prompt did not explicitly forbid this, so we show both scoring rules.

**Combined.** 400K took 46:34 with seven compactions. 500K took 49:02 with six. Separate trials can reverse the order. One fewer summary did not outweigh the extra browser iteration.

[Runs](benchmarks/data/runs.csv) · [Turns](benchmarks/data/turns.csv) · [Requests](benchmarks/data/requests.csv) · [Compactions](benchmarks/data/compactions.csv) · [Quality](benchmarks/data/quality.csv) · [Retention](benchmarks/data/retention.csv) · [Actions](benchmarks/data/actions.csv) · [Browser](benchmarks/data/browser.csv)

## Automatic compaction and recovery

The following sweep changed the threshold only. Same running process, 524,288 engine window, 500,000 CLI declaration, 42 turns per row. Each of the 26 summary requests read only 119 fresh tokens. The fastest row missed two handoff values.

| Threshold | Seconds | Compactions | Facts | Handoff |
|---:|---:|---:|---:|---:|
| 320,000 | 1,035.284 | 5 | 107/107 | 7/9 |
| 350,000 | 966.820 | 4 | 107/107 | 8/9 |
| 380,000 | 1,030.375 | 4 | 106/107 | 9/9 |
| 400,000 | 1,084.743 | 4 | **107/107** | **9/9** |
| 420,000 | 1,286.727 | 3 | 106/107 | 7/9 |
| 430,000 | **943.039** | 3 | 106/107 | 7/9 |
| 450,000 | 1,018.401 | 3 | 106/107 | 8/9 |

### Experimental handoff, separate warm starts

| Same seed, 400,000 threshold | h400 · v1 | z400 · v3 | v400 · v3 + 128 MiB |
|---|---:|---:|---:|
| Elapsed (s) | 967.492 | 832.191 | **817.393** |
| Time saved | — | 13.98% | **15.51%** |
| Four summaries (s) | 144.26 | 50.46 | 50.95 |
| Generated summary tokens | 9,946 | 3,451 | 3,451 |
| First-token waits after summaries (s) | 141.4 | 88.7 | 85.1 |
| Retired KV copied (MiB) | 20,829 | 0 | 0 |
| WSL swap-out (MiB) | 9,040.5 | 2,452.2 | 892.4 |
| Peak swap in use (GiB) | 5.33 | 2.70 | 1.50 |
| Facts · handoff | 106/107 · 8/9 | 106/107 · 8/9 | 106/107 · 8/9 |

The two v3 runs returned identical visible replies and summaries. Both carried about 3,805 additional excerpt tokens. Each variant made a handoff mistake. The 15.51% result covers a fixed audit only. A prefetch-only control stopped at turn 20. A second ordering and real coding and UI reruns of v3 remain untested.

<details>
<summary>Nine pilot and ablation runs, including the 0/9 failure</summary>

| Run | Seconds | Compactions | Facts | Handoff |
|---|---:|---:|---:|---:|
| c400 | 848.504 | 4 | 107/107 | 9/9 |
| s400 | 946.318 | 4 | 106/107 | 6/9 |
| k400 | 1,013.149 | 4 | 106/107 | 8/9 |
| p400 | 933.191 | 4 | 107/107 | 9/9 |
| r400 | 876.743 | 4 | 104/107 | 5/9 |
| l400 | 788.473 | 4 | 106/107 | **0/9** |
| t400 | 837.838 | 4 | 107/107 | 8/9 |
| f400 | 860.339 | 4 | 106/107 | 7/9 |
| m400 | 872.736 | 4 | 106/107 | 6/9 |

In l400 the last two summaries contained only 29 and 28 generated tokens. Short receipts displaced the handoff. In a separate interleaving test, reuse reached 50,601 tokens but another request lasted 86.5 seconds. The 45 replay rows also include isolation-only probes that cannot be scored as normal answers. [CSV](benchmarks/data/replay.csv)

</details>

## How far can 8 GB go?

We tested both reserving a larger window and actually filling it. First, each engine received the same cold 400,025 tokens, a follow-up and another 768-token generation.

| Engine limit | Cold fill (s) | First decode (tok/s) | Follow-up TTFT (s) | Three calls (s) |
|---|---:|---:|---:|---:|
| 491,520 | 164.3 | 57.5 | 0.8 | 192.3 |
| 819,200 | 179.1 | 57.4 | 0.9 | 207.9 |
| 1,048,576 | 170.7 | 66.3 | 1.1 | 196.9 |

Next, each depth used the same 512-token copy task. Copying favors speculative decoding. Cumulative prefill includes only additions over 30,000 tokens. These numbers belong to the capacity build.

| Actual input | Cumulative prefill | Copy decode | vs 402,565 | Large addition (s) |
|---:|---:|---:|---:|---:|
| 402,565 | 2,343 | 85.5 | — | 170.7 |
| 503,646 | 2,176 | 90.6 | +6.0% | 59.4 |
| 604,734 | 2,039 | 89.2 | +4.3% | 64.7 |
| 705,836 | 1,927 | 84.5 | −1.2% | 69.3 |
| 808,860 | 1,834 | 72.9 | −14.7% | 73.1 |
| 910,798 | 1,730 | 73.8 | −13.7% | 84.3 |
| 1,011,877 | 1,625 | 71.5 | −16.4% | 95.9 |

The first fill was about 400K and subsequent additions about 100K each. A few seconds of compilation overlapped the 808,860 observation. In a separate Codex copy run without that overlap, 404,279 → 807,862 reduced speed from 80.1 to 69.9 tok/s (−12.7%). The original 5% slowdown target was missed.

### 800K in Codex and the 1M API limit

| Input | Cached | Read (s) | Prefill tok/s | Decode tok/s | Code / UI facts |
|---:|---:|---:|---:|---:|---:|
| 203,552 | 0 | 67.1 | 3,035 | 51.0 | 4/4 · 2/2 |
| 404,394 | 203,987 | 98.7 | 2,031 | 57.3 | 4/4 · 2/2 |
| 607,632 | 407,369 | 120.1 | 1,667 | 49.7 | 4/4 · 2/2 |
| 808,322 | 607,910 | 141.7 | 1,415 | 49.7 | 4/4 · 2/2 |

The 13:51 development run compacted once at 813,206 input tokens. Its 1,473-token summary plus reread took about 42.5 s. Both fixes passed TypeScript and 35/35 checks. In separate 800K recall probes, source facts scored 6/6 and identifiers 8/8. UI values were correct in 4/4 cases but only 2/4 full structures matched.

**1M was an API capacity test.** The largest request consumed 1,047,255 input tokens and generated 51. Four new source fields were correct, two of eleven IDs traded places and all four previously unqueried random paths were missed. The 400K reference scored 6/6 source, 4/4 IDs and 3/4 UI judgments on different prompts. These samples cannot identify a precise recall limit. [52 requests](benchmarks/data/capacity.csv)

## Evidence and limits

- Decode is generated tokens divided by generation seconds, excluding summaries where labeled. First-token latency also includes scheduling and prefix recovery. Elapsed project time includes feedback CI, excludes engine builds, startup and independent grading. No component times should be added again.
- Most comparisons have one or two trials. Peak memory was sampled approximately every five seconds. Different process states, generation lengths and retries can outweigh cache effects. These data do not rank other engines or hardware.
- The [offline report](benchmarks/report.py) checks request, turn, quality and compaction totals. The [fixture generator](benchmarks/generate_audit.py) reproduces the synthetic input. Private source, transcripts and browser recordings are excluded. Historical human judgments cannot be independently reconstructed from the aggregates.
- The daily source rebuild passed 194 CPU CTests and 233 selected Python tests. The handoff variant also passed the 233 Python tests. The release build was separately smoke-tested with the real model. We did not repeat the long workloads on the packaged executable.

## Project and licensing

Built on [Basalt](https://github.com/jesdga95/basalt), [Basalt-Ada](https://github.com/KurrynDev13/Basalt-Ada) and [Basalt-Ampere](https://github.com/dunkman/Basalt-Ampere). Original contributions use [0BSD](LICENSE). Upstream [MIT](LICENSES/Basalt-MIT.txt), [third-party terms](THIRD_PARTY_LICENSES), NVIDIA components and model licenses remain separate.

[Notices](NOTICE.md) · [Changelog](CHANGELOG.md) · [Research archive (Chinese)](docs/history.md) · [Detailed scoring (Chinese)](docs/long-tasks.md) · [Validation log (Chinese)](docs/validation.md)
