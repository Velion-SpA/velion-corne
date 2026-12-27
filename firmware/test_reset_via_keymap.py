"""Focused, dependency-free tests for VIA keymap safety checks."""
import contextlib
import importlib.util
import io
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

MODULE_PATH = Path(__file__).with_name("reset_via_keymap.py")
spec = importlib.util.spec_from_file_location("reset_via_keymap", MODULE_PATH)
via = importlib.util.module_from_spec(spec)
spec.loader.exec_module(via)


class FakeDevice:
    def __init__(self, layers=6, stale_before=None):
        self.layers = layers
        self.writes = []
        self.reads = []
        self.closed = False
        self.stale_before = stale_before or {}
        self.pending = []

    def open_path(self, path):
        self.path = path

    def set_nonblocking(self, value):
        self.nonblocking = value

    def write(self, report):
        self.writes.append(report)
        command_id = report[1]
        if command_id in self.stale_before:
            self.pending.append(self._response(self.stale_before[command_id]))
        if command_id == 0x11:
            response = self._response(command_id)
            response[2] = self.layers
        elif command_id == 0x04:
            layer, row, col = report[2:5]
            response = self._response(command_id)
            value = via.EXPECTED_KEYS.get((layer, row, col), 0)
            response[5], response[6] = value >> 8, value & 0xFF
        else:
            response = self._response(command_id)
        self.pending.append(response)
        return len(report)

    @staticmethod
    def _response(command_id):
        return bytearray([0, command_id] + [0] * 30)

    def read(self, size, timeout):
        self.reads.append(timeout)
        return bytes(self.pending.pop(0)) if self.pending else b""

    def close(self):
        self.closed = True


class FakeHid:
    def __init__(self, devices):
        self.devices = devices
        self.opened = []

    def enumerate(self, vendor, product):
        return [{"usage_page": via.USAGE_PAGE, "path": str(i)}
                for i in range(len(self.devices))]

    def device(self):
        device = self.devices[len(self.opened)]
        self.opened.append(device)
        return device


class ResetViaKeymapTests(unittest.TestCase):
    def run_main(self, hid, *args):
        output = io.StringIO()
        with patch.dict(sys.modules, {"hid": hid}), patch.object(sys, "argv", [str(MODULE_PATH), *args]), contextlib.redirect_stdout(output):
            via.main()
        return output.getvalue()

    def test_no_device_errors_without_write(self):
        with self.assertRaisesRegex(via.ViaError, "found 0; no keymap was changed"):
            via.open_device(FakeHid([]))

    def test_two_devices_error_without_write(self):
        hid = FakeHid([FakeDevice(), FakeDevice()])
        with self.assertRaisesRegex(via.ViaError, "found 2; no keymap was changed"):
            via.open_device(hid)
        self.assertEqual(hid.opened, [])

    def test_old_firmware_is_not_reset(self):
        device = FakeDevice(layers=4)
        with self.assertRaisesRegex(via.ViaError, "refusing to reset.*4 layers"):
            self.run_main(FakeHid([device]))
        self.assertNotIn(0x06, [report[1] for report in device.writes])
        self.assertTrue(device.closed)

    def test_new_firmware_resets_then_verifies(self):
        device = FakeDevice()
        output = self.run_main(FakeHid([device]))
        commands = [report[1] for report in device.writes]
        self.assertEqual(commands.count(0x06), 1)
        self.assertEqual(commands[0:2], [0x11, 0x06])
        self.assertIn("OK: VIA reports 6 layers", output)
        self.assertIn(6000, device.reads)

    def test_stale_response_is_drained(self):
        device = FakeDevice(stale_before={0x11: 0x04})
        self.assertEqual(via.layer_count(via.open_device(FakeHid([device]))), 6)

    def test_verify_only_never_sends_reset(self):
        device = FakeDevice()
        output = self.run_main(FakeHid([device]), "--verify-only")
        self.assertNotIn(0x06, [report[1] for report in device.writes])
        self.assertIn("OK: VIA reports 6 layers", output)


if __name__ == "__main__":
    unittest.main()
