const { mkdtempSync, writeFileSync, mkdirSync } = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const { setTimeout: delay } = require('node:timers/promises');
const { app, BrowserWindow } = require('electron');
const scratch = mkdtempSync(path.join(os.tmpdir(), 'any-ui-conv-'));
const outDir = process.env.UI_SHOT_DIR || path.join(__dirname, '..', '..', 'reports', 'ui-redesign', 'v5');
mkdirSync(outDir, { recursive: true });
app.setPath('userData', path.join(scratch, 'profile'));
process.env.ROUNDTABLE_LOG_DIR = path.join(scratch, 'data');
process.env.ROUNDTABLE_LAN_PORT = '0';
process.env.ROUNDTABLE_TAILSCALE_PORT = '0';
process.env.ROUNDTABLE_PORT = '8796';
async function until(check, timeout = 60000) {
  const deadline = Date.now() + timeout;
  while (Date.now() < deadline) {
    const value = await check();
    if (value) return value;
    await delay(250);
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
  const room = await evaluate(`post('/api/rooms/new', {title:'界面走查演示', participants:[]}).then(([ok,result])=>ok && result.id)`);
  console.log('room', room);
  const route = `/api/r/${encodeURIComponent(room)}/send`;
  await evaluate(`post(${JSON.stringify(route)}, {text:'帮我把这个界面的配色再检查一遍，看看有没有残留冷色。'})`);
  await evaluate(`post(${JSON.stringify(route)}, {text:'另外把空会话页的布局和间距也顺便过一遍。'})`);
  await evaluate(`switchRoom(${JSON.stringify(room)})`);
  await until(() => evaluate(`document.getElementById('feed').textContent.includes('残留冷色')`).catch(() => false), 15000);
  await evaluate(`(() => {
    if (!document.querySelector('#feed .msg.ai') && typeof add === 'function') {
      add({id:'ui-v5-conv-ai',speaker:'claude',time:'12:31',text:'成员消息保持透明底，只有用户自己的气泡使用极浅灰。'});
    }
    return true;
  })()`);
  await delay(1200);
  let image;
  for (let i = 0; i < 5 && !image; i++) {
    image = await window.webContents.capturePage().catch(() => null);
    if (!image) await delay(1000);
  }
  writeFileSync(path.join(outDir, '08-conversation-detail.png'), image.toPNG());
  console.log('conv detail shot done');
  app.exit(0);
}
run().catch(e => { console.error(e); app.exit(1); });
