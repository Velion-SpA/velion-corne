#!/usr/bin/env python3
"""Reset and verify the compiled keymap through VIA raw HID."""
import argparse
import sys
import time

VENDOR_ID = 0x4653
PRODUCT_ID = 0x0001
USAGE_PAGE = 0xFF60
REPORT_SIZE = 32
EXPECTED_LAYERS = 6
# Crkbd/rev1 matrix coordinates and QMK keycodes: LTs encode 0x4000 | layer<<8 | tap key.
# Checked coordinates correspond to entries in the six-layer compiled LAYOUT.
# Crkbd/rev1 maps the left/right inner thumbs to row/col 3/4 and 7/4.
EXPECTED_KEYS = {
    (0, 3, 4): 0x4468,  # LT(4, KC_F13)
    (0, 7, 4): 0x4569,  # LT(5, KC_F14)
    (2, 0, 0): 0x7C00,  # QK_BOOT
}
MAX_RESPONSE_READS = 8


class ViaError(RuntimeError):
    pass


def open_device(hid):
    matches = [d for d in hid.enumerate(VENDOR_ID, PRODUCT_ID)
               if d.get("usage_page") == USAGE_PAGE]
    if len(matches) != 1:
        raise ViaError(
            f"expected exactly one VIA raw HID device 4653:0001 "
            f"(usage page 0xFF60), found {len(matches)}; no keymap was changed"
        )
    device = hid.device()
    try:
        device.open_path(matches[0]["path"])
        device.set_nonblocking(False)
    except Exception:
        device.close()
        raise
    return device


def command(device, command_id, payload=b""):
    if len(payload) > REPORT_SIZE - 2:
        raise ViaError("VIA command payload is too large")
    report = (bytes([0, command_id]) + payload).ljust(REPORT_SIZE, b"\0")
    written = device.write(report)
    if written != REPORT_SIZE:
        raise ViaError(f"VIA write returned {written}, expected {REPORT_SIZE} bytes")
    timeout_ms = 6000 if command_id == 0x06 else 1500
    for _ in range(MAX_RESPONSE_READS):
        response = device.read(REPORT_SIZE, timeout_ms)
        if len(response) != REPORT_SIZE:
            raise ViaError(f"VIA command 0x{command_id:02x} timed out or returned {len(response)} bytes")
        # hidapi implementations return either the report ID or only the report body.
        offset = 1 if response[0] == 0 else 0
        response_id = response[offset]
        if response_id != command_id:
            continue  # Discard stale queued responses, but keep reads bounded.
        return response[offset + 1:]
    raise ViaError(f"VIA command 0x{command_id:02x} received no matching response after {MAX_RESPONSE_READS} reads")


def layer_count(device):
    data = command(device, 0x11)
    if not data:
        raise ViaError("VIA layer-count response was empty")
    return data[0]


def verify(device):
    count = layer_count(device)
    if count != EXPECTED_LAYERS:
        raise ViaError(f"layer count mismatch: keyboard has {count}, expected {EXPECTED_LAYERS}; keymap reset/firmware may not have taken effect")
    for (layer, row, col), expected in EXPECTED_KEYS.items():
        data = command(device, 0x04, bytes([layer, row, col]))
        if len(data) < 5:
            raise ViaError(f"VIA keycode response was too short at layer {layer}, row {row}, col {col}")
        actual = (data[3] << 8) | data[4]
        if actual != expected:
            raise ViaError(f"keymap mismatch at layer {layer}, row {row}, col {col}: got 0x{actual:04x}, expected 0x{expected:04x}")
    print(f"OK: VIA reports {count} layers and {len(EXPECTED_KEYS)} compiled keycodes")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", "--verify-only", action="store_true",
                        help="read and verify only; do not reset the VIA keymap")
    args = parser.parse_args()
    try:
        import hid
    except ImportError as exc:
        raise ViaError("Python package 'hid' (hidapi) is required; run: python3 -m venv .venv && .venv/bin/pip install hidapi") from exc
    device = open_device(hid)
    try:
        if not args.dry_run:
            count = layer_count(device)
            if count != EXPECTED_LAYERS:
                raise ViaError(f"refusing to reset VIA keymap: device has {count} layers, expected {EXPECTED_LAYERS}; old firmware/device left untouched")
            command(device, 0x06)
            time.sleep(0.25)
        verify(device)
    finally:
        device.close()


if __name__ == "__main__":
    try:
        main()
    except ViaError as exc:
        print(f"VIA keymap verification failed: {exc}", file=sys.stderr)
        sys.exit(1)
