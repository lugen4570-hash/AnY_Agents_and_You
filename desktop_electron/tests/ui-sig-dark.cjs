// Dark-theme signature verification — not part of the shipped test suite.
const { mkdtempSync, mkdirSync, writeFileSync } = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const { setTimeout: delay } = require('node:timers/promises');
const { app, BrowserWindow } = require('electron');

const scratch = mkdtempSync(path.join(os.tmpdir(), 'any-sigdark-'));
const outDir = process.env.UI_SHOT_DIR || path.join(__dirname, '..', '..', 'reports', 'sig-brand');
mkdirSync(outDir, { recursive: true });
app.setPath('userData', path.join(scratch, 'profile'));
process.env.ROUNDTABLE_LOG_DIR = path.join(scratch, 'data');
process.env.ROUNDTABLE_LAN_PORT = '0';
process.env.ROUNDTABLE_TAILSCALE_PORT = '0';
process.env.ROUNDTABLE_PORT = '8794';

async function until(check, timeout = 60000) {
  const deadline = Date.now() + timeout;
  while (Date.now() < deadline) {
    const value = await check();
    if (value) return value;
    await delay(200);
  }
  throw Error('Timed out');
}

require('../main.cjs');

async function run() {
  const window = await until(() => BrowserWindow.getAllWindows()[0]);
  const evaluate = source => window.webContents.executeJavaScript(source);
  await until(async () => {
    if (!window.webContents.getURL().startsWith('any-desktop://app/?')) return false;
    return evaluate('fetch("/api/rooms").then(r => r.status === 200)').catch(() => false);
  });
  window.setSize(1024, 700);
  await delay(900);

  // force dark theme attribute for visual verification + force greeting visible
  await evaluate(`(() => {
    document.documentElement.dataset.theme = 'dark';
    const greet = document.getElementById('greet');
    if (greet) greet.hidden = false;
    document.body.classList.add('chat-empty');
    return true;
  })()`);
  await delay(900);
  let image = await window.webContents.capturePage();
  writeFileSync(path.join(outDir, 'sig-02-dark-forced.png'), image.toPNG());
  console.log('shot: sig-02-dark-forced');

  const info = await evaluate(`(() => {
    const s = document.querySelector('.sig-s1');
    const g = document.querySelector('.sig-g2');
    return {
      silver: s ? getComputedStyle(s).stopColor : 'missing',
      gold: g ? getComputedStyle(g).stopColor : 'missing',
      greetW: document.querySelector('.greet-mark') ? Math.round(document.querySelector('.greet-mark').getBoundingClientRect().width) : -1
    };
  })()`);
  console.log('dark stops: ' + JSON.stringify(info));

  // back to light + greeting forced, for the greet size check
  await evaluate(`(() => { document.documentElement.dataset.theme = 'light'; return true; })()`);
  await delay(700);
  image = await window.webContents.capturePage();
  writeFileSync(path.join(outDir, 'sig-03-light-greet.png'), image.toPNG());
  console.log('shot: sig-03-light-greet');

  app.quit();
}

run().catch(e => { console.error(e); app.exit(1); });
