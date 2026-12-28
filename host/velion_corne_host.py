#!/usr/bin/env python3
"""Send host telemetry to the Velion Corne over VIA's custom channel."""
import argparse
import asyncio
import ctypes
import datetime
import json
import logging
import subprocess
import sys
import threading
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
                      'return s & linefeed & (name of current track as text)\n'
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


class MacProvider:
    def __init__(self):
        self.stats = MacStats()

    def sample(self):
        return self.stats.sample()

    def media(self):
        return media()


def windows_cpu_percent(previous, current):
    idle, kernel, user = (b - a for a, b in zip(previous, current))
    total = kernel + user
    return max(0, min(100, round(100 * (total - idle) / total))) if total > 0 else 0


def parse_proc_stat(data):
    fields = data.splitlines()[0].split()
    if fields[0] != 'cpu' or len(fields) < 9:
        raise ValueError('invalid /proc/stat')
    return tuple(map(int, fields[1:9]))


def linux_cpu_percent(previous, current):
    delta = [max(0, b - a) for a, b in zip(previous, current)]
    total = sum(delta)
    return round(100 * (total - delta[3] - delta[4]) / total) if total else 0


def parse_meminfo(data):
    values = {}
    for line in data.splitlines():
        key, sep, value = line.partition(':')
        if sep and key in ('MemTotal', 'MemAvailable'):
            values[key] = int(value.split()[0])
    if not values.get('MemTotal') or 'MemAvailable' not in values:
        raise ValueError('missing memory information')
    return max(0, min(100, round(100 * (1 - values['MemAvailable'] / values['MemTotal']))))


def parse_playerctl(output):
    state, sep, text = output.strip().partition('|')
    if not sep or state.lower() not in ('playing', 'paused'):
        return 0, ''
    return (1 if state.lower() == 'playing' else 2), text.strip()


class LinuxProvider:
    def __init__(self):
        self.previous = self.ticks()

    def ticks(self):
        with open('/proc/stat', encoding='ascii') as f:
            return parse_proc_stat(f.read())

    def sample(self):
        current = self.ticks()
        cpu = linux_cpu_percent(self.previous, current)
        self.previous = current
        with open('/proc/meminfo', encoding='ascii') as f:
            return cpu, parse_meminfo(f.read())

    def media(self):
        try:
            result = subprocess.run(['playerctl', 'metadata', '--format',
                                     '{{status}}|{{title}}'],
                                    capture_output=True, text=True, timeout=2)
            return parse_playerctl(result.stdout) if result.returncode == 0 else (0, '')
        except (OSError, subprocess.TimeoutExpired):
            return 0, ''


class FILETIME(ctypes.Structure):
    _fields_ = [('low', ctypes.c_uint32), ('high', ctypes.c_uint32)]

    def value(self):
        return (self.high << 32) | self.low


class MEMORYSTATUSEX(ctypes.Structure):
    _fields_ = [('length', ctypes.c_uint32), ('memory_load', ctypes.c_uint32)] + [
        (name, ctypes.c_uint64) for name in ('total_phys', 'avail_phys', 'total_page',
                                             'avail_page', 'total_virtual', 'avail_virtual',
                                             'avail_extended_virtual')]


def parse_windows_media(data):
    if not isinstance(data, dict):
        return 0, ''
    state = str(data.get('status', '')).lower()
    if state not in ('playing', 'paused'):
        return 0, ''
    return (1 if state == 'playing' else 2), str(data.get('title') or '')


# WinRT's asynchronous operations are converted to .NET Tasks for PowerShell 5.1.
POWERSHELL_MEDIA = r'''Add-Type -AssemblyName System.Runtime.WindowsRuntime
[Windows.Media.Control.GlobalSystemMediaTransportControlsSessionManager, Windows.Media.Control, ContentType=WindowsRuntime] | Out-Null
$asTask = [System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object { $_.Name -eq 'AsTask' -and $_.IsGenericMethod -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' } | Select-Object -First 1
function Await($op, $type) { $task = $asTask.MakeGenericMethod($type).Invoke($null, @($op)); $task.Wait(); $task.Result }
$manager = Await ([Windows.Media.Control.GlobalSystemMediaTransportControlsSessionManager]::RequestAsync()) ([Windows.Media.Control.GlobalSystemMediaTransportControlsSessionManager])
$session = $manager.GetCurrentSession()
if ($session) {
  $props = Await ($session.TryGetMediaPropertiesAsync()) ([Windows.Media.Control.GlobalSystemMediaTransportControlsSessionMediaProperties])
  @{status = $session.GetPlaybackInfo().PlaybackStatus.ToString(); artist = $props.Artist; title = $props.Title} | ConvertTo-Json -Compress
}'''


class WindowsProvider:
    def __init__(self):
        self.kernel = ctypes.WinDLL('kernel32', use_last_error=True)
        self.previous = self.ticks()
        self.media_thread = None
        self.media_result = None
        try:
            from winsdk.windows.media.control import GlobalSystemMediaTransportControlsSessionManager
            self.manager = GlobalSystemMediaTransportControlsSessionManager
        except ImportError:
            try:
                from winrt.windows.media.control import GlobalSystemMediaTransportControlsSessionManager
                self.manager = GlobalSystemMediaTransportControlsSessionManager
            except ImportError:
                self.manager = None

    def ticks(self):
        idle, kernel, user = FILETIME(), FILETIME(), FILETIME()
        if not self.kernel.GetSystemTimes(ctypes.byref(idle), ctypes.byref(kernel), ctypes.byref(user)):
            raise OSError('GetSystemTimes failed')
        return idle.value(), kernel.value(), user.value()

    def sample(self):
        current = self.ticks()
        cpu = windows_cpu_percent(self.previous, current)
        self.previous = current
        memory = MEMORYSTATUSEX()
        memory.length = ctypes.sizeof(memory)
        if not self.kernel.GlobalMemoryStatusEx(ctypes.byref(memory)):
            raise OSError('GlobalMemoryStatusEx failed')
        return cpu, min(100, memory.memory_load)

    async def winrt_media(self):
        manager = await self.manager.request_async()
        session = manager.get_current_session()
        if session is None:
            return None
        props = await session.try_get_media_properties_async()
        status = session.get_playback_info().playback_status
        return {'status': getattr(status, 'name', str(status)), 'artist': props.artist, 'title': props.title}

    def media(self):
        if self.manager is not None:
            def query():
                try:
                    self.media_result = (True, asyncio.run(self.winrt_media()))
                except Exception as exc:
                    LOG.info('WinRT media query failed: %s', exc)
                    self.media_result = (False, None)
            if self.media_thread is None or not self.media_thread.is_alive():
                self.media_result = None
                self.media_thread = threading.Thread(target=query, daemon=True)
                self.media_thread.start()
            self.media_thread.join(0.8)
            if not self.media_thread.is_alive() and self.media_result and self.media_result[0]:
                return parse_windows_media(self.media_result[1])
        try:
            result = subprocess.run(['powershell.exe', '-NoProfile', '-NonInteractive', '-Command', POWERSHELL_MEDIA],
                                    capture_output=True, text=True, timeout=2,
                                    creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
            if result.returncode == 0 and result.stdout.strip():
                return parse_windows_media(json.loads(result.stdout))
        except (OSError, subprocess.TimeoutExpired, ValueError):
            pass
        return 0, ''


def make_provider(platform):
    if platform == 'darwin':
        return MacProvider()
    if platform == 'win32':
        return WindowsProvider()
    if platform.startswith('linux'):
        return LinuxProvider()
    raise RuntimeError(f'unsupported platform: {platform}')


class Client:
    def __init__(self, hid, dry_run=False, write_timeout=1):
        self.hid, self.dry_run = hid, dry_run
        self.write_timeout = write_timeout
        self.device = None
        self.warned_old = False
        self.stuck_writes = []

    def write(self, report):
        # Bound leaked workers if a broken driver never returns, while allowing reconnects.
        self.stuck_writes = [t for t in self.stuck_writes if t.is_alive()]
        if len(self.stuck_writes) >= 4:
            raise OSError('too many blocked HID writes')
        device = self.device
        result = []
        def run():
            try:
                result.append((True, device.write(report)))
            except Exception as exc:
                result.append((False, exc))
        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        thread.join(self.write_timeout)
        if thread.is_alive():
            self.stuck_writes.append(thread)
            # close itself may block in hidapi: never wait for it on the scheduler.
            self.device = None
            threading.Thread(target=device.close, daemon=True).start()
            raise OSError('HID write timed out')
        if not result[0][0]:
            raise OSError('HID write failed') from result[0][1]
        return result[0][1]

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
            if self.write(report) <= 0:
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


class MediaPoller:
    """Keep a slow media query from delaying telemetry heartbeats."""
    def __init__(self, provider):
        self.provider = provider
        self.thread = None
        self.result = None

    def start(self):
        if self.thread is not None:
            return
        def query():
            try:
                self.result = self.provider.media()
            except Exception as exc:
                LOG.warning('media query failed: %s', exc)
                self.result = (0, '')
        self.thread = threading.Thread(target=query, daemon=True)
        self.thread.start()

    def take(self):
        if self.thread is None or self.thread.is_alive():
            return None
        self.thread = None
        result, self.result = self.result, None
        return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--once', action='store_true', help='send one snapshot and exit')
    parser.add_argument('--dry-run', action='store_true', help='print packets without opening HID')
    parser.add_argument('--verbose', action='store_true', help='show connection and query details')
    parser.add_argument('--log-file', help='append diagnostic messages to this file')
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO if args.verbose else logging.WARNING,
                        filename=args.log_file, format='%(levelname)s: %(message)s')
    hid = None
    if not args.dry_run:
        import hid
    client = Client(hid, args.dry_run)
    stats = make_provider(sys.platform)
    # Prime CPU deltas without spawning a process; on --once take a real 1s sample.
    if args.once:
        time.sleep(1)
    last_media = None
    current_media = (0, '')
    media_poller = MediaPoller(stats)
    last_minute = None
    next_time = next_stats = next_media = next_media_send = next_retry = 0
    try:
        while True:
            now = time.monotonic()
            if now < next_retry:
                time.sleep(next_retry - now)
                continue
            wall = datetime.datetime.now()
            minute = (wall.year, wall.month, wall.day, wall.hour, wall.minute)
            reports = []
            send_time = minute != last_minute or now >= next_time
            if send_time:
                reports.append(packet(1, bytes([wall.hour, wall.minute, wall.second])))
            if now >= next_stats:
                cpu, ram = stats.sample()
                LOG.info('CPU %d%%, RAM %d%%', cpu, ram)
                reports.extend((packet(2, bytes([cpu])), packet(3, bytes([ram]))))
            if args.once:
                if now >= next_media:
                    current_media = stats.media()
                    LOG.info('media: %s', current_media)
            else:
                result = media_poller.take()
                if result is not None:
                    current_media = result
                    LOG.info('media: %s', current_media)
                if now >= next_media:
                    media_poller.start()
                    result = media_poller.take()
                    if result is not None:
                        current_media = result
                        LOG.info('media: %s', current_media)
            send_media = current_media != last_media or now >= next_media_send
            if send_media:
                # Text only when the track changes: every text commit restarts the
                # OLED marquee, so the 5 s heartbeat refreshes just the state.
                if last_media is None or current_media[1] != last_media[1]:
                    reports.extend(media_packets(current_media[1]))
                reports.append(packet(4, bytes([current_media[0]])))
            success = all(client.send(report) for report in reports)
            if not success:
                # Re-send a complete snapshot after disconnect or unsupported firmware.
                last_minute = last_media = None
                next_time = next_stats = next_media = next_media_send = 0
                next_retry = time.monotonic() + 3
            else:
                last_minute, last_media = minute, current_media
                if send_time:
                    next_time = now + 5
                if send_media:
                    next_media_send = now + 5
                if now >= next_stats:
                    next_stats = now + 2
                if now >= next_media:
                    next_media = now + 3
            if args.once:
                break
            if success:
                # Wake at the next wall-clock minute, or telemetry deadline.
                delay = min(next_time - time.monotonic(), next_stats - time.monotonic(),
                            next_media - time.monotonic(), next_media_send - time.monotonic(),
                            60 - (time.time() % 60))
                time.sleep(max(0.01, delay))
    finally:
        client.close()


if __name__ == '__main__':
    main()
