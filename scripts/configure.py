import argparse
import json
from pathlib import Path

configs = Path(__file__).resolve().parents[1] / "configs"
parser = argparse.ArgumentParser(description="生成独立的 Basalt 和 Codex 配置，不修改已有目录")
parser.add_argument("model", type=Path, help="Q4 .basalt 权重文件")
parser.add_argument("out", type=Path, help="新建的配置目录")
parser.add_argument("--port", type=int, help="同步设置回环服务和 CLI 的端口")
parser.add_argument("--profile", choices=["daily", "h400", "z400", "v400", "ampere500", "800k", "1m"],
                    default="daily")
args = parser.parse_args()
model = args.model.expanduser().resolve()
if not model.is_file() or model.suffix != ".basalt":
    parser.error("找不到指定的 .basalt 权重")
if args.port is not None and not 1024 <= args.port <= 65535:
    parser.error("端口必须在 1024 和 65535 之间")
out = args.out.expanduser().resolve()
if out.exists():
    parser.error("目标目录已存在，请指定新的目录")
out.mkdir(parents=True, mode=0o700)
config = json.loads((configs / "engine.json").read_text())
models = config["models"]
for entry in models:
    entry["model"] = str(model)

profile = args.profile
paired = profile in ("h400", "z400", "v400")
capacity = profile in ("800k", "1m")
if paired:
    for entry in models:
        entry["seed"] = 20261228
    for entry in models[:2]:
        entry["expert-cache"] = 1132
    if profile == "v400":
        models[0]["conversation-cache-prefault-mib"] = 128
elif profile == "ampere500":
    models[0]["exp"] = config["engine"]["exp"] + ",ampere_500k=1"
    models[0]["conversation-cache-prefault-mib"] = 128
elif capacity:
    models[0].update({"alias": "capacity", "max-context": 884736 if profile == "800k" else 1048576})
    models = config["models"] = models[:1]
    config["engine"].update({"conversation-cache-mib": 256, "conversation-cache-prefault-mib": 0})
    config["server"]["port"] = 18082

if args.port is not None:
    config["server"]["port"] = args.port
(out / "qwen4.json").write_text(json.dumps(config, indent=2) + "\n")
print("引擎配置", out / "qwen4.json")
if profile == "1m":
    print("1M 实验仅生成服务端配置，使用独立端口 18082")
    raise SystemExit

home = out / "codex"
home.mkdir(mode=0o700)
provider = (configs / "provider.toml").read_text()
provider = provider.replace("127.0.0.1:8080", f"127.0.0.1:{config['server']['port']}")
if profile in ("z400", "v400"):
    provider = provider.replace('"X-Basalt-Compact" = "v1"', '"X-Basalt-Compact" = "v3"')
windows = [("", 500000, 400000 if paired else 450000), ("long400.", 475136, 420000), ("daily.", 266240, 220000)]
if profile == "800k":
    windows = [("", 868352, 815000)]
for entry, (prefix, window, threshold) in zip(models, windows, strict=True):
    catalog = json.loads((configs / "catalog.json").read_text())
    item = catalog["models"][0]
    item.update(slug=entry["alias"], context_window=window, max_context_window=entry["max-context"])
    labels = {500000: " 500K", 475136: " 400K", 266240: "", 868352: " 800K 实验"}
    item["display_name"] = "Qwen4 35B A3B · 本机" + labels[window]
    path = home / (prefix + "models.json")
    path.write_text(json.dumps(catalog, ensure_ascii=False, indent=2) + "\n")
    settings = (
        f'model_catalog_json = {json.dumps(str(path), ensure_ascii=False)}\n'
        f'model = "{entry["alias"]}"\n'
        f'model_context_window = {window}\n'
        f'model_auto_compact_token_limit = {threshold}\n'
    )
    (home / (prefix + "config.toml")).write_text(settings + (provider if not prefix else ""))
print("CODEX_HOME", home)
