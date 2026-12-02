const { mkdtempSync, mkdirSync, writeFileSync, appendFileSync } = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const { setTimeout: delay } = require('node:timers/promises');
const { app, BrowserWindow } = require('electron');
const scratch = mkdtempSync(path.join(os.tmpdir(), 'any-ui-theme-'));
const outDir = process.env.UI_SHOT_DIR || path.join(__dirname, '..', '..', 'reports', 'ui-redesign', 'v5');
mkdirSync(outDir, { recursive: true });
const logPath = path.join(outDir, 'theme-switch.log');
const log = message => { appendFileSync(logPath, message + '\n'); console.log(message); };
app.setPath('userData', path.join(scratch, 'profile'));
process.env.ROUNDTABLE_LOG_DIR = path.join(scratch, 'data');
process.env.ROUNDTABLE_LAN_PORT = '0';
process.env.ROUNDTABLE_TAILSCALE_PORT = '0';
process.env.ROUNDTABLE_PORT = '8795';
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
  const room = await evaluate(`post('/api/rooms/new', {title:'theme', participants:[]}).then(([ok,result])=>ok && result.id)`);
  await evaluate(`switchRoom(${JSON.stringify(room)})`);
  await until(() => evaluate('document.getElementById("send").disabled === false').catch(() => false), 10000)
    .catch(() => log('send button still disabled after room load; continuing with theme-only checks'));
  await delay(500);

  const computed = `(() => ({
    theme: document.documentElement.dataset.theme || 'system',
    body: getComputedStyle(document.body).backgroundColor,
    mainCard: getComputedStyle(document.getElementById('mainCard')).backgroundColor,
    feed: getComputedStyle(document.getElementById('feed')).backgroundColor,
    rooms: getComputedStyle(document.getElementById('rooms')).backgroundColor,
    composer: getComputedStyle(document.querySelector('.composer-box')).backgroundColor,
    send: getComputedStyle(document.getElementById('send')).backgroundColor,
    sendFg: getComputedStyle(document.getElementById('send')).color
  }))()`;
  const initial = await evaluate(computed);
  log('initial default theme: ' + JSON.stringify(initial));
  const lightSendOk = (initial.send === 'rgb(29, 28, 26)' && initial.sendFg === 'rgb(255, 255, 255)') ||
    (initial.send === 'rgb(240, 239, 235)' && initial.sendFg === 'rgb(155, 150, 140)');
  if (initial.theme !== 'light' || initial.body !== 'rgb(244, 243, 240)' ||
      initial.mainCard !== 'rgb(255, 255, 255)' || initial.feed !== 'rgba(0, 0, 0, 0)' ||
      initial.rooms !== 'rgba(0, 0, 0, 0)' || initial.composer !== 'rgb(255, 255, 255)' || !lightSendOk) {
    throw Error('default light theme computed colors mismatch: ' + JSON.stringify(initial));
  }

  async function openSettings() {
    await evaluate(`(() => {
      document.getElementById('accountBtn')?.click();
      const btn = document.getElementById('openSettingsBtn');
      if (btn) btn.click(); else window.openAppSettings?.('general');
      return true;
    })()`);
    await until(() => evaluate('Boolean(document.getElementById("appSettingsModal"))').catch(() => false), 10000);
    await delay(350);
  }
  async function closeSettings() {
    await evaluate(`document.getElementById('settingsCloseBtn')?.click()`);
    await delay(450);
  }
  async function chooseTheme(theme) {
    await evaluate(`(() => {
      const btn = document.querySelector('[data-theme-choice="${theme}"]');
      if (btn) { btn.click(); return 'clicked'; }
      return 'missing';
    })()`).then(result => {
      if (result !== 'clicked') throw Error('theme button missing: ' + theme);
    });
    const themeApplied = theme === 'system' ? '!document.documentElement.dataset.theme' : `document.documentElement.dataset.theme === ${JSON.stringify(theme)}`;
    await until(() => evaluate(themeApplied).catch(() => false), 8000);
    await delay(1600);
  }

  await openSettings();
  await chooseTheme('dark');
  const dark = await evaluate(computed);
  log('after dark switch: ' + JSON.stringify(dark));
  const darkSendOk = (dark.send === 'rgb(236, 234, 227)' && dark.sendFg === 'rgb(25, 24, 22)') ||
    (dark.send === 'rgb(38, 37, 34)' && dark.sendFg === 'rgb(122, 118, 108)');
  if (dark.theme !== 'dark' || dark.body !== 'rgb(18, 17, 16)' ||
      dark.mainCard !== 'rgb(29, 28, 26)' || dark.feed !== 'rgba(0, 0, 0, 0)' ||
      dark.rooms !== 'rgba(0, 0, 0, 0)' || dark.composer !== 'rgb(41, 40, 38)' || !darkSendOk) {
    throw Error('dark theme computed colors mismatch: ' + JSON.stringify(dark));
  }
  await closeSettings();

  let image;
  for (let attempt = 0; attempt < 4 && !image; attempt++) {
    image = await window.webContents.capturePage().catch(() => null);
    if (!image) await delay(1200);
  }
  if (!image) throw Error('capturePage failed repeatedly');
  writeFileSync(path.join(outDir, '07-dark-theme.png'), image.toPNG());
  log('dark shot done');

  await openSettings();
  await chooseTheme('light');
  const lightAgain = await evaluate(computed);
  log('after light switch back: ' + JSON.stringify(lightAgain));
  if (lightAgain.theme !== 'light' || lightAgain.body !== 'rgb(244, 243, 240)' ||
      lightAgain.mainCard !== 'rgb(255, 255, 255)' || lightAgain.feed !== 'rgba(0, 0, 0, 0)' ||
      lightAgain.rooms !== 'rgba(0, 0, 0, 0)' || lightAgain.composer !== 'rgb(255, 255, 255)') {
    throw Error('light theme after switching back mismatch: ' + JSON.stringify(lightAgain));
  }

  await closeSettings();
  await openSettings();
  await chooseTheme('system');
  const system = await evaluate(`(() => {
    const host = document.createElement('div');
    host.className = 'msg me';
    host.style.cssText = 'position:fixed;left:-9999px;top:0';
    const body = document.createElement('div');
    body.className = 'body';
    host.appendChild(body);
    document.body.appendChild(host);
    const darkOs = matchMedia('(prefers-color-scheme: dark)').matches;
    const result = {
      theme: document.documentElement.dataset.theme || 'system',
      osDark: darkOs,
      body: getComputedStyle(document.body).backgroundColor,
      bubble: getComputedStyle(body).backgroundColor
    };
    host.remove();
    return result;
  })()`);
  log('after system choice: ' + JSON.stringify(system));
  const expectedBody = system.osDark ? 'rgb(18, 17, 16)' : 'rgb(244, 243, 240)';
  const expectedBubble = system.osDark ? 'rgb(46, 44, 40)' : 'rgb(240, 239, 235)';
  if (system.theme !== 'system' || system.body !== expectedBody || system.bubble !== expectedBubble) {
    throw Error('system theme computed colors mismatch: ' + JSON.stringify(system));
  }
  log('theme switch light<->dark and system passed');
  app.exit(0);
}
run().catch(e => { console.error(e); log('fatal: ' + (e.stack || e)); app.exit(1); });
