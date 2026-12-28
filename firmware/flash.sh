#!/usr/bin/env bash
set -euo pipefail

qmk_dir="${HOME}/qmk_firmware"
script_dir="$(cd "$(dirname "$0")" && pwd)"
if [[ ! -d "$qmk_dir" ]]; then
    echo "QMK checkout not found: $qmk_dir" >&2
    exit 1
fi
reset_script="$script_dir/reset_via_keymap.py"
if [[ ! -f "$reset_script" ]]; then
    echo "VIA reset script not found: $reset_script" >&2
    exit 1
fi

# Python with the hidapi package: $CORNE_PYTHON, else the repo's .venv, else python3.
# Create the venv once with: python3 -m venv .venv && .venv/bin/pip install hidapi
repo_root="$(cd "$script_dir/.." && pwd)"
python_bin="python3"
python_args=()
if [[ -n "${CORNE_PYTHON:-}" ]]; then
    python_bin="$CORNE_PYTHON"
elif [[ -x "$repo_root/.venv/bin/python" ]]; then
    python_bin="$repo_root/.venv/bin/python"
    python_args=(-I)
fi
if ! "$python_bin" "${python_args[@]}" -c 'import hid' >/dev/null 2>&1; then
    echo "Python package 'hid' (hidapi) is required for the VIA reset; run: python3 -m venv .venv && .venv/bin/pip install hidapi" >&2
    exit 1
fi

# avr-gcc@8 is keg-only on Homebrew, so put its binaries on PATH.
if command -v brew >/dev/null 2>&1; then
    avr_bin="$(brew --prefix avr-gcc@8 2>/dev/null || true)/bin"
    if [[ -d "$avr_bin" ]]; then
        export PATH="$avr_bin:$PATH"
    fi
fi

cd "$qmk_dir"
qmk compile -kb crkbd/rev1 -km velion >/dev/null
hex="$qmk_dir/crkbd_rev1_velion.hex"
[[ -f "$hex" ]] || { echo "Compiled firmware not found: $hex" >&2; exit 1; }

# Wait only for a NEW Caterina serial port (QMK's generic loop accepts any new
# /dev/tty*, which can be a terminal pseudo-tty and makes avrdude fail).
# A single reset tap opens the bootloader for under a second: if the port
# vanishes before avrdude opens it, keep waiting for the next attempt.
shopt -s nullglob
echo "Waiting for the Caterina bootloader - double-tap reset or press BOOT now (Ctrl+C to cancel)"
while true; do
    before=" $(echo /dev/cu.usbmodem*) "
    port=""
    while [[ -z "$port" ]]; do
        sleep 0.1
        for candidate in /dev/cu.usbmodem*; do
            [[ "$before" == *" $candidate "* ]] || { port="$candidate"; break; }
        done
        # Ports that disappeared must count as new if they come back.
        [[ -n "$port" ]] || before=" $(echo /dev/cu.usbmodem*) "
    done
    echo "Bootloader port: $port"
    sleep 0.2
    if avrdude -p atmega32u4 -c avr109 -P "$port" -U "flash:w:$hex:i"; then
        break
    fi
    if [[ -e "$port" ]]; then
        echo "avrdude failed with the bootloader still open" >&2
        exit 1
    fi
    echo "The bootloader closed before flashing; double-tap reset again (quickly)."
done

# Wait for the flashed keyboard's VIA raw-HID interface to return after USB re-enumeration.
"$python_bin" "${python_args[@]}" - "$reset_script" <<'PY'
import sys, time
import hid
vid, pid, usage = 0x4653, 0x0001, 0xFF60
script = sys.argv[1]
deadline = time.monotonic() + 60
while time.monotonic() < deadline:
    if any(d.get("usage_page") == usage for d in hid.enumerate(vid, pid)):
        break
    time.sleep(0.5)
else:
    print("USB re-enumeration timed out waiting for VIA device 4653:0001", file=sys.stderr)
    sys.exit(1)
PY
"$python_bin" "${python_args[@]}" "$reset_script"
