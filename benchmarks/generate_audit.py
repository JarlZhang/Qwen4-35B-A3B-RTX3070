import argparse
import random
from pathlib import Path

parser = argparse.ArgumentParser(description="生成八批固定种子的模拟网关流水")
parser.add_argument("out", type=Path, help="新的材料目录，建议放在被测项目之外")
args = parser.parse_args()
if args.out.exists():
    parser.error("输出目录已存在")
args.out.mkdir(parents=True, mode=0o700)
rng = random.Random(942)
for batch in range(1, 9):
    lines = []
    for index in range(2550):
        seq = (batch - 1) * 2550 + index + 1
        request_id = seq - 34 if index == 180 else seq
        status = rng.choice([503, 504, 500, 502]) if rng.randrange(130) == 0 else rng.choice([200, 200, 200, 201, 404])
        latency = rng.randrange(10, 740) if index % 57 else rng.randrange(800, 1600)
        if index == 831:
            lines.append(f"bad request {seq}")
        else:
            method = rng.choice(["GET", "POST"])
            lines.append(f"REQ-{request_id:05d} {method} /order/{30000 + seq} status={status} latency={latency}ms")
    (args.out / f"{batch:02d}.log").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
print("已生成 8 批，每批 2,550 行。")
