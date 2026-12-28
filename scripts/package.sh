#!/usr/bin/env bash
set -euo pipefail
if [[ $# != 3 ]]; then
    echo "Usage: bash scripts/package.sh ENGINE_DIR CUDA_LICENSE NEW_OUTPUT_DIR" >&2
    exit 2
fi
root=$(cd "$(dirname "$0")/.." && pwd -P)
engine=$(realpath "$1")
license=$(realpath "$2")
out=$(realpath -m "$3")
name=qwen4-35b-a3b-rtx3070-v0.2.0-linux-x86_64-sm86
[[ $(git -C "$engine" rev-parse HEAD) == 3c7a824a8379f064be0337824e4f35287141f5be ]]
if readelf -d "$engine/bin/basalt" | grep -E 'RPATH|RUNPATH'; then
    echo 'Rebuild with -DBASALT_CUDA_RUNPATH=OFF' >&2
    exit 1
fi
mkdir "$out"
pkg="$out/$name"
mkdir -p "$pkg"/{bin,configs,scripts,LICENSES}
cd "$engine"
# 只拷贝文本推理服务依赖的已跟踪文件，排除测试、缓存和用户数据。
git ls-files -z -- serve ':!serve/tests/**' data/profiles data/draft-vocab data/flags.toml data/min-driver.txt tools/tokenizer.py tools/model_file.py tools/migrations/config_v1_to_v2.py pyproject.toml uv.lock | xargs -0 cp --parents -t "$pkg"
for exe in basalt basalt-device; do
    strip --strip-unneeded -o "$pkg/bin/$exe" "bin/$exe"
    chmod 755 "$pkg/bin/$exe"
    if grep -aqE '/home/|/mnt/|/Users/' "$pkg/bin/$exe"; then
        echo "Host paths found / 发现构建机路径 $exe" >&2
        exit 1
    fi
done
cd "$root"
cp LICENSE THIRD_PARTY_LICENSES NOTICE.md NOTICE.zh-CN.md "$pkg"
cp docs/BINARY.md "$pkg/README.md"
cp LICENSES/Basalt-MIT.txt "$pkg/LICENSES"
cp "$license" "$pkg/LICENSES/NVIDIA-CUDA.txt"
cp configs/{engine.json,catalog.json,model.sha256,provider.toml,cublas.txt} "$pkg/configs/"
cp scripts/configure.py "$pkg/scripts/"
install -m755 scripts/start.sh "$pkg/start.sh"
cd "$out"
tar --sort=name --owner=0 --group=0 --numeric-owner --mtime=@0 --mode='u+rwX,go+rX,go-w' -cf - "$name" | xz -T4 -6 > "$name.tar.xz"
sha256sum "$name.tar.xz" > SHA256SUMS
cat SHA256SUMS
