#!/usr/bin/env bash
# Сборка AppImage: PyInstaller onefile -> AppDir -> AppImage.
# Использование: ./scripts/build_appimage.sh [--skip-pyinstaller]
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

SKIP_PYINSTALLER=0
if [[ "${1:-}" == "--skip-pyinstaller" ]]; then
  SKIP_PYINSTALLER=1
fi

VERSION="$(python3 - <<'PY'
import tomllib

with open("pyproject.toml", "rb") as fh:
    print(tomllib.load(fh)["project"]["version"])
PY
)"
ARCH="x86_64"
OUTPUT="$ROOT/dist/sft_my-${VERSION}-${ARCH}.AppImage"

if [[ $SKIP_PYINSTALLER -eq 0 ]]; then
  echo "==> Сборка бинарника PyInstaller"
  if [[ -x "$ROOT/.venv/bin/pyinstaller" ]]; then
    PYI="$ROOT/.venv/bin/pyinstaller"
  else
    PYI="pyinstaller"
  fi
  "$PYI" --clean --noconfirm sft_my.spec
fi

if [[ ! -x "$ROOT/dist/sft_my" ]]; then
  echo "Ошибка: не найден dist/sft_my — сначала соберите бинарник" >&2
  exit 1
fi

echo "==> Подготовка AppDir"
APPDIR="$ROOT/build/appimage/sft_my.AppDir"
rm -rf "$APPDIR"
mkdir -p "$APPDIR/usr/bin" \
         "$APPDIR/usr/share/applications" \
         "$APPDIR/usr/share/icons/hicolor/512x512/apps"
cp "$ROOT/dist/sft_my" "$APPDIR/usr/bin/sft_my"
cp "$ROOT/packaging/sft_my.desktop" "$APPDIR/sft_my.desktop"
cp "$ROOT/packaging/sft_my.desktop" "$APPDIR/usr/share/applications/sft_my.desktop"
cp "$ROOT/assets/app.png" "$APPDIR/sft_my.png"
cp "$ROOT/assets/app.png" "$APPDIR/usr/share/icons/hicolor/512x512/apps/sft_my.png"
ln -s sft_my.png "$APPDIR/.DirIcon"
cat > "$APPDIR/AppRun" <<'EOF'
#!/bin/sh
HERE="$(dirname "$(readlink -f "${0}")")"
exec "$HERE/usr/bin/sft_my" "$@"
EOF
chmod +x "$APPDIR/AppRun"

echo "==> Поиск linuxdeploy"
LINUXDEPLOY="${LINUXDEPLOY:-$ROOT/tools/linuxdeploy-x86_64.AppImage}"
if [[ ! -x "$LINUXDEPLOY" ]]; then
  mkdir -p "$(dirname "$LINUXDEPLOY")"
  echo "Скачиваю linuxdeploy..."
  curl -fsSL -o "$LINUXDEPLOY" \
    "https://github.com/linuxdeploy/linuxdeploy/releases/download/continuous/linuxdeploy-x86_64.AppImage"
  chmod +x "$LINUXDEPLOY"
fi

WORKDIR="$(mktemp -d)"
trap 'rm -rf "$WORKDIR"' EXIT

echo "==> Распаковка linuxdeploy (appimagetool)"
(cd "$WORKDIR" && "$LINUXDEPLOY" --appimage-extract >/dev/null)

AIT="$WORKDIR/squashfs-root/plugins/linuxdeploy-plugin-appimage/usr/bin/appimagetool"
PREFIX="$WORKDIR/squashfs-root/plugins/linuxdeploy-plugin-appimage/appimagetool-prefix"
if [[ ! -x "$AIT" ]]; then
  echo "Ошибка: в linuxdeploy не найден appimagetool" >&2
  exit 1
fi

echo "==> Упаковка AppImage"
mkdir -p "$ROOT/dist"
export PATH="$PREFIX/usr/bin:$PATH"
export ARCH="$ARCH"
"$AIT" "$APPDIR" "$OUTPUT"
chmod +x "$OUTPUT"

echo "==> Готово: $OUTPUT"
