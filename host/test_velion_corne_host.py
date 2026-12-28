import datetime
import threading
import time
import unittest
from unittest import mock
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


class ScheduleTests(unittest.TestCase):
    def run_schedule(self, values, blocked=False, fail_at=None):
        class EndRun(Exception):
            pass
        class Clock:
            elapsed = 0
            start = datetime.datetime(2024, 1, 1, 12, 0, 56)
            def monotonic(self):
                return 100 + self.elapsed
            def time(self):
                return self.start.timestamp() + self.elapsed
            def sleep(self, delay):
                self.elapsed += delay
                if self.elapsed > 12.01:
                    raise EndRun()
        clock = Clock()
        class WallClock:
            @classmethod
            def now(cls):
                return clock.start + datetime.timedelta(seconds=clock.elapsed)
        class Provider:
            def __init__(self):
                self.polls, self.samples = [], []
            def sample(self):
                self.samples.append(clock.elapsed)
                return 10, 20
            def media(self):
                self.polls.append(clock.elapsed)
                if blocked:
                    clock.elapsed += 6
                return values[min(len(self.polls) - 1, len(values) - 1)]
        class FakeThread:
            def __init__(self, target, daemon):
                self.target = target
            def start(self):
                if not blocked:
                    self.target()
            def is_alive(self):
                return blocked
        class Client:
            def __init__(self):
                self.sent = []
                self.closed = False
                self.failed = False
            def send(self, report):
                if clock.elapsed == fail_at and not self.failed:
                    self.failed = True
                    return False
                self.sent.append((clock.elapsed, report))
                return True
            def close(self):
                self.closed = True
        provider, client = Provider(), Client()
        with mock.patch.object(host.sys, 'argv', ['host', '--dry-run']), \
             mock.patch.object(host, 'make_provider', return_value=provider), \
             mock.patch.object(host, 'Client', return_value=client), \
             mock.patch.object(host.threading, 'Thread', FakeThread), \
             mock.patch.object(host.time, 'monotonic', side_effect=clock.monotonic), \
             mock.patch.object(host.time, 'time', side_effect=clock.time), \
             mock.patch.object(host.time, 'sleep', side_effect=clock.sleep), \
             mock.patch.object(host.datetime, 'datetime', WallClock):
            with self.assertRaises(EndRun):
                host.main()
        self.assertTrue(client.closed)
        return provider, client.sent

    def test_heartbeats_and_minute_boundary_use_cached_media(self):
        provider, sent = self.run_schedule([(1, 'A - B')])
        times = [(t, report[4:7]) for t, report in sent if report[3] == 1]
        self.assertEqual(times, [(0, bytes([12, 0, 56])), (4, bytes([12, 1, 0])),
                                 (9, bytes([12, 1, 5]))])
        for value in (2, 3):
            self.assertEqual([t for t, report in sent if report[3] == value],
                             [0, 2, 4, 6, 8, 10, 12])
        # The text goes once; heartbeats refresh only the state so the OLED
        # marquee is not restarted every 5 s.
        full = [host.packet(5, b'\x00\x05A - B'), host.packet(6, b'\x05'), host.packet(4, b'\x01')]
        self.assertEqual([report for when, report in sent if when == 0 and report[3] in (4, 5, 6)], full)
        for t in (5, 10):
            self.assertEqual([report for when, report in sent if when == t and report[3] in (4, 5, 6)],
                             [host.packet(4, b'\x01')])
        self.assertEqual([t for t, report in sent if report[3] == 4], [0, 5, 10])
        self.assertEqual(provider.polls, [0, 3, 6, 9, 12])
        self.assertEqual(provider.samples, [0, 2, 4, 6, 8, 10, 12])

    def test_no_media_is_retransmitted(self):
        _, sent = self.run_schedule([(0, '')])
        self.assertEqual([report for when, report in sent if when == 0 and report[3] in (4, 5, 6)],
                         [host.packet(6, b'\x00'), host.packet(4, b'\x00')])
        for t in (5, 10):
            self.assertEqual([report for when, report in sent if when == t and report[3] in (4, 5, 6)],
                             [host.packet(4, b'\x00')])

    def test_failed_write_retries_complete_snapshot(self):
        _, sent = self.run_schedule([(1, 'A - B')], fail_at=5)
        self.assertEqual([report[3] for t, report in sent if t == 8], [1, 2, 3, 5, 6, 4])
        self.assertIn((8, host.packet(5, b'\x00\x05A - B')), sent)
        self.assertIn((8, host.packet(4, b'\x01')), sent)

    def test_blocked_media_query_does_not_stall_heartbeats(self):
        _, sent = self.run_schedule([(1, 'A - B')], blocked=True)
        self.assertEqual([t for t, report in sent if report[3] == 1], [0, 4, 9])
        self.assertEqual([t for t, report in sent if report[3] == 4], [0, 5, 10])
        self.assertTrue(all(report[4] == 0 for _, report in sent if report[3] == 4))
        self.assertEqual([t for t, report in sent if report[3] == 2], [0, 2, 4, 6, 8, 10, 12])

    def test_media_change_is_sent_at_poll_and_then_heartbeats(self):
        provider, sent = self.run_schedule([(1, 'A - B'), (1, 'A - B'), (2, 'C - D')])
        states = [(t, report[4]) for t, report in sent if report[3] == 4]
        self.assertEqual(states, [(0, 1), (5, 1), (6, 2), (11, 2)])
        self.assertIn((6, host.packet(5, b'\x00\x05C - D')), sent)
        self.assertNotIn((11, host.packet(5, b'\x00\x05C - D')), sent)
        self.assertEqual([t for t, report in sent if report[3] == 6], [0, 6])
        self.assertEqual(provider.polls, [0, 3, 6, 9, 12])


class PlatformTests(unittest.TestCase):
    def test_windows_cpu_deltas(self):
        # GetSystemTimes kernel includes idle; user and kernel are cumulative.
        self.assertEqual(host.windows_cpu_percent((100, 200, 100), (130, 260, 140)), 70)
        self.assertEqual(host.windows_cpu_percent((1, 2, 3), (1, 2, 3)), 0)

    def test_windows_provider_samples_fake_kernel(self):
        class Kernel:
            def GetSystemTimes(self, idle, kernel, user):
                for arg, value in zip((idle, kernel, user), (130, 260, 140)):
                    obj = host.ctypes.cast(arg, host.ctypes.POINTER(host.FILETIME)).contents
                    obj.low, obj.high = value, 0
                return 1
            def GlobalMemoryStatusEx(self, ptr):
                obj = host.ctypes.cast(ptr, host.ctypes.POINTER(host.MEMORYSTATUSEX)).contents
                self.length = obj.length
                obj.memory_load = 67
                return 1
        provider = host.WindowsProvider.__new__(host.WindowsProvider)
        provider.kernel, provider.previous = Kernel(), (100, 200, 100)
        self.assertEqual(provider.sample(), (70, 67))
        self.assertEqual(provider.kernel.length, host.ctypes.sizeof(host.MEMORYSTATUSEX))

    def test_linux_stat_and_memory(self):
        self.assertEqual(host.parse_proc_stat('cpu  100 20 30 400 50 6 7 8 0 0\n'),
                         (100, 20, 30, 400, 50, 6, 7, 8))
        self.assertEqual(host.linux_cpu_percent((100, 0, 0, 400, 0, 0, 0, 0),
                                                (130, 0, 0, 460, 10, 0, 0, 0)), 30)
        self.assertEqual(host.parse_meminfo('MemTotal: 1000 kB\nMemAvailable: 250 kB\n'), 75)
        with self.assertRaises(ValueError):
            host.parse_meminfo('MemTotal: 1000 kB\n')

    def test_playerctl_parsing(self):
        self.assertEqual(host.parse_playerctl('Playing|Artista - Título\n'), (1, 'Artista - Título'))
        self.assertEqual(host.parse_playerctl('Paused|A - B'), (2, 'A - B'))
        self.assertEqual(host.parse_playerctl(''), (0, ''))
        self.assertEqual(host.parse_playerctl('Stopped|A - B'), (0, ''))

    def test_macos_media_sends_only_the_track_name(self):
        def run(args, **kwargs):
            if args[0] == 'pgrep':
                return mock.Mock(returncode=0 if args[-1] == 'Music' else 1)
            self.assertIn('name of current track', args[-1])
            self.assertNotIn('artist', args[-1])
            return mock.Mock(returncode=0, stdout='playing\nCancion\n', stderr='')
        with mock.patch.object(host.subprocess, 'run', side_effect=run):
            self.assertEqual(host.media(), (1, 'Cancion'))

    def test_windows_media_parsing(self):
        self.assertEqual(host.parse_windows_media({'status': 'Playing', 'artist': 'A', 'title': 'B'}), (1, 'B'))
        self.assertEqual(host.parse_windows_media({'status': 'Paused', 'artist': 'A', 'title': 'B'}), (2, 'B'))
        self.assertEqual(host.parse_windows_media(None), (0, ''))
        self.assertEqual(host.parse_windows_media({'status': 'Stopped'}), (0, ''))

    def test_windows_fallback_and_winrt_media(self):
        provider = host.WindowsProvider.__new__(host.WindowsProvider)
        provider.manager = None
        with mock.patch.object(host.subprocess, 'run', return_value=mock.Mock(
                returncode=0, stdout='{"status":"Playing","artist":"A","title":"B"}')) as run:
            self.assertEqual(provider.media(), (1, 'B'))
            self.assertEqual(run.call_args.kwargs['timeout'], 2)
        async def winrt():
            return {'status': 'Paused', 'artist': 'X', 'title': 'Y'}
        provider.manager, provider.media_thread, provider.winrt_media = object(), None, winrt
        self.assertEqual(provider.media(), (2, 'Y'))
        provider.manager = None
        with mock.patch.object(host.subprocess, 'run', side_effect=FileNotFoundError):
            self.assertEqual(provider.media(), (0, ''))

    def test_linux_media_subprocess(self):
        provider = host.LinuxProvider.__new__(host.LinuxProvider)
        with mock.patch.object(host.subprocess, 'run', return_value=mock.Mock(
                returncode=0, stdout='Playing|B')) as run:
            self.assertEqual(provider.media(), (1, 'B'))
            self.assertEqual(run.call_args.args[0][-1], '{{status}}|{{title}}')
            self.assertEqual(run.call_args.kwargs['timeout'], 2)
        with mock.patch.object(host.subprocess, 'run', side_effect=FileNotFoundError):
            self.assertEqual(provider.media(), (0, ''))

    def test_provider_selection(self):
        for platform, name in [('darwin', 'MacProvider'), ('win32', 'WindowsProvider'),
                               ('linux', 'LinuxProvider')]:
            with self.subTest(platform=platform), mock.patch.object(host, name) as provider:
                self.assertIs(host.make_provider(platform), provider.return_value)
        with self.assertRaises(RuntimeError):
            host.make_provider('other')

    def test_blocked_close_does_not_block_reconnect(self):
        release = threading.Event()
        close_started = threading.Event()
        class StuckDevice(FakeDevice):
            def write(self, data):
                release.wait(2)
                return 1
            def close(self):
                close_started.set()
                release.wait(2)
        broken, working = StuckDevice(), FakeDevice()
        client = host.Client(FakeHid([broken, working]), write_timeout=0.05)
        try:
            self.assertFalse(client.send(host.packet(2, b'\x01')))
            self.assertTrue(close_started.wait(0.5))
            self.assertTrue(client.send(host.packet(2, b'\x02')))
        finally:
            release.set()

    def test_blocking_write_times_out_and_reconnects(self):
        class BlockingDevice(FakeDevice):
            def __init__(self):
                super().__init__()
                self.release = threading.Event()
            def write(self, data):
                self.release.wait(3)
                return 1
            def close(self):
                super().close()
                self.release.set()

        broken, working = BlockingDevice(), FakeDevice()
        client = host.Client(FakeHid([broken, working]), write_timeout=0.05)
        started = time.monotonic()
        self.assertFalse(client.send(host.packet(2, b'\x01')))
        self.assertLess(time.monotonic() - started, 1)
        self.assertTrue(broken.release.wait(0.5))
        self.assertTrue(broken.closed)
        self.assertTrue(client.send(host.packet(2, b'\x02')))
        self.assertEqual(len(working.writes), 1)


if __name__ == '__main__':
    unittest.main()
