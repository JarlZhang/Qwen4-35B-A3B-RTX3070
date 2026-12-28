import argparse
import csv
import json
import sys
import time
import urllib.request

parser = argparse.ArgumentParser(description="向本机 Basalt 交替发出 6 次请求，测量两个会话的复用和回答")
parser.add_argument("--rows", type=int, default=1000, help="每个会话首次携带的模拟记录数")
parser.add_argument("--port", type=int, default=8080)
parser.add_argument("--model", default="qwen4-35b-a3b-500k")
args = parser.parse_args()
if not 1 <= args.rows <= 10000 or not 1 <= args.port <= 65535:
    parser.error("rows 应在 1 到 10000 之间，port 应在 1 到 65535 之间")

url = f"http://127.0.0.1:{args.port}/v1/chat/completions"
client = urllib.request.build_opener(urllib.request.ProxyHandler({}))
codes = {"A": "764209", "B": "381057"}
history = {}
for session, code in codes.items():
    records = "\n".join(f"{session}-{n:05d} item={(n * 37) % 1009:04d}" for n in range(args.rows))
    history[session] = [{"role": "user", "content": f"本组校验码为 {code}。以下是模拟记录。\n{records}\n只输出本组的六位校验码。"}]

writer = csv.writer(sys.stdout, lineterminator="\n")
writer.writerow(["index", "session", "wall_s", "prompt", "generated", "cached", "correct"])
elapsed = prompt = reused = errors = 0
for index, session in enumerate("ABABAB"):
    messages = history[session]
    if index >= 2:
        messages.append({"role": "user", "content": f"第 {index // 2 + 1} 轮，只输出本组的六位校验码。"})
    payload = {"model": args.model, "messages": messages, "temperature": 0,
               "max_tokens": 64, "reasoning_effort": "none", "stream": False}
    request = urllib.request.Request(url, json.dumps(payload).encode(), {"Content-Type": "application/json"})
    start = time.perf_counter()
    with client.open(request, timeout=1800) as response:
        result = json.load(response)
    seconds = time.perf_counter() - start
    answer = result["choices"][0]["message"]["content"]
    messages.append({"role": "assistant", "content": answer})
    correct = answer.strip() == codes[session]
    errors += int(not correct)
    usage = result["usage"]
    cached = usage["prompt_tokens_details"]["cached_tokens"]
    writer.writerow([index, session, f"{seconds:.3f}", usage["prompt_tokens"], usage["completion_tokens"], cached, int(correct)])
    sys.stdout.flush()
    if index >= 2:
        elapsed += seconds
        prompt += usage["prompt_tokens"]
        reused += cached

print(f"后四次切换共 {elapsed:.3f} 秒，输入复用 {reused / prompt:.2%}，全部六次答错 {errors} 次", file=sys.stderr)
sys.exit(int(errors > 0))
