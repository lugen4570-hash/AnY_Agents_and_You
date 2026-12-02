// UI redesign screenshot capture — not part of the shipped test suite.
const { appendFileSync, mkdtempSync, mkdirSync } = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const { setTimeout: delay } = require('node:timers/promises');
const { app, BrowserWindow } = require('electron');

const scratch = mkdtempSync(path.join(os.tmpdir(), 'any-ui-shots-'));
const outDir = process.env.UI_SHOT_DIR || path.join(__dirname, '..', '..', 'reports', 'ui-redesign', 'v5');
mkdirSync(outDir, { recursive: true });
const log = message => { appendFileSync(path.join(outDir, 'capture.log'), message + '\n'); console.log(message); };
app.setPath('userData', path.join(scratch, 'profile'));
process.env.ROUNDTABLE_LOG_DIR = path.join(scratch, 'data');
process.env.ROUNDTABLE_LAN_PORT = '0';
process.env.ROUNDTABLE_TAILSCALE_PORT = '0';
process.env.ROUNDTABLE_PORT = '8791';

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
  await delay(600);
  let image;
  for (let attempt = 0; attempt < 5 && !image; attempt++) {
    image = await window.webContents.capturePage().catch(() => null);
    if (!image) await delay(1200);
  }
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
  await delay(800);
  const room = await evaluate(`post('/api/rooms/new', {title:'界面走查演示', participants:[]}).then(([ok,result])=>ok && result.id)`);
  log('room: ' + room);
  if (room) {
    await evaluate(`switchRoom(${JSON.stringify(room)})`);
    await delay(1200);
  }

  // 1. empty session, default size 1024x700
  window.unmaximize();
  window.setSize(1024, 700);
  await delay(600);
  await shot(window, '01-empty-1024x700');

  // 2. maximized
  window.maximize();
  await delay(700);
  await shot(window, '02-empty-maximized');
  window.unmaximize();
  await delay(500);

  // 3. narrow window 800
  window.setSize(800, 700);
  await delay(600);
  await shot(window, '03-empty-800');
  window.setSize(1024, 700);
  await delay(500);

  // 4. sidebar hover state — move mouse over the project/session area
  try {
    const pos = await evaluate(`(() => {
      const el = document.querySelector('#roomList a') || document.querySelector('.projects-section');
      if (!el) return null;
      const r = el.getBoundingClientRect();
      return { x: Math.round(r.left + r.width / 2), y: Math.round(r.top + r.height / 2) };
    })()`);
    if (pos) {
      window.webContents.sendInputEvent({ type: 'mouseMove', x: pos.x, y: pos.y });
      await delay(400);
    }
    await shot(window, '05-sidebar-hover');
  } catch (e) { log('hover shot failed: ' + e.message); }

  // 5. conversation with messages — post through the real room API, then wait for the feed.
  if (room) {
    const route = `/api/r/${encodeURIComponent(room)}/send`;
    await evaluate(`post(${JSON.stringify(route)}, {text:'帮我把这个界面的配色再检查一遍，看看有没有残留冷色。'})`).catch(e => log('send1 err ' + e.message));
    await evaluate(`post(${JSON.stringify(route)}, {text:'另外把空会话页的布局和间距也顺便过一遍。'})`).catch(()=>{});
    await until(() => evaluate(`document.getElementById('feed').textContent.includes('残留冷色')`).catch(() => false), 12000)
      .catch(() => log('conversation messages did not arrive before capture'));
    // Add one locally rendered AI answer so the capture covers transparent member messages too.
    await evaluate(`(() => {
      if (!document.querySelector('#feed .msg.ai') && typeof add === 'function') {
        add({id:'ui-v5-demo-ai',speaker:'claude',time:'12:30',text:'我看了一遍：主画布保持纯白，成员正文不再垫卡片，只有运行状态点保留品牌金色。'});
      }
      return true;
    })()`).catch(e => log('ai demo render failed: ' + e.message));
    await delay(800);
  }
  await shot(window, '04-conversation');

  // 6. settings / modal — use the real entry first, then wait for the settings shell.
  await evaluate(`(() => {
    document.getElementById('accountBtn')?.click();
    const btn = document.getElementById('openSettingsBtn');
    if (btn) btn.click();
    else window.openAppSettings?.('general');
    return true;
  })()`);
  await until(() => evaluate('Boolean(document.getElementById("appSettingsModal"))').catch(() => false), 10000);
  await delay(700);
  await shot(window, '06-settings');

  // 7. clipboard / undo shortcuts in the composer textarea
  try {
    await evaluate(`(() => { const ta = document.getElementById('ta'); ta.focus(); ta.value=''; return true; })()`);
    const typeChar = ch => {
      window.webContents.sendInputEvent({ type: 'keyDown', keyCode: ch });
      window.webContents.sendInputEvent({ type: 'char', keyCode: ch });
      window.webContents.sendInputEvent({ type: 'keyUp', keyCode: ch });
    };
    for (const ch of 'abc') typeChar(ch);
    await delay(200);
    const accel = async key => {
      window.webContents.sendInputEvent({ type: 'keyDown', keyCode: key, modifiers: ['control'] });
      window.webContents.sendInputEvent({ type: 'keyUp', keyCode: key, modifiers: ['control'] });
      await delay(120);
    };
    await accel('a'); // select all
    await accel('c'); // copy
    await accel('z'); // undo typing -> empty (proves ctrl+z works)
    const afterUndo = await evaluate(`document.getElementById('ta').value`);
    await accel('v'); // paste -> should restore abc (proves copy+paste)
    await delay(200);
    const afterPaste = await evaluate(`document.getElementById('ta').value`);
    log('clipboard test: afterUndo=' + JSON.stringify(afterUndo) + ' afterPaste=' + JSON.stringify(afterPaste));
  } catch (e) { log('clipboard test failed: ' + e.message); }

  log('done');
  app.exit(0);
}

const watchdog = setTimeout(() => { log('watchdog timeout'); app.exit(1); }, 110000);
watchdog.unref();
run().catch(error => { log('fatal: ' + (error.stack || error)); app.exit(1); });
