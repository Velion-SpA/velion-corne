import unittest
from host import velion_corne_host as host


class FakeDevice:
    def __init__(self, replies=None, fail=False):
        self.writes = []
        self.replies = list(replies or [])
        self.fail = fail
        self.closed = False

    def write(self, data):
        self.writes.append(bytes(data))
        if self.fail:
            raise OSError('unplugged')
        return 1  # macOS hidapi may return any positive count

    def read(self, size, timeout):
        return self.replies.pop(0) if self.replies else list(self.writes[-1][1:])

    def close(self):
        self.closed = True

    def open_path(self, path):
        pass

    def set_nonblocking(self, value):
        pass


class FakeHid:
    def __init__(self, devices):
        self.devices = iter(devices)

    def enumerate(self, vendor, product):
        return [{'usage_page': 0xff60, 'path': b'via'}]

    def device(self):
        return next(self.devices)


class ProtocolTests(unittest.TestCase):
    def test_exact_packets(self):
        for value, data in [(1, bytes([12, 34, 56])), (2, b'\x64'),
                            (3, b'\x32'), (4, b'\x02'),
                            (5, b'\x00\x03abc'), (6, b'\x03')]:
            with self.subTest(value=value):
                self.assertEqual(host.packet(value, data),
                                 (b'\x00\x07\x00' + bytes([value]) + data).ljust(33, b'\0'))

    def test_media_chunk_and_commit(self):
        packets = host.media_packets('x' * 48)
        self.assertEqual(packets, [host.packet(5, b'\x00\x1a' + b'x' * 26),
                                   host.packet(5, b'\x1a\x16' + b'x' * 22),
                                   host.packet(6, b'\x30')])
        self.assertEqual(host.media_packets('niño - canción'),
                         [host.packet(5, b'\x00\x0enino - cancion'), host.packet(6, b'\x0e')])

    def test_cpu_delta(self):
        self.assertEqual(host.cpu_percent((10, 20, 30, 40), (20, 40, 60, 80)), 70)
        self.assertEqual(host.cpu_percent((1, 1, 1, 1), (1, 1, 1, 1)), 0)

    def test_reconnect_after_write_error(self):
        broken, working = FakeDevice(fail=True), FakeDevice()
        client = host.Client(FakeHid([broken, working]))
        self.assertFalse(client.send(host.packet(2, b'\x01')))
        self.assertTrue(broken.closed)
        self.assertTrue(client.send(host.packet(2, b'\x02')))
        self.assertEqual(len(working.writes), 1)

    def test_unhandled_reply(self):
        device = FakeDevice(replies=[[0xff] + [0] * 31])
        second = FakeDevice(replies=[[0xff] + [0] * 31])
        client = host.Client(FakeHid([device, second]))
        with self.assertLogs('velion', level='WARNING') as logs:
            self.assertFalse(client.send(host.packet(1, b'\x01\x02\x03')))
            self.assertFalse(client.send(host.packet(1, b'\x01\x02\x03')))
        self.assertEqual(len(logs.output), 1)
        self.assertIn('firmware', logs.output[0])
        self.assertTrue(device.closed)
        self.assertTrue(second.closed)

    def test_only_custom_set_writes(self):
        device = FakeDevice()
        client = host.Client(FakeHid([device]))
        reports = [host.packet(1, b'\x01\x02\x03'), host.packet(2, b'\x01'),
                   host.packet(3, b'\x02'), host.packet(4, b'\x01')] + host.media_packets('a')
        for report in reports:
            self.assertTrue(client.send(report))
        self.assertTrue(all(len(r) == 33 and r[:3] == b'\x00\x07\x00' for r in device.writes))
        with self.assertRaises(ValueError):
            client.send(b'\0\x04' + bytes(31))


if __name__ == '__main__':
    unittest.main()
