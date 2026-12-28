# 来源与分发范围

[English](NOTICE.md) · [项目首页](https://github.com/JarlZhang/Qwen4-35B-A3B-RTX3070)

本版本中贡献者有权许可的原创改动、脚本、文档和公开测量数据采用 [0BSD](LICENSE)。允许商用、修改和再分发，原创部分不要求署名。许可范围不延伸到第三方或历史版本。

## 上游软件

| 来源 | 本项目中的用途 |
|---|---|
| [Basalt](https://github.com/jesdga95/basalt) | 原始推理引擎，版权所有者信息保留在 [上游 MIT 许可](LICENSES/Basalt-MIT.txt) |
| [Basalt-Ada](https://github.com/KurrynDev13/Basalt-Ada) | Ampere 分支的上游 |
| [Basalt-Ampere 固定提交](https://github.com/dunkman/Basalt-Ampere/tree/3c7a824a8379f064be0337824e4f35287141f5be) | 补丁的确切基线，标签 `v0.11.0-ampere.2` |
| [Codex CLI](https://github.com/openai/codex) | 独立安装的本地客户端，测量版本 0.180.0 |
| [llama.cpp 的基准文档](https://github.com/ggml-org/llama.cpp/tree/master/tools/llama-bench) | 文档组织参考，采用分开列出预填充、生成和结构化数据的做法 |

发布上游代码及其衍生部分时，保留 [MIT 声明](LICENSES/Basalt-MIT.txt)与[第三方声明](THIRD_PARTY_LICENSES)。公开的 Linux 程序静态链接了 CUDA 13 运行时组件，这些组件受 [NVIDIA 软件许可和 CUDA 补充条款](https://docs.nvidia.com/cuda/archive/13.0.2/eula/index.html)约束，仅随本应用使用。发行包附带 `LICENSES/NVIDIA-CUDA.txt`。网页字体许可在 `serve/web/fonts/OFL.txt`。首次使用时另下载 uv、Python 依赖和 NVIDIA cuBLAS，分别遵循各自许可。显卡驱动、完整的 CUDA 工具链、Codex CLI 和权重均未打包。

## 权重来源

[Qwen4-35B-A3B](https://huggingface.co/Qwen/Qwen4-35B-A3B) 是原始模型。下面是独立第三方提供、实验时使用的转换文件，不随仓库分发。使用前请阅读各模型卡和相应条款。

| 模型包 | 文件字节数 | 实测文件 SHA-256 |
|---|---:|---|
| [r3v1 Q4](https://huggingface.co/r3v1/Qwen4-35B-A3B-abliterated-UD-Q4_K_XL-Basalt-Ada) | 38,071,519,069 | `a2618e9b7121cebe1e8742dc56427429417a8115dc84a0c1c929375e9cf23615` |
| [svpak STQ 2.50](https://huggingface.co/svpak/Qwen4-35B-A3B-Uncensored-STQ-12GB-16GB-Basalt) | 26,498,930,153 | `85c2c17902bfb744ce159acbfa523f5429c0712f64e3a45ca39c6e158ea0fd95` |

所有实验均为推理侧工程工作。没有在这些权重上训练 LoRA、微调参数或生成新的权重文件。模型包名称中的行为描述来自第三方发布者。

## 资料范围

评测使用过独立的内部项目副本，公开版本仅描述任务类别、方法和脱敏统计。合成流水由仓库中的固定种子生成器产生。任何人均可使用自己的材料验证方法，结果请另标硬件、项目和输入。
