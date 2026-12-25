#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
for tool in swiftc python3 dsh; do
  command -v "$tool" >/dev/null || { echo "缺少 $tool" >&2; exit 1; }
done
python3 -I -c 'import sys; assert sys.version_info >= (3,9), "需要 Python 3.9+"'
dest="$HOME/.local/share/hfut-dsh"
bin="$HOME/.local/bin"
mkdir -p "$dest" "$bin"
swiftc Login.swift -o "$dest/hfut-login"
install -m 700 dsh-hfut "$dest/dsh-hfut"
target="$bin/dsh-hfut"
if [[ -e "$target" || -L "$target" ]]; then
  if ! grep -q '^# hfut-dsh managed launcher$' "$target"; then
    echo "$target 已存在，未覆盖。请先检查旧版安装。" >&2
    exit 1
  fi
fi
cat > "$target" <<'LAUNCH'
#!/bin/sh
# hfut-dsh managed launcher
exec python3 -I "$HOME/.local/share/hfut-dsh/dsh-hfut" "$@"
LAUNCH
chmod 700 "$target"
echo '安装完成。请运行 ~/.local/bin/dsh-hfut'
