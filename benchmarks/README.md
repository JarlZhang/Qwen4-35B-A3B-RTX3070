# Benchmark data

[English results](../README.md) · [简体中文](README.zh-CN.md) · [Synthetic audit specification (Chinese)](audit.md)

These are UTF-8 CSV files. Most measurements come from a single machine with few repeats. Treat blank fields as unmeasured or inapplicable. Decimal times are seconds unless the header explicitly specifies milliseconds. The original sanitized headers are preserved to keep all 21 data checksums stable.

## Offline verification

From the repository root, use Python 3.12 and standard Linux tools. No model or GPU is needed.

```bash
sha256sum -c benchmarks/SHA256SUMS
python3 benchmarks/report.py
python3 benchmarks/generate_audit.py work/audit
root="$PWD"
(cd work/audit && sha256sum -c "$root/benchmarks/audit.sha256")
```

The [report](report.py) checks the associations between each session, turn, request, compaction and score. It recalculates aggregates and rejects inconsistent records. The report prints the original Chinese metric names. The [generator](generate_audit.py) recreates eight batches of 2,550 synthetic records.

## Index

| File | Rows | What each row measures |
|---|---:|---|
| [micro](data/micro.csv) | 12 | Q4 / STQ and the fixed 745-slot ABBA comparison |
| [early](data/early.csv) | 22 | 32K and 288 Ki short requests plus cold checks |
| [audit](data/audit.csv) | 8 | Cumulative expected answers after each synthetic log batch |
| [switch](data/switch.csv) | 24 | A/B session switches. Only calls 0–5 have both versions |
| [tuning](data/tuning.csv) | 5 | MTP and prefetch settings, two passes per row |
| [loss](data/loss.csv) | 33 | Target NLL sums and top-choice agreement, 256 positions per sample |
| [coding](data/coding.csv) | 28 | Seven independent coding tasks in two orders and two tiers |
| [ui](data/ui.csv) | 7 | Browser test authoring with feedback before extra handoff rounds |
| [ui-long](data/ui-long.csv) | 4 | Extended UI runs including handoff. Do not add these to the preceding table |
| [capacity](data/capacity.csv) | 52 | Occupied context, new input, prefix reuse, copy and retrieval probes |
| [first500](data/first500.csv) | 6 | First dev/UI pairs near a compaction boundary |
| [fixed500](data/fixed500.csv) | 72 | Four groups of 18 fixed requests |
| [runs](data/runs.csv) | 23 | Session totals in the final research series |
| [turns](data/turns.csv) | 977 | Client turns with commands, edits and CI |
| [requests](data/requests.csv) | 1,198 | Server-side requests including summaries |
| [compactions](data/compactions.csv) | 87 | Summary time, post-summary first token and retained KV |
| [quality](data/quality.csv) | 23 | Code, replay, log, top-level and handoff scores |
| [retention](data/retention.csv) | 185 | Whether a previously correct value was retained and correct at handoff |
| [actions](data/actions.csv) | 15 | Implementation stages and feedback |
| [browser](data/browser.csv) | 20 | Ten injected UI failures per tier, checked against stable clean runs |
| [replay](data/replay.csv) | 45 | Handoff protocol and interleaving probes, including isolation-only cases |

## Reading the tables

- `场景` is the session key, `轮次` the turn, `请求序号` the request index. `是否摘要` is 1 for summary calls and `是否摘要后首请求` identifies the first follow-up.
- `输入` is prompt tokens, `复用` cached tokens, `新读` freshly read tokens, `输出` generated tokens. Prefix reuse is total cached divided by total input. Weighted decode is total output divided by total decode seconds. The ordinary rate excludes summary calls.
- `含CI秒` includes feedback CI. `压缩数` counts automatic compactions. `摘要估算秒` estimates summary prefill plus generation. The first-token wait after compaction includes new input. Copy times are included in request totals.
- `核对正确` counts normalized facts. `仅限顶层正确` requires expected keys at the top level. `交接正确` counts correct final handoff items. A short answer is not inherently more accurate.
- `换出MiB` measures cumulative WSL page writes. `交换峰GiB` is the sampled peak in use. `整卡显存峰MiB` is whole-card VRAM, including the desktop.
- `b320`–`b450` vary the threshold on a fixed 524,288 window. `dev-old400A`, `dev-old500A`, `ui-old400A` and `ui-old500A` are project runs. `h400`, `z400` and `v400` compare separately warmed handoff variants. Remaining sessions are pilots and intermediate iterations.
- Relative perplexity uses `exp((new NLL sum − old NLL sum) / number of positions) − 1`. Elapsed-time reduction is `1 − candidate time / baseline time`.

## Live two-session probe

On an idle local service, [kv_switch.py](kv_switch.py) alternates two synthetic histories for six calls. It changes the service cache. It verifies the returned six-digit identifiers and reports weighted prefix reuse and elapsed time for the four warm calls. A wrong answer causes nonzero exit status.

```bash
python3 benchmarks/kv_switch.py
python3 benchmarks/kv_switch.py --rows 6000 --port 8080 --model qwen4-35b-a3b-500k
```

This is a new probe. Historical first reads had 180,414 and 192,564 tokens. A high hit rate alone cannot establish cache isolation. Compare like-for-like warmups, inputs and seeds. Private sources, transcripts, browser captures and hidden grading materials were excluded. Published aggregates cannot reproduce every human judgment.
