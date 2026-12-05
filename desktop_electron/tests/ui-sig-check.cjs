// Signature wordmark verification shots — not part of the shipped test suite.
const { appendFileSync, mkdtempSync, mkdirSync } = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const { setTimeout: delay } = require('node:timers/promises');
const { app, BrowserWindow } = require('electron');

const scratch = mkdtempSync(path.join(os.tmpdir(), 'any-sig-shots-'));
const outDir = process.env.UI_SHOT_DIR || path.join(__dirname, '..', '..', 'reports', 'sig-brand');
mkdirSync(outDir, { recursive: true });
const log = m => { appendFileSync(path.join(outDir, 'capture.log'), m + '\n'); console.log(m); };
app.setPath('userData', path.join(scratch, 'profile'));
process.env.ROUNDTABLE_LOG_DIR = path.join(scratch, 'data');
process.env.ROUNDTABLE_LAN_PORT = '0';
process.env.ROUNDTABLE_TAILSCALE_PORT = '0';
process.env.ROUNDTABLE_PORT = '8793';

async function until(check, timeout = 60000) {
  const deadline = Date.now() + timeout;
  while (Date.now() < deadline) {
    const value = await check();
    if (value) return value;
    await delay(200);
  }
  throw Error('Timed out');
}

async function shot(window, name) {
  await delay(500);
  const image = await window.webContents.capturePage().catch(() => null);
  if (!image) throw Error('capturePage failed for ' + name);
  require('node:fs').writeFileSync(path.join(outDir, name + '.png'), image.toPNG());
  log('shot: ' + name);
}

require('../main.cjs');

async function run() {
  const window = await until(() => BrowserWindow.getAllWindows()[0]);
  const evaluate = source => window.webContents.executeJavaScript(source);
  await until(async () => {
    if (!window.webContents.getURL().startsWith('any-desktop://app/?')) return false;
    return evaluate('fetch("/api/rooms").then(r => r.status === 200)').catch(() => false);
  });
  log('workspace ready');
  window.setSize(1024, 700);
  await delay(800);

  // 1. empty state (no room selected) light theme — greeting visible
  await evaluate(`(() => { localStorage.setItem('any_theme','light'); location.reload(); return true; })()`);
  await until(() => evaluate(`document.documentElement.dataset.theme === 'light' && !!document.querySelector('.sig-wordmark')`).catch(() => false), 15000);
  await delay(1500);
  await shot(window, 'sig-01-empty-light');

  // sanity measurements
  const info = await evaluate(`(() => {
    const brand = document.querySelector('.sig-brand');
    const greet = document.querySelector('.greet-mark');
    const visible = el => el && el.getBoundingClientRect().width > 0;
    const cs = getComputedStyle(document.querySelector('.sig-s1') || document.documentElement);
    return {
      brandVisible: visible(brand), greetVisible: visible(greet),
      brandW: brand ? Math.round(brand.getBoundingClientRect().width) : 0,
      greetW: greet ? Math.round(greet.getBoundingClientRect().width) : 0,
      stopColor: cs.stopColor || cs.getPropertyValue('stop-color') || 'n/a',
      bodyEmpty: document.body.classList.contains('chat-empty') || document.body.className
    };
  })()`);
  log('light info: ' + JSON.stringify(info));

  // 2. dark theme empty state
  await evaluate(`(() => { localStorage.setItem('any_theme','dark'); location.reload(); return true; })()`);
  await until(() => evaluate(`document.documentElement.dataset.theme === 'dark'`).catch(() => false), 15000);
  await delay(1500);
  await shot(window, 'sig-02-empty-dark');
  const infoDark = await evaluate(`(() => {
    const s = document.querySelector('.sig-s1');
    return { stopColor: s ? getComputedStyle(s).stopColor : 'missing' };
  })()`);
  log('dark info: ' + JSON.stringify(infoDark));

  app.quit();
}

run().catch(e => { console.error(e); app.exit(1); });
