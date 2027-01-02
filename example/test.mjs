// Dependency-free browser smoke test. Exposes DevTools only on loopback in a disposable profile.
import assert from 'node:assert/strict';
import { spawn, spawnSync } from 'node:child_process';
import { existsSync, readdirSync } from 'node:fs';
import { mkdir, mkdtemp, readFile, rm, writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join, resolve, dirname, basename } from 'node:path';
import { setTimeout as wait } from 'node:timers/promises';

const outIndex = process.argv.indexOf('--out');
if (outIndex < 0 || !process.argv[outIndex + 1]) {
  throw new Error('Usage: node example/test.mjs --out <evidence-directory>');
}
const out = resolve(process.argv[outIndex + 1]);
// Reuse an installed Chromium browser, including a local Playwright download.
const playwrightCache = process.env.PLAYWRIGHT_BROWSERS_PATH ||
  (process.env.LOCALAPPDATA && join(process.env.LOCALAPPDATA, 'ms-playwright'));
const cachedBrowsers = playwrightCache && existsSync(playwrightCache)
  ? readdirSync(playwrightCache)
      .filter(name => /^chromium-\d+$/.test(name))
      .sort((a, b) => Number(b.split('-')[1]) - Number(a.split('-')[1]))
      .map(name => join(playwrightCache, name, 'chrome-win64', 'chrome.exe'))
  : [];
const browser = process.env.STUDIO_BROWSER || [
  ...cachedBrowsers,
  ...[process.env['ProgramFiles(x86)'], process.env.ProgramFiles, process.env.LOCALAPPDATA]
    .filter(Boolean).flatMap(root => [
      join(root, 'Microsoft/Edge/Application/msedge.exe'),
      join(root, 'Google/Chrome/Application/chrome.exe')
    ]),
  '/usr/bin/chromium', '/usr/bin/chromium-browser', '/usr/bin/google-chrome',
  '/usr/bin/microsoft-edge', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
].find(existsSync);
if (!browser) throw new Error('Set STUDIO_BROWSER to the executable path of Chrome, Chromium or Edge.');
if (!globalThis.WebSocket) throw new Error('Use Node 22.4+ with built-in WebSocket.');

function connect(url) {
  const sock = new WebSocket(url);
  let id = 0;
  const pending = new Map();
  const ready = new Promise((ok, fail) => {
    sock.onopen = ok;
    sock.onerror = () => fail(new Error('Browser connection failed.'));
  });
  sock.onclose = () => {
    for (const job of pending.values()) {
      clearTimeout(job.timer);
      job.fail(new Error('Browser connection closed.'));
    }
    pending.clear();
  };
  sock.onmessage = message => {
    const response = JSON.parse(message.data);
    const job = pending.get(response.id);
    if (!job) return;
    clearTimeout(job.timer);
    pending.delete(response.id);
    if (response.error) job.fail(new Error(response.error.message));
    else job.ok(response.result);
  };
  async function call(method, params = {}) {
    await ready;
    return new Promise((ok, fail) => {
      const request = ++id;
      const timer = setTimeout(() => {
        pending.delete(request);
        fail(new Error('Timed out: ' + method));
      }, 7500);
      pending.set(request, { ok, fail, timer });
      sock.send(JSON.stringify({ id: request, method, params }));
    });
  }
  return { call, close: () => sock.close() };
}

async function exercise(call) {
  const evidence = {};
  async function read(expression) {
    const r = await call('Runtime.evaluate', { expression, returnByValue: true });
    if (r.exceptionDetails) throw new Error('Could not read game state: ' + r.exceptionDetails.text);
    return r.result.value;
  }
  async function state() {
    const snapshot = await read('document.getElementById("lake")?.dataset.state');
    return snapshot && JSON.parse(snapshot);
  }
  async function viewport(width, height, mobile = false) {
    await call('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: 1, mobile });
    await call('Emulation.setEmulatedMedia', { features: [{ name: 'prefers-reduced-motion', value: 'reduce' }] });
  }
  async function capture(name) {
    await wait(100);
    const { data } = await call('Page.captureScreenshot', { format: 'png' });
    const image = Buffer.from(data, 'base64');
    assert.ok(image.length > 7000 && image.toString('ascii', 1, 4) === 'PNG', 'Empty screenshot');
    await writeFile(join(out, name), image);
  }
  async function press(sequence) {
    const names = { U: 'ArrowUp', D: 'ArrowDown', L: 'ArrowLeft', R: 'ArrowRight' };
    for (const k of sequence) {
      const key = names[k] ?? k;
      for (const type of ['keyDown', 'keyUp']) {
        await call('Input.dispatchKeyEvent', { type, key, code: names[k] ?? 'Key' + k.toUpperCase() });
      }
    }
    return state();
  }
  await viewport(1080, 860);
  await call('Page.navigate', { url: new URL('./index.html', import.meta.url).href });
  for (let i = 0; i < 100; i++) {
    if (await read('document.readyState === "complete" && !!document.getElementById("lake")?.dataset.state')) break;
    await wait(50);
  }
  const start = await state();
  assert.deepEqual(start, { x: 0, y: 4, moves: 0, lights: [], won: false, event: 'start' });
  evidence.start = start;
  await capture('gameplay.png');
  assert.deepEqual(await press('L'), { ...start, event: 'blocked' });
  const locked = await press('UUUURRRRRR');
  assert.deepEqual([locked.x, locked.y, locked.event, locked.won], [5, 0, 'locked', false]);
  evidence.locked = locked;
  assert.deepEqual(await press('r'), start);
  const pickup = await press('UUUR');
  assert.deepEqual([pickup.lights.length, pickup.moves, pickup.event], [1, 4, 'pickup']);
  assert.deepEqual(await press('D'), { ...pickup, event: 'blocked' });
  assert.equal((await press('LR')).lights.length, 1, 'A star cannot be collected twice');
  assert.deepEqual(await press('r'), start);
  const ready = await press('UUURURRDDDRDRR');
  assert.deepEqual([ready.lights.length, ready.moves, ready.won], [3, 14, false]);
  assert.equal(await read('document.getElementById("lights").textContent'), '3 / 3');
  assert.equal(await read('getComputedStyle(document.getElementById("beacon")).visibility'), 'visible');
  evidence.ready = ready;
  const win = await press('UUUU');
  assert.deepEqual([win.x, win.y, win.moves, win.won], [6, 0, 18, true]);
  assert.equal(await read('getComputedStyle(document.getElementById("win")).display'), 'grid');
  evidence.win = win;
  await capture('victory.png');
  assert.deepEqual(await press('L'), win);
  evidence.restart = await press('r');
  assert.deepEqual(evidence.restart, start);
  assert.equal(await read('getComputedStyle(document.getElementById("win")).display'), 'none');
  await viewport(390, 844, true);
  await call('Emulation.setTouchEmulationEnabled', { enabled: true });
  assert.ok(await read('document.documentElement.scrollWidth <= window.innerWidth'));
  const [x, y] = await read(`(() => {
    const b = document.querySelector('[data-key="ArrowUp"]').getBoundingClientRect();
    return [b.x + b.width/2, b.y + b.height/2];
  })()`);
  await call('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: [{ x, y }] });
  await call('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] });
  await wait(200);
  evidence.touch = await state();
  assert.deepEqual([evidence.touch.x, evidence.touch.y, evidence.touch.moves], [0, 3, 1]);
  await capture('mobile.png');
  await writeFile(join(out, 'state.json'), JSON.stringify(evidence, null, 2) + '\n');
}

function stopOwnedBrowser(child) {
  if (!child.pid || child.exitCode !== null || child.signalCode !== null) return;
  if (process.platform === 'win32') {
    // A force-terminated Windows browser can leave profile files locked by its children.
    spawnSync('taskkill', ['/PID', String(child.pid), '/T', '/F'], {
      windowsHide: true, stdio: 'ignore', timeout: 4000
    });
  } else {
    child.kill();
  }
}

async function run() {
  await mkdir(out, { recursive: true });
  const base = resolve(tmpdir());
  const profile = await mkdtemp(join(base, 'driftlight-test-'));
  const child = spawn(browser, [
    '--headless=new', '--remote-debugging-address=127.0.0.1', '--remote-debugging-port=0',
    '--user-data-dir=' + profile, '--disable-background-networking', '--disable-extensions',
    '--no-first-run', '--no-default-browser-check', 'about:blank'
  ], { stdio: 'ignore', windowsHide: true });
  let launchError, connection, browserSocket, failure;
  child.on('error', error => { launchError = error; });
  const exited = new Promise(ok => child.once('close', ok));
  try {
    for (let i = 0; i < 150; i++) {
      if (launchError) throw launchError;
      if (child.exitCode !== null) throw new Error('Browser exited early with code ' + child.exitCode);
      const portFile = join(profile, 'DevToolsActivePort');
      if (existsSync(portFile)) {
        const port = Number((await readFile(portFile, 'utf8')).split('\n')[0]);
        if (port > 0) {
          const endpoint = 'http://127.0.0.1:' + port + '/json/list';
          const pages = await fetch(endpoint, { signal: AbortSignal.timeout(5000) }).then(r => r.json());
          const page = pages.find(p => p.type === 'page' && p.url === 'about:blank');
          if (page) {
            connection = connect(page.webSocketDebuggerUrl);
            const version = await fetch('http://127.0.0.1:' + port + '/json/version', {
              signal: AbortSignal.timeout(5000)
            }).then(r => r.json());
            browserSocket = connect(version.webSocketDebuggerUrl);
            break;
          }
        }
      }
      await wait(100);
    }
    if (!connection) throw new Error('Browser did not create its test tab in 15 seconds.');
    if (process.argv.includes('--setup')) {
      const { testSetup } = await import('../tests/planner.mjs');
      await testSetup(connection.call);
    } else {
      await exercise(connection.call);
    }
  } catch (error) {
    failure = error;
    throw error;
  } finally {
    try {
      if (browserSocket) {
        await browserSocket.call('Browser.close').catch(() => {});
        browserSocket.close();
      } else if (child.exitCode === null && child.signalCode === null) {
        stopOwnedBrowser(child);
      }
      connection?.close();
      await Promise.race([exited, wait(4000, undefined, { ref: false })]);
      if (child.exitCode === null && child.signalCode === null) {
        stopOwnedBrowser(child);
        await Promise.race([exited, wait(4000, undefined, { ref: false })]);
      }
      if (dirname(profile) === base && basename(profile).startsWith('driftlight-test-')) {
        await rm(profile, { recursive: true, force: true, maxRetries: 5, retryDelay: 150 });
      }
    } catch (cleanupError) {
      if (!failure) throw cleanupError;
      console.error('Browser cleanup failed after a test error:', cleanupError.message);
    }
  }
}
await run();
if (!process.argv.includes('--setup')) console.log('PASS Driftlight in browser: real input, locked harbor, no duplicate pickups, win, reset and touch.');
