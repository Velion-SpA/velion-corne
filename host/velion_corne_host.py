#!/usr/bin/env python3
"""Send macOS telemetry to the Velion Corne over VIA's custom channel."""
import argparse
import ctypes
import datetime
import logging
import subprocess
import time
import unicodedata

LOG = logging.getLogger('velion')
REPORT_SIZE = 32


def packet(value, data=b''):
    if value not in range(1, 7) or len(data) > 29:
        raise ValueError('invalid custom value or payload')
    return (bytes([0, 7, 0, value]) + data).ljust(33, b'\0')


def media_packets(text):
    data = unicodedata.normalize('NFKD', text).encode('ascii', 'ignore')[:48]
    return [packet(5, bytes([i, len(data[i:i + 26])]) + data[i:i + 26])
            for i in range(0, len(data), 26)] + [packet(6, bytes([len(data)]))]


def cpu_percent(previous, current):
    # Mach CPU_STATE_USER, SYSTEM, IDLE, NICE are unsigned 32-bit counters.
    delta = [(b - a) & 0xffffffff for a, b in zip(previous, current)]
    total = sum(delta)
    return round(100 * (total - delta[2]) / total) if total else 0


class MacStats:
    def __init__(self):
        self.lib = ctypes.CDLL('/usr/lib/libSystem.B.dylib')
        self.lib.mach_host_self.restype = ctypes.c_uint
        self.host = self.lib.mach_host_self()
        self.previous = self.ticks()
        size = ctypes.c_size_t(ctypes.sizeof(ctypes.c_uint64))
        memory = ctypes.c_uint64()
        if self.lib.sysctlbyname(b'hw.memsize', ctypes.byref(memory), ctypes.byref(size), None, 0):
            raise OSError('sysctl hw.memsize failed')
        self.memory = memory.value
        page = ctypes.c_uint()
        if self.lib.host_page_size(self.host, ctypes.byref(page)):
            raise OSError('host_page_size failed')
        self.page = page.value

    def ticks(self):
        ticks = (ctypes.c_uint32 * 4)()
        count = ctypes.c_uint(4)
        if self.lib.host_statistics(self.host, 3, ticks, ctypes.byref(count)) or count.value < 4:
            raise OSError('host_statistics CPU failed')
        return tuple(ticks)

    def sample(self):
        current = self.ticks()
        cpu = cpu_percent(self.previous, current)
        self.previous = current
        # vm_statistics64 begins with free, active, inactive, wired page counts.
        stats = (ctypes.c_uint32 * 64)()
        count = ctypes.c_uint(len(stats))
        if self.lib.host_statistics64(self.host, 4, stats, ctypes.byref(count)) or count.value < 4:
            raise OSError('host_statistics64 VM failed')
        # Approximate pressure: cached inactive and free pages are reclaimable.
        used = self.memory - (stats[0] + stats[2]) * self.page
        return cpu, max(0, min(100, round(100 * used / self.memory)))


def media():
    choices = []
    for app in ('Music', 'Spotify'):
        try:
            running = subprocess.run(['pgrep', '-x', app], stdout=subprocess.DEVNULL,
                                     stderr=subprocess.DEVNULL, timeout=2).returncode == 0
            if not running:
                continue
            script = ('tell application "' + app + '"\n'
                      'set s to player state as text\n'
                      'if s is "playing" or s is "paused" then\n'
                      'return s & linefeed & (artist of current track as text) & " - " & (name of current track as text)\n'
                      'end if\nreturn "stopped"\nend tell')
            result = subprocess.run(['osascript', '-e', script], capture_output=True,
                                    text=True, timeout=3)
            if result.returncode:
                LOG.warning('%s media query failed: %s', app, result.stderr.strip())
                continue
            state, _, text = result.stdout.strip().partition('\n')
            if state in ('playing', 'paused'):
                choices.append((1 if state == 'playing' else 2, text))
        except (OSError, subprocess.TimeoutExpired) as exc:
            LOG.warning('%s media query failed: %s', app, exc)
    return next((choice for choice in choices if choice[0] == 1), choices[0] if choices else (0, ''))


class Client:
    def __init__(self, hid, dry_run=False):
        self.hid, self.dry_run = hid, dry_run
        self.device = None
        self.warned_old = False

    def close(self):
        if self.device is not None:
            try:
                self.device.close()
            finally:
                self.device = None

    def send(self, report):
        if len(report) != 33 or report[:3] != b'\x00\x07\x00' or report[3] not in range(1, 7):
            raise ValueError('only custom-set reports are allowed')
        if self.dry_run:
            print('packet:', report.hex(' '), flush=True)
            return True
        try:
            if self.device is None:
                matches = [d for d in self.hid.enumerate(0x4653, 0x0001)
                           if d.get('usage_page') == 0xff60]
                if len(matches) != 1:
                    raise OSError(f'expected one VIA interface, found {len(matches)}')
                self.device = self.hid.device()
                self.device.open_path(matches[0]['path'])
                self.device.set_nonblocking(False)
                LOG.info('connected to VIA interface')
            if self.device.write(report) <= 0:
                raise OSError('HID write failed')
            # Bounded reads also discard unrelated stale VIA replies.
            for _ in range(3):
                response = bytes(self.device.read(REPORT_SIZE, 500))
                if not response:
                    raise OSError('HID read timed out')
                if len(response) == 33 and response[0] == 0:
                    response = response[1:]
                if response[0] == 0xff:
                    if not self.warned_old:
                        LOG.warning('firmware does not support host telemetry (0xff); retrying')
                        self.warned_old = True
                    self.close()
                    return False
                if response == report[1:]:
                    self.warned_old = False
                    return True
            raise OSError('no matching HID response')
        except (OSError, ValueError) as exc:
            LOG.info('VIA unavailable: %s', exc)
            self.close()
            return False


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--once', action='store_true', help='send one snapshot and exit')
    parser.add_argument('--dry-run', action='store_true', help='print packets without opening HID')
    parser.add_argument('--verbose', action='store_true', help='show connection and query details')
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO if args.verbose else logging.WARNING,
                        format='%(levelname)s: %(message)s')
    hid = None
    if not args.dry_run:
        import hid
    client = Client(hid, args.dry_run)
    stats = MacStats()
    # Prime CPU deltas without spawning a process; on --once take a real 1s sample.
    if args.once:
        time.sleep(1)
    last_media = None
    last_minute = None
    next_stats = next_media = next_retry = 0
    try:
        while True:
            now = time.monotonic()
            if now < next_retry:
                time.sleep(next_retry - now)
                continue
            wall = datetime.datetime.now()
            minute = (wall.year, wall.month, wall.day, wall.hour, wall.minute)
            reports = []
            if minute != last_minute:
                reports.append(packet(1, bytes([wall.hour, wall.minute, wall.second])))
            if now >= next_stats:
                cpu, ram = stats.sample()
                LOG.info('CPU %d%%, RAM %d%%', cpu, ram)
                reports.extend((packet(2, bytes([cpu])), packet(3, bytes([ram]))))
            current_media = last_media
            if now >= next_media:
                current_media = media()
                LOG.info('media: %s', current_media)
                if current_media != last_media:
                    reports.extend(media_packets(current_media[1]))
                    reports.append(packet(4, bytes([current_media[0]])))
            success = all(client.send(report) for report in reports)
            if not success:
                # Re-send a complete snapshot after disconnect or unsupported firmware.
                last_minute = last_media = None
                next_stats = next_media = 0
                next_retry = time.monotonic() + 3
            else:
                last_minute, last_media = minute, current_media
                if now >= next_stats:
                    next_stats = now + 2
                if now >= next_media:
                    next_media = now + 3
            if args.once:
                break
            if success:
                # Wake at the next wall-clock minute, or telemetry deadline.
                delay = min(next_stats - time.monotonic(), next_media - time.monotonic(),
                            60 - (time.time() % 60))
                time.sleep(max(0.01, delay))
    finally:
        client.close()


if __name__ == '__main__':
    main()
