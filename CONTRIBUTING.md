# 如何参与

欢迎补充不同 RTX 30 系列显卡、CPU 和内存预算下的数据。最有用的贡献能解释一条路径在什么条件下更快，哪些输入上会失败。

## 提交新的测量

1. 记录显卡型号与容量、驱动、CUDA 和编译器版本、CPU、物理内存、WSL 限额、交换空间、模型包哈希、引擎提交和补丁版本。
2. 写清冷启动还是预热、模型最大窗口、CLI 有效窗口、压缩设置、努力程度、MTP、KV、工作线程、初始专家槽、是否有其他推理请求。
3. 使用同一输入、种子、验收标准，尽可能交替基线和候选次序。报告每一轮，注明失败、主动停止、重试和同时运行的任务。
4. 分别提供预填充、解码、首字、墙钟、摘要次数和时间、错误与返工。建议公布首轮要求、修订、最终交接和结构错误的分数。勿只给最高 token/s。
5. 只提交自己有权公开的合成数据或汇总结果。保留历史表，新的实验单独命名。不要提交模型、编译产物、客户端目录、原始会话、内部代码、业务路径或个人信息。

## 修改补丁

先用 [准备脚本](scripts/prepare.sh) 在新目录重建目标版本。补丁必须相对文档中指定的上一级制作。仅变更研究分支时，避免把前三份日用补丁重复包含在内。新增文件也应出现在差异中。提交说明中写明变更涉及的编译目标、对照版本、测试范围和是否改变默认行为。

```bash
for f in scripts/*.sh; do bash -n "$f"; done
sha256sum -c patches/SHA256SUMS
sha256sum -c benchmarks/SHA256SUMS
python3 benchmarks/report.py
```

更改源码后按[引擎文档](docs/engine.md)执行对应构建和回归。若确有补丁或数据变动，审核差异后可在仓库根目录重新生成对应清单。

```bash
LC_ALL=C sha256sum patches/daily/*.patch patches/experimental/*.patch > patches/SHA256SUMS
LC_ALL=C sha256sum benchmarks/data/*.csv > benchmarks/SHA256SUMS
```

提交信息采用 Conventional Commits 和中文说明，例如 `docs: 补充不同显存预算的测量口径`。
