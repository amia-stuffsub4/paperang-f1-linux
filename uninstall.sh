#!/bin/sh
set -eu
lib="$HOME/.local/share/paperang-f1-linux"
cmd="$HOME/.local/bin/paperang-f1"
entry="$HOME/.local/share/applications/paperang-f1-linux.desktop"
[ -f "$lib/.managed-f1" ] || { echo '未检测到本脚本安装的版本'; exit 0; }
if grep -q '^# paperang-f1-linux launcher$' "$cmd" 2>/dev/null; then rm -f "$cmd"; fi
if grep -q '^X-Paperang-F1-Linux=true$' "$entry" 2>/dev/null; then rm -f "$entry"; fi
for f in f1.py discovery.py raster.py printer.py README.md LICENSE .managed-f1 uninstall.sh; do
    rm -f "$lib/$f"
done
rmdir "$lib" 2>/dev/null || true
echo '已卸载，保留系统依赖。'
