# Contributing

[简体中文](CONTRIBUTING.zh-CN.md) · [Results](README.md) · [Security](SECURITY.md) · [Licensing](NOTICE.md)

The most useful contribution explains **what changed, on which machine, and which answers still passed**. A regression on a smaller GPU is worth reporting. Separate changes to the inference engine from changes to the measurements whenever practical.

## Scope

- CPU expert kernels, Ampere SM 86 scheduling, memory pressure, KV restore, compaction and correctness.
- Repeatable results on other CPUs and cards, with explicit model pack and toolchain versions.
- Local deployment, diagnostics, English and Chinese documentation, and reproducible, non-sensitive test inputs.

Please keep unrelated upstream rewrites, generated binaries, model mirrors, personal session directories, proprietary inputs and private logs out of pull requests. Report security issues through the [security policy](SECURITY.md).

## Building a daily tree

Use Linux x86-64 with a CUDA 13 toolchain, cuBLAS, CMake 3.30+, Ninja, GCC 13, Git, uv and Python 3.12. The build script applies to a checkout prepared against the fixed upstream revision. It does not modify an existing engine.

```bash
sha256sum -c patches/SHA256SUMS
bash scripts/prepare.sh daily work/daily
JOBS=4 bash scripts/build.sh work/daily
export PATH="$PWD/work/daily/.venv/bin:$PATH"
ctest --test-dir work/daily/build -L cpu --output-on-failure -j 4
```

`daily` is the base for each of `handoff`, `ampere500` and `capacity`. Generate an experimental diff against the patched daily tree. Include newly added files, preserve patch order, and document whether defaults or numerical behavior changed. For the full patch map and selected Python tests see the [engine notes](docs/engine.md).

## A useful performance report

1. List GPU and VRAM, GPU driver, CUDA, compiler, CPU, RAM, memory channels if known, WSL cap, swap, storage, engine commit and model SHA-256.
2. Give both the configured and **actually occupied** context. Include client, reasoning effort, compaction setting, KV, speculative window, workers, initial expert budget, seed, load order and background activity.
3. Compare the same inputs and acceptance checks. Alternate the baseline and candidate when possible. Include retries, interrupted runs and failed outputs.
4. Separate prefill, decode, time to first token, new and reused tokens, summary cost and total wall time. Explain which phases are included. Provide correctness results for the earliest instructions, changes and final structured output.
5. Add new data separately. Keep historical rows intact and link raw sanitized figures. One throughput maximum cannot establish a general speedup.

## Before opening a pull request

```bash
for f in scripts/*.sh; do bash -n "$f"; done
sha256sum -c patches/SHA256SUMS
sha256sum -c benchmarks/SHA256SUMS
python3 benchmarks/report.py
```

If a change intentionally updates data or patches, inspect the diff before regenerating the affected checksum list. Use stable ordering.

```bash
LC_ALL=C sha256sum patches/daily/*.patch patches/experimental/*.patch > patches/SHA256SUMS
LC_ALL=C sha256sum benchmarks/data/*.csv > benchmarks/SHA256SUMS
```

Describe the baseline, the exact change, verification and untested cases. Keep the English and Chinese READMEs synchronized. Use Conventional Commits. By contributing, offer only work you can share under [0BSD](LICENSE) and retain all upstream notices. No third-party rights are relicensed.

## Release provenance

The [packaging script](scripts/package.sh) consumes a built daily tree, the CUDA Toolkit license and a new output directory. Set `BASALT_CUDA_RUNPATH=OFF` when configuring CMake, build `basalt` and `basalt-device`, and avoid absolute home paths in CUDA diagnostic strings. The packager rejects embedded home paths and runtime search paths. Include the CUDA terms and preserve the upstream license files.

The release workflow reads a pretested archive from a pinned commit on the separate `release-assets` branch. It validates the SHA-256 against the tagged installer, then publishes the archive, installer and checksums together. The branch is separate from the source tree. Do not treat files built on arbitrary pull requests as release artifacts.
