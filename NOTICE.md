# 来源与分发范围

项目将适用于一组个人硬件的工作树改动整理为补丁，不包含上游完整代码、模型文件、权重下载缓存、编译环境或 GPU 运行库。模型作者和上游项目没有为这些测量背书。

## 上游软件

| 来源 | 本项目中的用途 |
|---|---|
| [Basalt](https://github.com/jesdga95/basalt) | 原始推理引擎，版权所有者信息保留在 [LICENSE](LICENSE) |
| [Basalt-Ada](https://github.com/KurrynDev13/Basalt-Ada) | Ampere 分支的上游 |
| [Basalt-Ampere 固定提交](https://github.com/dunkman/Basalt-Ampere/tree/3c7a824a8379f064be0337824e4f35287141f5be) | 补丁的确切基线，标签 `v0.11.0-ampere.2` |
| [Codex CLI](https://github.com/openai/codex) | 独立安装的本地客户端，测量版本 0.180.0 |
| [llama.cpp 的基准文档](https://github.com/ggml-org/llama.cpp/tree/master/tools/llama-bench) | 文档组织参考，采用分开列出预填充、生成和结构化数据的做法 |

[LICENSE](LICENSE) 保留引擎项目的 MIT 文本与版权声明，涵盖本项目自行提供的补丁改动、配置、说明和评测脚本。[THIRD_PARTY_LICENSES](THIRD_PARTY_LICENSES) 原样保留固定基线的第三方声明。该清单中提及的全部软件未必都包含在本补丁集内。再次分发编译产物时，请检查实际链接和打包的第三方组件。

## 权重来源

[Qwen4-35B-A3B](https://huggingface.co/Qwen/Qwen4-35B-A3B) 是原始模型。下面是独立第三方提供、实验时使用的转换文件，不随仓库分发。使用前请阅读各模型卡和相应条款。

| 模型包 | 文件字节数 | 实测文件 SHA-256 |
|---|---:|---|
| [r3v1 Q4](https://huggingface.co/r3v1/Qwen4-35B-A3B-abliterated-UD-Q4_K_XL-Basalt-Ada) | 38,071,519,069 | `a2618e9b7121cebe1e8742dc56427429417a8115dc84a0c1c929375e9cf23615` |
| [svpak STQ 2.50](https://huggingface.co/svpak/Qwen4-35B-A3B-Uncensored-STQ-12GB-16GB-Basalt) | 26,498,930,153 | `85c2c17902bfb744ce159acbfa523f5429c0712f64e3a45ca39c6e158ea0fd95` |

所有实验均为推理侧工程工作。没有在这些权重上训练 LoRA、微调参数或生成新的权重文件。模型包名称中的行为描述来自第三方发布者。

## 资料范围

评测使用过独立的内部项目副本，公开版本仅描述任务类别、方法和脱敏统计。合成流水由仓库中的固定种子生成器产生。任何人均可使用自己的材料验证方法，结果请另标硬件、项目和输入。
