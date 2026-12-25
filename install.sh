#!/usr/bin/env bash
# Copies the kit into a Claude Code folder. Never deletes: anything replaced is moved to a backup.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
target="${HOME}/.claude"; dry=0; remove=0
usage() { cat <<USAGE
Usage: ./install.sh [--project DIR] [--dry-run] [--uninstall]
  (no option)     install for your user (~/.claude)
  --project DIR   install into DIR/.claude
  --dry-run       show what would happen
  --uninstall     move the kit's files into a backup folder
USAGE
}
while [ $# -gt 0 ]; do
  case "$1" in
    --project) [ -n "${2:-}" ] && [ -d "$2" ] || { echo "--project needs an existing folder" >&2; exit 2; }
               target="$(cd "$2" && pwd)/.claude"; shift 2 ;;
    --dry-run) dry=1; shift ;;
    --uninstall) remove=1; shift ;;
    -h|--help) usage; exit 0 ;;
    *) usage >&2; exit 2 ;;
  esac
done
backup="$target/backup-gltf-kit/$(date +%Y%m%d-%H%M%S)-$$"
run() { if [ "$dry" = 1 ]; then echo "would: $*"; else "$@"; fi; }
count=0
for src in "$here"/skills/* "$here"/agents/*.md "$here"/commands/*.md; do
  rel="${src#"$here"/}"; dest="$target/$rel"
  if [ -e "$dest" ] || [ -L "$dest" ]; then
    if [ "$remove" = 0 ] && diff -rq -x __pycache__ "$src" "$dest" >/dev/null 2>&1; then continue; fi
    run mkdir -p "$backup/$(dirname "$rel")"; run mv "$dest" "$backup/$rel"
  elif [ "$remove" = 1 ]; then continue
  fi
  if [ "$remove" = 0 ]; then run mkdir -p "$(dirname "$dest")"; run cp -R "$src" "$dest"; fi
  count=$((count+1))
done
if [ "$remove" = 1 ]; then echo "Removed $count items from $target"
else echo "Installed or updated $count items in $target"; fi
[ -d "$backup" ] && echo "Previous versions: $backup"
command -v python3 >/dev/null 2>&1 || echo "Note: the helper scripts need Python 3."
[ "$remove" = 1 ] || echo "Restart Claude Code, then try /learn-game inside a game project."
