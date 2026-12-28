#!/usr/bin/env bash
set -euo pipefail
umask 077
name=qwen4-35b-a3b-rtx3070-v0.2.0-linux-x86_64-sm86
sha=7f59877494f9614805fe9f89364687f73e9879dd3da87344e3718b0836e03ca9
base="${XDG_DATA_HOME:-$HOME/.local/share}/qwen4-rtx3070"
url="https://github.com/JarlZhang/Qwen4-35B-A3B-RTX3070/releases/download/v0.2.0"
if [[ $(uname -sm) != "Linux x86_64" ]]; then
    echo "Run in Ubuntu 24.04 x86-64 / 请在 Ubuntu 24.04 x86-64 里运行。" >&2
    exit 1
fi
for tool in curl xz tar sha256sum python3.12; do
    command -v "$tool" >/dev/null || { echo "Missing / 缺少 $tool" >&2; exit 1; }
done
mkdir -p "$base"
if [[ ! -d $base/$name ]]; then
    archive="${QWEN_ARCHIVE:-$base/$name.tar.xz}"
    if [[ -z ${QWEN_ARCHIVE:-} && ! -f $archive ]]; then
        curl --proto '=https' --proto-redir '=https' --retry 3 -fL -C - -o "$archive.part" "$url/$name.tar.xz"
        printf '%s  %s\n' "$sha" "$archive.part" | sha256sum -c -
        mv -nT -- "$archive.part" "$archive"
    fi
    printf '%s  %s\n' "$sha" "$archive" | sha256sum -c -
    # 先在同一文件系统的临时目录解包，完整成功后再启用。
    temp=$(mktemp -d "$base/unpack.XXXXXXXX")
    tar --no-same-owner -xJf "$archive" -C "$temp"
    mv -nT -- "$temp/$name" "$base/$name"
    rmdir -- "$temp"
fi
printf 'Launcher / 启动程序  %s\n' "$base/$name/start.sh"
exec bash "$base/$name/start.sh" "$@"
