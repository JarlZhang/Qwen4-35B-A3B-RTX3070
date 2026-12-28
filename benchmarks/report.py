import csv
import math
from pathlib import Path

data = Path(__file__).resolve().parent / "data"


def read(name):
    with (data / f"{name}.csv").open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def group(name):
    groups = {key: [] for key in runs}
    for row in read(name):
        groups[row["场景"]].append(row)
    return groups


def check(ok, label):
    if not ok:
        raise ValueError(f"记录不一致，检查 {label}")


runs = {r["场景"]: r for r in read("runs")}
turns, requests, compactions, retention, quality = map(group, ("turns", "requests", "compactions", "retention", "quality"))
for key, run in runs.items():
    steps, calls, sums = turns[key], requests[key], compactions[key]
    for column, rows in [("轮数", steps), ("请求数", calls), ("压缩数", sums)]:
        check(int(run[column]) == len(rows), (key, column))
    check(len(steps) == int(run["用量一致轮数"]), (key, "轮次"))
    check([r["请求序号"] for r in calls if r["是否摘要"] == "1"] == [s["请求序号"] for s in sums], (key, "摘要"))
    check(all(int(r["输入"]) == int(r["新读"]) + int(r["复用"]) for r in calls), (key, "输入"))
    for field in ("输入", "复用", "新读", "输出"):
        total = int(run["累计输入" if field == "输入" else field])
        check(total == sum(int(r[field]) for r in calls) == sum(int(r[field]) for r in steps), (key, field))
    # 逐轮数字在导出时保留到毫秒，累加后允许少量舍入差。
    wall = sum(float(s["Codex秒"]) + float(s["CI秒"]) for s in steps)
    check(abs(wall - float(run["含CI秒"])) < 0.02, (key, "计时"))
    check(abs(sum(float(s["估计摘要秒"]) for s in sums) - float(run["摘要估算秒"])) < 0.02, (key, "摘要时间"))
    score, = quality[key]
    check(int(run["核对正确"]) == sum(int(score[k]) for k in ("源码正确", "回放正确", "流水正确")), (key, "事实"))
    check(len(retention[key]) == int(run["交接总数"] or 0), (key, "交接数"))
    check(sum(r["交接是否正确"] == "True" for r in retention[key]) == int(run["交接正确"] or 0), (key, "交接"))

counts = [len(runs), *(sum(map(len, g.values())) for g in (turns, requests, compactions))]
check(counts == [23, 977, 1198, 87], "阶段总数")
print("会话 %d · 轮次 %d · 请求 %d · 自动压缩 %d" % tuple(counts))
print("\nRTX 3070 8 GB 与 3800X 实际开发和 UI（每档各一次，固定种子与专家预算）")
for tier in (500, 400):
    pair = [runs[f"{task}-old{tier}A"] for task in ("dev", "ui")]
    for task, run in zip(("开发", "UI"), pair):
        key = run["场景"]
        normal = [r for r in requests[key] if r["是否摘要"] == "0"]
        rate = sum(int(r["输出"]) for r in normal) / sum(float(r["估计生成秒"]) for r in normal)
        hit = int(run["复用"]) / int(run["累计输入"])
        check(abs(rate - float(run["普通生成每秒"])) < 0.01, (key, "非摘要解码"))
        check(abs(hit * 100 - float(run["复用百分比"])) < 0.01, (key, "复用率"))
        print(f"{tier}K {task}  {rate:.1f} token/s  复用 {hit:.2%}  显存峰值 {int(float(run['整卡显存峰MiB']))} MiB  "
              f"交换峰值 {run['交换峰GiB']} GiB  事实 {run['核对正确']}/107  顶层 {quality[key][0]['仅限顶层正确']}/107")
    times = [float(r["含CI秒"]) for r in pair]
    faults = group("browser")[f"ui-old{tier}A"]
    caught = sum(r["正常稳定"] == "True" and r["捕获"] == "True" for r in faults)
    print(f"{tier}K  {times[0]:.3f} + {times[1]:.3f} = {sum(times):.3f} s  "
          f"压缩 {sum(int(r['压缩数']) for r in pair)}  缺陷检出 {caught}/{len(faults)}")

print("\n原引擎阈值筛选（同一 524288 窗口，每档一次）")
for key in sorted(k for k in runs if k.startswith("b")):
    r = runs[key]
    print(f"{key}  {float(r['含CI秒']):8.3f} s  压缩 {r['压缩数']}  事实 {r['核对正确']}/107  交接 {r['交接正确']}/9")

print("\n42 轮固定核查（不含实际开发）")
for key in ("h400", "z400", "v400"):
    run = runs[key]
    saved = 1 - float(run["含CI秒"]) / float(runs["h400"]["含CI秒"])
    copied = sum(int(s["旧KV复制MiB"]) for s in compactions[key])
    print(f"{key}  {run['含CI秒']} s  节省 {saved:.2%}  摘要约 {run['摘要估算秒']} s  "
          f"复制 {copied} MiB  换出 {run['换出MiB']} MiB")

print("\n其他阶段")
for build in ("q4-final", "zen-final"):
    rows = [r for r in read("early") if r["build"] == build and r["task"] in ("cn", "code", "prose")]
    rate = sum(int(r["generated"]) for r in rows) * 1000 / sum(float(r["decode_ms"]) for r in rows)
    print(f"{build}  {len(rows)} 个短请求  {rate:.2f} token/s")
for mode in ("before", "after"):
    rows = [r for r in read("switch") if r["engine"] == mode and 2 <= int(r["index"]) < 6]
    hit = sum(int(r["cached"]) for r in rows) / sum(int(r["prompt"]) for r in rows)
    print(f"{mode}  首四次切换  {sum(float(r['wall_s']) for r in rows):.2f} s  命中 {hit:.2%}")
loss = read("loss")
n = sum(int(r["positions"]) for r in loss)
delta = sum(float(r["sum_nll_after"]) - float(r["sum_nll_before"]) for r in loss) / n
print(f"历史预填充调优  {n} 个位置  困惑度变化 {math.expm1(delta):+.3%}")
print("容量实验最大输入", max(int(r["prompt"]) for r in read("capacity")))
