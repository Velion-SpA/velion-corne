"""Host-side behavioral tests of the actual VIA callback, compiled with a fake clock."""
import ctypes
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class ProtocolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source = (ROOT / "firmware/velion/keymap.c").read_text()
        match = re.search(r"// HOST_STATUS_BEGIN\n(.*?)// HOST_STATUS_END", source, re.S)
        # Before implementation QMK's weak callback rejects every value.
        code = match.group(1) if match else '''
        typedef struct { uint8_t hour, minute, second, cpu, ram, media, length, seen; char text[48]; uint32_t time_at, last_at; } host_status_t;
        static host_status_t host_status;
        void via_custom_value_command_kb(uint8_t *data, uint8_t length) { (void)length; data[0] = id_unhandled; }
        static bool host_present(void) { return false; }
        static uint16_t host_minutes(void) { return 0; }
        '''
        harness = '''
#include <stdint.h>
#include <stdbool.h>
#include <string.h>
enum { id_custom_set_value=7, id_custom_channel=0, id_unhandled=255 };
static uint32_t now;
static uint32_t timer_read32(void) { return now; }
static uint32_t timer_elapsed32(uint32_t then) { return now - then; }
''' + code + '''
void reset_status(void) { memset(&host_status, 0, sizeof(host_status)); now=0; }
void set_now(uint32_t value) { now=value; }
int present(void) { return host_present(); }
int minutes(void) { return host_minutes(); }
int field(int i) { switch(i) { case 0:return host_status.cpu; case 1:return host_status.ram; case 2:return host_status.media; case 3:return host_status.length; default:return host_status.text[i-4]; } }
'''
        cls.temp = tempfile.TemporaryDirectory()
        path = Path(cls.temp.name)
        (path / "harness.c").write_text(harness)
        subprocess.run(["cc", "-std=c99", "-shared", "-fPIC", str(path / "harness.c"), "-o", str(path / "harness.so")], check=True, capture_output=True)
        cls.lib = ctypes.CDLL(str(path / "harness.so"))
        cls.lib.via_custom_value_command_kb.argtypes = [ctypes.POINTER(ctypes.c_uint8), ctypes.c_uint8]
        cls.lib.set_now.argtypes = [ctypes.c_uint32]

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def setUp(self):
        self.lib.reset_status()

    def send(self, values, length=32):
        raw = list(values) + [0] * (32 - len(values))
        data = (ctypes.c_uint8 * 32)(*raw)
        self.lib.via_custom_value_command_kb(data, length)
        return list(data)

    def test_values_echo_and_expiry(self):
        for packet in ([7,0,1,23,59,58], [7,0,2,100], [7,0,3,47], [7,0,4,2]):
            self.assertEqual(self.send(packet), list(packet) + [0] * (32-len(packet)))
        self.assertEqual([self.lib.field(i) for i in range(3)], [100,47,2])
        self.assertEqual(self.lib.minutes(), 23*60+59)
        self.lib.set_now(2000)
        self.assertEqual(self.lib.minutes(), 0)
        self.lib.set_now(9999)
        self.assertEqual(self.lib.present(), 1)
        self.lib.set_now(10000)
        self.assertEqual(self.lib.present(), 0)

    def test_chunks_commit_and_bounds(self):
        for packet in ([7,0,5,0,5,*b'HELLO'], [7,0,5,5,2,*b'!?'], [7,0,6,7]):
            self.assertEqual(self.send(packet)[0], 7)
        self.assertEqual(self.lib.field(3), 7)
        self.assertEqual(bytes(self.lib.field(i+4) for i in range(7)), b'HELLO!?')
        before = [self.lib.field(i) for i in range(52)]
        for packet, length in [([7,0,5,47,2,65,66],32), ([7,0,5,0,27],32), ([7,0,5,0,3,65],6), ([7,0,5,0,1,255],32), ([7,0,6,49],32)]:
            self.assertEqual(self.send(packet,length)[0], 255)
            self.assertEqual([self.lib.field(i) for i in range(52)], before)

    def test_maximum_chunks_and_timer_rollover(self):
        self.lib.set_now(0xfffffff0)
        self.assertEqual(self.send([7,0,1,12,34,59])[0],7)
        self.assertEqual(self.send([7,0,5,0,26,*b'A'*26])[0],7)
        self.assertEqual(self.send([7,0,5,26,22,*b'B'*22])[0],7)
        self.assertEqual(self.send([7,0,6,48])[0],7)
        self.assertEqual(self.lib.field(3),48)
        self.assertEqual(bytes(self.lib.field(i+4) for i in range(48)), b'A'*26+b'B'*22)
        self.lib.set_now(984)
        self.assertEqual(self.lib.minutes(), 12*60+35)
        self.assertEqual(self.lib.present(),1)
        self.lib.set_now(9984)
        self.assertEqual(self.lib.present(),0)
        self.assertEqual(self.send([7,0,6,0])[0],7)
        self.assertEqual(self.lib.field(3),0)

    def test_bad_reports_are_unhandled_and_do_not_refresh(self):
        self.assertEqual(self.send([7,0,2,42])[0],7)
        self.lib.set_now(9999)
        for packet, length in [([8,0,2,42],32), ([7,9,2,42],32), ([7,0,99],32), ([7,0,1,24,0,0],32), ([7,0,1,1,60,0],32), ([7,0,1,1,0,60],32), ([7,0,2,101],32), ([7,0,3,101],32), ([7,0,4,3],32), ([7,0,2],3)]:
            out=self.send(packet,length)
            self.assertEqual(out[0],255)
            self.assertEqual(out[1:], list(packet)[1:] + [0] * (32-len(packet)))
            self.assertEqual(self.lib.field(0),42)
        self.lib.set_now(10000)
        self.assertEqual(self.lib.present(),0)


if __name__ == '__main__':
    unittest.main()
