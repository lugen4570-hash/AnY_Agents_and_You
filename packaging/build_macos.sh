#!/bin/bash
# Build natively by default. macOS can target either slice of universal2 Python.
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ "$(uname -s)" != Darwin ]]; then echo '请在 macOS 上构建。' >&2; exit 1; fi
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:/Library/Frameworks/Python.framework/Versions/Current/bin:${PATH:-/usr/bin:/bin}"
python=''
for candidate in "${ANY_MACOS_BUILD_PYTHON:-}" "$(command -v python3 || true)" /opt/homebrew/bin/python3 /usr/local/bin/python3 \
    /Library/Frameworks/Python.framework/Versions/Current/bin/python3 /usr/bin/python3; do
  if [[ -x "$candidate" ]] && "$candidate" -c 'import sys; raise SystemExit(sys.version_info < (3, 11))'; then
    python=$candidate
    break
  fi
done
if [[ -z "$python" ]]; then
  echo '请先安装 macOS 版 Python 3.11 或更新版本：https://www.python.org/downloads/macos/' >&2
  exit 1
fi
arch="${ANY_MACOS_TARGET_ARCH:-$("$python" -c 'import platform; print(platform.machine())')}"
case "$arch" in
  arm64|x86_64) ;;
  *) echo "Unsupported macOS build architecture: $arch" >&2; exit 1 ;;
esac
lipo "$python" -verify_arch "$arch"

echo '正在准备桌面构建环境，首次构建需要联网下载 Python 依赖…'
"$python" -m venv .venv-macos-build
python="$PWD/.venv-macos-build/bin/python"
"$python" -m pip install 'pyinstaller>=6'
"$python" -m bridge.member_package
"$python" -m PyInstaller --noconfirm --clean --onefile --name AnYCore --target-arch "$arch" \
  --add-data 'index.html:.' --add-data 'static:static' --add-data 'bridge/presets:bridge/presets' \
  --add-data 'bridge/catalog:bridge/catalog' --add-data 'bridge/version.py:bridge' \
  --hidden-import bridge_boot --hidden-import bridge.web --hidden-import bridge.acp --hidden-import bridge.discovery \
  --hidden-import bridge.conn_settings --hidden-import bridge.mcp_stdio \
  --hidden-import sqlite3 --hidden-import html.parser --hidden-import xml.etree.ElementTree \
  --hidden-import zipfile --hidden-import tarfile --hidden-import asyncio --hidden-import concurrent.futures \
  --hidden-import csv --hidden-import hmac --hidden-import secrets --hidden-import mimetypes roundtable.py
if [[ "${1:-}" == --core-only ]]; then exit 0; fi
"$python" -m pip install 'pywebview>=5.3'
icon_args=()
if [[ -f roundtable.icns ]]; then
  icon_args=(--icon roundtable.icns)
fi
"$python" -m PyInstaller --noconfirm --clean --windowed --onedir --name AnY --target-arch "$arch" \
  "${icon_args[@]}" \
  --osx-bundle-identifier com.any.desktop --collect-all webview desktop_launcher.py
cp dist/AnYCore dist/AnY.app/Contents/MacOS/AnYCore
version=$("$python" -c 'import tomllib; print(tomllib.load(open("pyproject.toml", "rb"))["project"]["version"])')
"$python" - "$version" <<'PY'
import plistlib
from pathlib import Path
import sys

path = Path("dist/AnY.app/Contents/Info.plist")
info = plistlib.loads(path.read_bytes())
info.update(CFBundleShortVersionString=sys.argv[1], CFBundleVersion=sys.argv[1], CFBundleDisplayName="AnY")
path.write_bytes(plistlib.dumps(info))
PY
codesign --force --deep --sign - dist/AnY.app
codesign --verify --deep --strict dist/AnY.app
ditto -c -k --sequesterRsrc --keepParent dist/AnY.app "dist/AnY-${version}-macOS-${arch}.zip"
dmg_stage=$(mktemp -d "${TMPDIR:-/tmp}/any-dmg-XXXXXX")
trap 'rm -rf "$dmg_stage"' EXIT
ditto dist/AnY.app "$dmg_stage/AnY.app"
ln -s /Applications "$dmg_stage/Applications"
dmg_path="dist/AnY-${version}-macOS-${arch}.dmg"
hdiutil create -volname "AnY ${version}" -srcfolder "$dmg_stage" -ov -format UDZO "$dmg_path"
hdiutil verify "$dmg_path"
(cd dist && shasum -a 256 "AnY-${version}-macOS-${arch}.zip" "${dmg_path##*/}") > "dist/SHA256SUMS-macOS-${arch}.txt"
echo "构建完成：$PWD/dist/AnY.app"
echo "应用压缩包：$PWD/dist/AnY-${version}-macOS-${arch}.zip"
echo "安装镜像：$PWD/$dmg_path"
