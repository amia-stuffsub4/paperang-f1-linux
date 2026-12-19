#!/bin/sh
set -eu
cd "$(dirname "$0")"
lib="$HOME/.local/share/paperang-f1-linux"
bin="$HOME/.local/bin"
apps="$HOME/.local/share/applications"
cmd="$bin/paperang-f1"
entry="$apps/paperang-f1-linux.desktop"
if [ "$(id -u)" = 0 ]; then echo '请用普通用户安装，无需 sudo。' >&2; exit 1; fi
if [ "${1:-}" = "--deps" ]; then
    sudo apt-get install python3 python3-pil python3-gi gir1.2-gtk-4.0 python3-dbus avahi-daemon poppler-utils fonts-dejavu-core bluez
elif [ "$#" -ne 0 ]; then
    echo '用法：sh install.sh [--deps]' >&2
    exit 1
fi
/usr/bin/python3 - <<'PY' || { echo "缺少依赖，请查看 README.md" >&2; exit 1; }
import sys, gi, dbus
from PIL import Image, ImageFont, ImageOps
gi.require_version("Gtk","4.0")
from gi.repository import Gtk, Gdk
assert sys.version_info >= (3,10) and Gtk.get_minor_version() >= 6
ImageFont.truetype("DejaVuSans.ttf", 16)
PY
command -v pdftoppm >/dev/null || { echo '需要 poppler-utils' >&2; exit 1; }
if [ ! -f "$lib/.managed-f1" ]; then
    for file in "$cmd" "$entry" "$lib"; do
        if [ -e "$file" ] || [ -L "$file" ]; then echo "存在同名文件，已停止安装：$file" >&2; exit 1; fi
    done
fi
mkdir -p "$lib" "$bin" "$apps"
touch "$lib/.managed-f1"
install -m 644 f1.py discovery.py raster.py printer.py README.md LICENSE "$lib/"
install -m 755 uninstall.sh "$lib/"
cat >"$cmd" <<'EOF'
#!/bin/sh
# paperang-f1-linux launcher
exec /usr/bin/python3 -B "$HOME/.local/share/paperang-f1-linux/f1.py" "$@"
EOF
chmod 755 "$cmd"
/usr/bin/python3 - "$entry" "$cmd" <<'PY'
import sys
from pathlib import Path
exe = sys.argv[2].replace('%','%%')
for c in ['\\', '"', chr(36), '`']:
    exe = exe.replace(c, '\\'+c)
exe = exe.replace('\\','\\\\')
Path(sys.argv[1]).write_text(f"""[Desktop Entry]
Type=Application
Name=Paperang F1 Linux
Name[zh_CN]=喵喵机 F1 Linux
Exec="{exe}"
Icon=printer
Terminal=false
Categories=Utility;
X-Paperang-F1-Linux=true
""")
PY
echo "安装完成。启动命令：$cmd"
