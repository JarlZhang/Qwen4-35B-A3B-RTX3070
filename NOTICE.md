# Attribution and distribution

[简体中文](NOTICE.zh-CN.md) · [Source and measurements](https://github.com/JarlZhang/Qwen4-35B-A3B-RTX3070)

## Original work

JarlZhang and contributors offer their original changes, scripts, documentation and published measurements in this release under the [BSD Zero Clause License](LICENSE) (SPDX `0BSD`). Commercial use, modification and redistribution of those contributions are allowed without an attribution requirement. Credit and reproducible measurements are welcome. This grant covers rights held by the contributors. It does not change earlier releases or third-party rights.

## Components with their own terms

| Component | Origin and terms |
|---|---|
| Basalt engine, Python server and upstream material in patches | [Basalt](https://github.com/jesdga95/basalt) → [Basalt-Ada](https://github.com/KurrynDev13/Basalt-Ada) → [Basalt-Ampere](https://github.com/dunkman/Basalt-Ampere/tree/3c7a824a8379f064be0337824e4f35287141f5be), tag `v0.11.0-ampere.2`. Preserve [the upstream MIT notice](LICENSES/Basalt-MIT.txt) and [third-party notices](THIRD_PARTY_LICENSES) when distributing covered material. |
| NVIDIA components | The Linux binaries incorporate static CUDA 13 runtime components. Those components are subject to the [NVIDIA Software License Agreement and CUDA Supplement](https://docs.nvidia.com/cuda/archive/13.0.2/eula/index.html), including distribution requirements and Attachment A. A copy of the toolkit terms is in `LICENSES/NVIDIA-CUDA.txt` in the binary archive. The NVIDIA components are for use with this application and are excluded from 0BSD. This software contains source code provided by NVIDIA Corporation. |
| Geist fonts | The upstream web client ships its own SIL Open Font License in `serve/web/fonts/OFL.txt` inside the archive. |
| Runtime downloads | The launcher retrieves [uv](https://github.com/astral-sh/uv), Python packages from the upstream lockfile, and [NVIDIA cuBLAS](https://pypi.org/project/nvidia-cublas/13.0.2.14/) on first use. Their own licenses apply. Drivers, the CUDA Toolkit, model weights and [Codex CLI](https://github.com/openai/codex) are not bundled. |

## Models

The underlying model is [Qwen4-35B-A3B](https://huggingface.co/Qwen/Qwen4-35B-A3B). No model parameters were trained here. Review each publisher’s terms before acquiring or redistributing a model. Names describing refusal behavior come from the publishers. This project did not measure refusal rates.

| Third-party pack | Size in bytes | SHA-256 measured on the test host |
|---|---:|---|
| [r3v1 Q4, default](https://huggingface.co/r3v1/Qwen4-35B-A3B-abliterated-UD-Q4_K_XL-Basalt-Ada) | 38,071,519,069 | `a2618e9b7121cebe1e8742dc56427429417a8115dc84a0c1c929375e9cf23615` |
| [svpak STQ 2.50, early comparison only](https://huggingface.co/svpak/Qwen4-35B-A3B-Uncensored-STQ-12GB-16GB-Basalt) | 26,498,930,153 | `85c2c17902bfb744ce159acbfa523f5429c0712f64e3a45ca39c6e158ea0fd95` |

## Research notes

[llama-bench](https://github.com/ggml-org/llama.cpp/tree/master/tools/llama-bench), [wiseaser’s 8 GB study](https://github.com/wiseaser/qwen4-35b-on-8gb-vram-80toks) and [llm.asm](https://github.com/alesha-pro/llm.asm) informed the presentation. Their scores and license choices have not been imported. Project tests used isolated private repository copies. Only aggregate results, sanitized metrics and synthetic fixtures are published. No upstream author or hardware vendor has endorsed these results.
