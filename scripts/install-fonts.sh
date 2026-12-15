#!/usr/bin/env bash
# Replace the system-wide SN Pro install with the slashed-zero fonts from this repo.
#
# - Backs up the current install directory to a timestamped .tar.gz first
# - Removes the old files, then installs every font in fonts/ (otf, ttf,
#   variable ttf, woff2)
# - Rebuilds the fontconfig cache
#
# Usage: scripts/install-fonts.sh [--dry-run]
#   FONT_DIR=/some/dir   install dir (default: /usr/share/fonts/SNPro)
#   BACKUP_DIR=/some/dir where the backup goes (default: $HOME)
set -euo pipefail

FONT_DIR="${FONT_DIR:-/usr/share/fonts/SNPro}"
BACKUP_DIR="${BACKUP_DIR:-$HOME}"
REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SRC_DIR="$REPO_DIR/fonts"

DRY_RUN=0
if [[ "${1:-}" == "--dry-run" ]]; then
    DRY_RUN=1
elif [[ $# -gt 0 ]]; then
    echo "Usage: $0 [--dry-run]" >&2
    exit 2
fi

run() {
    if (( DRY_RUN )); then
        printf '[dry-run]'; printf ' %q' "$@"; printf '\n'
    else
        "$@"
    fi
}

# Use sudo only when the target is not writable by the current user
SUDO=()
target_parent="$FONT_DIR"
[[ -d "$target_parent" ]] || target_parent="$(dirname "$FONT_DIR")"
if [[ ! -w "$target_parent" ]]; then
    SUDO=(sudo)
fi

mapfile -t NEW_FONTS < <(find "$SRC_DIR" -type f \( -name '*.otf' -o -name '*.ttf' -o -name '*.woff2' \) | sort)
if (( ${#NEW_FONTS[@]} == 0 )); then
    echo "No fonts found in $SRC_DIR" >&2
    exit 1
fi

echo "Source:  $SRC_DIR (${#NEW_FONTS[@]} files)"
echo "Target:  $FONT_DIR"

# 1. Back up the current install
if [[ -d "$FONT_DIR" ]]; then
    backup="$BACKUP_DIR/SNPro-backup-$(date +%Y%m%d-%H%M%S).tar.gz"
    echo "Backup:  $backup"
    run tar -czf "$backup" -C "$(dirname "$FONT_DIR")" "$(basename "$FONT_DIR")"

    # 2. Remove the old files (only inside FONT_DIR)
    echo "Removing old files from $FONT_DIR"
    run "${SUDO[@]}" find "$FONT_DIR" -mindepth 1 -delete
else
    echo "No existing install found; nothing to back up"
    run "${SUDO[@]}" mkdir -p "$FONT_DIR"
fi

# 3. Install the new fonts and the license
echo "Installing ${#NEW_FONTS[@]} font files"
run "${SUDO[@]}" install -m 644 "${NEW_FONTS[@]}" "$FONT_DIR/"
run "${SUDO[@]}" install -m 644 "$REPO_DIR/OFL.txt" "$FONT_DIR/"

# 4. Refresh the font cache
echo "Rebuilding font cache"
run "${SUDO[@]}" fc-cache -f "$FONT_DIR"

if (( ! DRY_RUN )); then
    echo
    echo "Installed:"
    fc-list : family style file | grep -F "$FONT_DIR" | sort | sed 's/^/  /'
fi
echo "Done. Restart running apps to pick up the new fonts."
