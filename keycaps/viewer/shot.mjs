// Headless capture tool for the keycap viewer, driven over the Chrome DevTools
// Protocol so it always exits (plain --screenshot/--dump-dom hang while the 3D
// render loop runs).
//
// Usage (serve the repo root first: python3 -m http.server 8765 --bind 127.0.0.1):
//   node keycaps/viewer/shot.mjs shot <url> <out.png> [waitMs]
//   node keycaps/viewer/shot.mjs text <url> [waitMs]      prints document.body.innerText
//
// The page may set window.__shotReady = true when it has finished rendering;
// otherwise the tool waits waitMs (default 8000) before capturing.
import { spawn } from 'node:child_process';
import { mkdtemp, readFile, rm, writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

const chromePath = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const [mode, url, a3, a4] = process.argv.slice(2);
if (!['shot', 'text'].includes(mode) || !url) {
  console.error('usage: shot.mjs shot <url> <out.png> [waitMs] | text <url> [waitMs]');
  process.exit(2);
}
const out = mode === 'shot' ? a3 : null;
const waitMs = Number(mode === 'shot' ? a4 : a3) || 8000;
const sleep = ms => new Promise(resolve => setTimeout(resolve, ms));

let chrome;
let profile;
let socket;
let nextId = 0;
const pending = new Map();

function send(method, params = {}) {
  const id = ++nextId;
  socket.send(JSON.stringify({ id, method, params }));
  return new Promise((resolve, reject) => pending.set(id, { resolve, reject }));
}

async function waitFor(check, label, timeoutMs = 15000) {
  const end = Date.now() + timeoutMs;
  while (Date.now() < end) {
    try {
      const value = await check();
      if (value) return value;
    } catch { /* not ready yet */ }
    await sleep(150);
  }
  throw new Error(`timed out waiting for ${label}`);
}

async function main() {
  profile = await mkdtemp(join(tmpdir(), 'kc-shot-'));
  chrome = spawn(chromePath, [
    '--headless=new', '--use-angle=swiftshader', '--enable-unsafe-swiftshader',
    '--no-first-run', '--remote-debugging-port=0', `--user-data-dir=${profile}`,
    '--window-size=1440,900', 'about:blank',
  ], { stdio: ['ignore', 'ignore', 'pipe'] });
  let stderr = '';
  chrome.stderr.on('data', chunk => { stderr += chunk; });
  // Chrome writes the chosen port to <profile>/DevToolsActivePort; stderr is a
  // fallback. Startup can take a while when the machine is busy.
  const port = await waitFor(async () => {
    try {
      const first = (await readFile(join(profile, 'DevToolsActivePort'), 'utf8')).split('\n')[0].trim();
      if (/^\d+$/.test(first)) return first;
    } catch { /* not written yet */ }
    if (chrome.exitCode !== null) throw new Error(`Chrome exited early: ${stderr.slice(-400)}`);
    return stderr.match(/DevTools listening on ws:\/\/127\.0\.0\.1:(\d+)/)?.[1];
  }, 'DevTools port', 60000);
  const target = await waitFor(async () => (await (await fetch(`http://127.0.0.1:${port}/json/list`)).json())
    .find(t => t.type === 'page'), 'page target', 30000);
  socket = new WebSocket(target.webSocketDebuggerUrl);
  await new Promise((resolve, reject) => { socket.onopen = resolve; socket.onerror = reject; });
  socket.onmessage = event => {
    const message = JSON.parse(event.data);
    const entry = pending.get(message.id);
    if (!entry) return;
    pending.delete(message.id);
    if (message.error) entry.reject(new Error(message.error.message)); else entry.resolve(message.result);
  };
  await send('Page.enable');
  await send('Runtime.enable');
  await send('Emulation.setDeviceMetricsOverride', { width: 1440, height: 900, deviceScaleFactor: 1, mobile: false });
  await send('Page.navigate', { url });
  const start = Date.now();
  while (Date.now() - start < waitMs) {
    const { result } = await send('Runtime.evaluate', { expression: 'window.__shotReady === true', returnByValue: true });
    if (result.value) break;
    await sleep(250);
  }
  if (mode === 'shot') {
    const { data } = await send('Page.captureScreenshot', { format: 'png' });
    await writeFile(out, Buffer.from(data, 'base64'));
    console.log(`saved ${out}`);
  } else {
    const { result } = await send('Runtime.evaluate', { expression: 'document.body.innerText', returnByValue: true });
    console.log(result.value);
  }
}

async function cleanup() {
  try { socket?.close(); } catch { /* already closed */ }
  if (chrome && chrome.exitCode === null && chrome.signalCode === null) {
    const stopped = new Promise(resolve => chrome.once('exit', resolve));
    chrome.kill('SIGTERM');
    await Promise.race([stopped, sleep(3000)]);
    if (chrome.exitCode === null && chrome.signalCode === null) { chrome.kill('SIGKILL'); await stopped; }
  }
  if (profile) await rm(profile, { recursive: true, force: true });
}

const watchdog = setTimeout(async () => { console.error('watchdog: giving up after 150 s'); await cleanup(); process.exit(1); }, 150000);
main()
  .then(async () => { clearTimeout(watchdog); await cleanup(); process.exit(0); })
  .catch(async error => { clearTimeout(watchdog); console.error(error.message); await cleanup(); process.exit(1); });
