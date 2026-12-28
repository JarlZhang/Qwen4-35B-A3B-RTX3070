#!/usr/bin/env bash
set -euo pipefail
if [[ $# != 2 ]]; then
    echo "用法: bash scripts/prepare.sh daily|handoff|ampere500|capacity 新目录" >&2
    exit 2
fi
root=$(cd "$(dirname "$0")/.." && pwd)
variant=$1
target=$2
tag=v0.11.0-ampere.2
commit=3c7a824a8379f064be0337824e4f35287141f5be
patches=("$root"/patches/daily/{01-zen2-sm86,02-session-kv,03-prefill-responses}.patch)
case "$variant" in
    daily) ;;
    handoff|ampere500) patches+=("$root/patches/experimental/$variant.patch") ;;
    capacity) patches+=("$root"/patches/experimental/{capacity,capacity-build}.patch) ;;
    *) echo "未知版本 $variant" >&2; exit 2 ;;
esac
if [[ -e "$target" || -L "$target" ]]; then
    echo "请指定尚不存在的目录，保留现有源码 $target" >&2
    exit 2
fi

git clone --depth 1 --branch "$tag" --single-branch -- https://github.com/dunkman/Basalt-Ampere.git "$target"
cd -- "$target"
if [[ $(git rev-parse HEAD) != "$commit" ]]; then
    echo "上游提交与锁定值不符，已停止应用补丁" >&2
    exit 1
fi
for patch in "${patches[@]}"; do
    echo "应用 ${patch##*/}"
    git apply --check "$patch"
    git apply "$patch"
done
git diff --check
printf '已准备 %s，目录 %s\n' "$variant" "$PWD"
