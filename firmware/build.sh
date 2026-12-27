#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
qmk_dir="${HOME}/qmk_firmware"
# avr-gcc@8 is keg-only on Homebrew, so it is not on PATH by default.
if command -v brew >/dev/null 2>&1 && [[ -d "$(brew --prefix avr-gcc@8 2>/dev/null)/bin" ]]; then
    export PATH="$(brew --prefix avr-gcc@8)/bin:$PATH"
fi
dest="${qmk_dir}/keyboards/crkbd/keymaps/velion"
mkdir -p "$dest"
rsync -a "$root/firmware/velion/" "$dest/"
if [[ -f "$root/oled/velion_anim.h" ]]; then
    cp "$root/oled/velion_anim.h" "$dest/velion_anim.h"
else
    cp "$root/firmware/stub/velion_anim.h" "$dest/velion_anim.h"
fi
cd "$qmk_dir"
qmk compile -kb crkbd/rev1 -km velion
