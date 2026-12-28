# Changelog

[简体中文](CHANGELOG.zh-CN.md)

## 0.2.0 · First prebuilt release

- Linux x86-64 SM 86 runtime, local web client, device helper and private Python environment bootstrap. The installer checks the archive and model hashes. NVIDIA drivers, weights and Codex are separate.
- English-first and Chinese results pages with hardware, parameters, paired tasks, observed context depths, ablations and failure cases. Deployment has a dedicated guide.
- Original contributions now use [0BSD](LICENSE). Upstream MIT and other third-party terms are preserved. See [NOTICE](NOTICE.md).
- The binary includes the three daily patches. The handoff, ampere500 and capacity branches remain source experiments. Defaults are unchanged.
- Tested archive extraction, dependency bootstrap, 500K model loading, web UI and a text request on RTX 3070. The benchmark series predates packaging.

## 0.1.0 · Initial source snapshot

- Three daily patches for Zen 2, SM 86, cross-request KV restore, prefill and Responses compaction.
- Three experimental variants, isolated Codex configuration and synthetic audit data.
- Sanitized measurements, regression notes and offline recomputation.
