const { app, BrowserWindow, Menu, dialog, ipcMain, net, protocol, session, shell } = require('electron');
const { randomBytes } = require('node:crypto');
const fsSync = require('node:fs');
const fs = require('node:fs/promises');
const path = require('node:path');
const { pathToFileURL } = require('node:url');
const { createCore, isMsixRuntime, readDistribution } = require('./core.cjs');

const scheme = 'any-desktop';
const origin = `${scheme}://app`;
const startup = `${origin}/renderer/startup.html`;
const assets = app.isPackaged ? path.join(process.resourcesPath, 'ui') : path.join(__dirname, '..');
const renderer = path.join(__dirname, 'renderer');
const tab = randomBytes(24).toString('base64url');
if (process.platform === 'win32' && app.isPackaged && app.name === 'AnY' && !isMsixRuntime(app, readDistribution(app))) {
  app.setAppUserModelId('com.any.desktop');
}
if (process.platform === 'darwin' && app.isPackaged) {
  // Keep Chromium from creating the primary workbench folder before legacy data discovery.
  app.setPath('userData', path.join(app.getPath('appData'), 'AnY Electron'));
}
const csp = "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; " +
  "connect-src 'self' wss:; img-src 'self' data: blob: https:; media-src 'self' data: blob:; " +
  "frame-src 'self' about: blob:; object-src 'none'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'";

protocol.registerSchemesAsPrivileged([{
  scheme, privileges: { standard: true, secure: true, supportFetchAPI: true, stream: true, codeCache: true },
}]);

let window;
let core;
let status = { phase: 'starting', message: '正在连接本机核心…' };
let connection;
let heartbeat;
let heartbeatTimer;
let closing = false;
let mayClose = false;
let updating = false;
let updatePoll = null;
let workspaceQuery = `?owner_tab=${tab}&native_shell=1`;

function setStatus(phase, message) {
  status = { phase, message };
  if (window && !window.isDestroyed()) window.webContents.send('desktop:status', status);
}

async function logStartupError(error) {
  const directory = app.getPath('userData');
  try {
    await fs.mkdir(directory, { recursive: true });
    await fs.appendFile(path.join(directory, 'startup.log'), `${new Date().toISOString()} ${error.stack || error}\n`);
  } catch (logError) {
    console.error(error, logError);
  }
}

function rememberWorkspace() {
  const url = new URL(window.webContents.getURL() || startup);
  if (url.pathname === '/') workspaceQuery = url.search;
}

function connect(message = '正在连接本机核心…') {
  if (connection || closing || updating) return;
  connection = (async () => {
    setStatus('starting', message);
    try {
      core ||= createCore(app);
      await core.connect();
      if (closing) return;
      await core.lease(tab, 'open');
      setStatus('ready', '本机核心已连接');
      await window.loadURL(origin + '/' + workspaceQuery);
      heartbeatTimer = setInterval(tick, 5000);
    } catch (error) {
      setStatus('error', error.message);
      await logStartupError(error);
    }
  })().finally(() => { connection = null; });
}

function tick() {
  if (heartbeat || closing || updating) return;
  heartbeat = core.lease(tab, 'open').catch(async () => {
    if (closing || updating) return;
    clearInterval(heartbeatTimer);
    rememberWorkspace();
    const message = '与本机核心的连接中断，正在重新连接…';
    setStatus('starting', message);
    await window.loadURL(startup);
    connect(message);
  }).catch(error => setStatus('error', error.message))
    .finally(() => { heartbeat = null; });
}

function stopUpdatePoll() {
  clearInterval(updatePoll);
  updatePoll = null;
}

// An in-app update replaces the shell executable, so the shell must leave once
// the installer takes over. Reconnecting here would spawn a stale core and lock
// the files the installer needs to replace.
async function quitForUpdate() {
  if (updating) return;
  updating = true;
  if (!core) { updating = false; return; }
  await new Promise(resolve => setTimeout(resolve, 400));
  let confirmed;
  try {
    const response = await core.request('/api/update/status');
    confirmed = response.ok && (await response.json()).state === 'installing';
  } catch {
    confirmed = true;  // The core is already exiting, which only the installer causes here.
  }
  if (!confirmed) { updating = false; return; }
  clearInterval(heartbeatTimer);
  stopUpdatePoll();
  closing = true;
  mayClose = true;
  if (window && !window.isDestroyed()) window.close();
  app.quit();
}

async function pollUpdateState() {
  if (updating) { stopUpdatePoll(); return; }
  try {
    const response = await core.request('/api/update/status');
    if (!response.ok) return;
    const data = await response.json();
    if (data.state === 'installing') void quitForUpdate();
    else if (data.state !== 'downloading') stopUpdatePoll();
  } catch { /* keep polling while a download is in flight */ }
}

function watchUpdateState(state) {
  if (updating) return;
  if (state === 'installing') { void quitForUpdate(); return; }
  if (state === 'downloading' && !updatePoll) {
    updatePoll = setInterval(pollUpdateState, 1500);
    if (typeof updatePoll.unref === 'function') updatePoll.unref();
  }
}

async function fileResponse(filename) {
  return net.fetch(pathToFileURL(filename).href).catch(() => new Response(null, { status: 404 }));
}

async function serve(request) {
  const url = new URL(request.url);
  if (url.host !== 'app' || url.username || url.password) return new Response(null, { status: 404 });
  const route = url.pathname;
  if (route === '/') {
    let html = await fs.readFile(path.join(assets, 'index.html'), 'utf8');
    html = html.replace('__RT_TOKEN__', '').replace('</head>',
      `<meta name="any-browser-origin" content="${core.origin}">
      <link rel="stylesheet" href="/renderer/workspace.css">
      <script src="/renderer/workspace.js" defer></script></head>`);
    return new Response(html, { headers: { 'Content-Type': 'text/html; charset=utf-8', 'Content-Security-Policy': csp } });
  }
  if (route === '/renderer/startup.html') {
    let page = await fileResponse(path.join(renderer, 'startup.html'));
    if (!page.ok) page = await fileResponse(path.join(__dirname, 'startup-fallback.html'));
    return new Response(page.body, { status: page.status, headers: {
      'Content-Type': 'text/html; charset=utf-8', 'Content-Security-Policy': csp,
    } });
  }
  if (/^\/renderer\/[\w.-]+$/.test(route) && !route.endsWith('.html')) {
    return fileResponse(path.join(renderer, path.basename(route)));
  }
  if (/^\/static\/[\w.-]+$/.test(route) && !route.endsWith('.html') && route !== '/static/member-connector.zip') {
    return fileResponse(path.join(assets, 'static', path.basename(route)));
  }
  if (!(route.startsWith('/api/') || route.startsWith('/files/') || route === '/static/member-connector.zip')) {
    return new Response(null, { status: 404 });
  }
  if (request.initiatorOrigin !== origin) return new Response(null, { status: 403 });
  if (!core || status.phase !== 'ready') return Response.json({ error: '本机核心未连接' }, { status: 503 });
  const updateRead = request.method === 'GET' &&
    (route === '/api/update/check' || route === '/api/update/status');
  const updateWrite = request.method === 'POST' &&
    (route === '/api/update/download' || route === '/api/update/install');
  if ((route.startsWith('/api/update/') && !updateRead && !updateWrite) || route === '/api/ui/session') {
    return new Response(null, { status: 403 });
  }
  const headers = new Headers();
  for (const name of ['content-type', 'range']) {
    if (request.headers.has(name)) headers.set(name, request.headers.get(name));
  }
  const body = request.body ? Buffer.from(await request.arrayBuffer()) : undefined;
  if (body?.length > 25 * 1024 * 1024) return Response.json({ error: '文件超过 25 MB' }, { status: 413 });
  try {
    const response = await core.request(route + url.search, {
      method: request.method, headers, body, signal: request.signal,
    });
    const result = new Headers(response.headers);
    result.delete('set-cookie');
    return new Response(response.body, { status: response.status, headers: result });
  } catch {
    return Response.json({ error: '本机核心暂时不可用' }, { status: 503 });
  }
}

function external(value) {
  const url = new URL(value);
  if (['http:', 'https:', 'mailto:'].includes(url.protocol) && !url.username && !url.password) {
    void shell.openExternal(url.href).catch(console.error);
  }
}

async function closeWindow(event) {
  if (mayClose) return;
  if (updating) { mayClose = true; return; }
  event.preventDefault();
  if (closing) return;
  closing = true;
  await heartbeat;
  let busy;
  if (status.phase === 'ready') {
    try {
      const response = await core.request('/api/rooms');
      if (!response.ok) throw Error();
      const { rooms } = await response.json();
      busy = rooms.some(room => room.queued || (Array.isArray(room.running) ? room.running.length : room.running));
    } catch {
      busy = undefined;
    }
    if (busy !== false) {
      const result = await dialog.showMessageBox(window, {
        type: 'warning', buttons: ['继续使用', '关闭 AnY'], defaultId: 0, cancelId: 0,
        message: busy ? '还有任务运行或排队' : '无法确认后台任务状态',
        detail: '关闭最后一个 AnY 窗口可能中断任务。',
      });
      if (result.response === 0) { closing = false; return; }
    }
  }
  await connection;
  clearInterval(heartbeatTimer);
  await core?.lease(tab, 'close').catch(() => {});
  mayClose = true;
  window.close();
}

function desktopPrefsPath() {
  return path.join(app.getPath('userData'), 'desktop-prefs.json');
}

function readDesktopPrefs() {
  try {
    const raw = fsSync.readFileSync(desktopPrefsPath(), 'utf8');
    const parsed = JSON.parse(raw);
    return parsed && typeof parsed === 'object' ? parsed : {};
  } catch {
    return {};
  }
}

async function writeDesktopPrefs(patch) {
  try {
    const next = { ...readDesktopPrefs(), ...patch };
    const file = desktopPrefsPath();
    await fs.mkdir(path.dirname(file), { recursive: true });
    await fs.writeFile(file, JSON.stringify(next, null, 2), 'utf8');
  } catch {
    // Ignore non-fatal preference persistence errors.
  }
}

function captionOverlay(theme) {
  const dark = theme === 'dark';
  return {
    color: dark ? '#121110' : '#f4f3f0',
    symbolColor: dark ? '#eceae3' : '#1d1c1a',
    height: 40,
  };
}

function sendWindowState() {
  if (!window || window.isDestroyed()) return;
  window.webContents.send('desktop:window-state', {
    maximized: window.isMaximized(),
    fullScreen: window.isFullScreen(),
  });
}

function workspaceEventAllowed(event, allowedPath) {
  const frame = event.senderFrame;
  const url = new URL(frame?.url || 'about:blank');
  return event.sender === window.webContents && frame === event.sender.mainFrame &&
    url.protocol === scheme + ':' && url.host === 'app' && (!allowedPath || url.pathname === allowedPath);
}

function registerIpc() {
  function handle(name, action, allowedPath) {
    ipcMain.handle(`desktop:${name}`, event => {
      if (!workspaceEventAllowed(event, allowedPath)) {
        throw Error('此窗口无法调用 AnY 桌面功能。');
      }
      return action();
    });
  }
  ipcMain.on('desktop:titlebar-theme', (event, theme) => {
    const allowed = workspaceEventAllowed(event, '/') || workspaceEventAllowed(event, '/renderer/startup.html');
    if (!allowed || (theme !== 'light' && theme !== 'dark')) return;
    writeDesktopPrefs({ theme });
    if (window && !window.isDestroyed() && typeof window.setTitleBarOverlay === 'function') {
      try { window.setTitleBarOverlay(captionOverlay(theme)); } catch { /* unsupported on this platform */ }
    }
  });
  ipcMain.on('desktop:update-state', (event, state) => {
    if (!workspaceEventAllowed(event, '/') || typeof state !== 'string') return;
    watchUpdateState(state);
  });
  handle('status', () => status);
  handle('window-state', () => ({
    maximized: window.isMaximized(),
    fullScreen: window.isFullScreen(),
  }), '/');
  handle('retry', () => { if (status.phase === 'error') connect(); }, '/renderer/startup.html');
  handle('logs', async () => {
    if (!core) return false;
    const result = await shell.openPath(core.log);
    if (result) await dialog.showMessageBox(window, { message: '暂时没有可打开的本机日志。' });
    return !result;
  });
  async function pick(property) {
    const result = await dialog.showOpenDialog(window, { properties: [property] });
    return result.canceled ? null : result.filePaths[0];
  }
  handle('show-downloaded-update', async () => {
    if (!core || status.phase !== 'ready') return false;
    const response = await core.request('/api/update/status');
    if (!response.ok) return false;
    const update = await response.json();
    if (update.state !== 'downloaded' || typeof update.path !== 'string' || !path.isAbsolute(update.path)) return false;
    const file = await fs.stat(update.path).catch(() => null);
    if (!file?.isFile()) return false;
    shell.showItemInFolder(update.path);
    return true;
  }, '/');
  handle('workdir', () => pick('openDirectory'), '/');
  handle('agent-file', () => pick('openFile'), '/');
  handle('close', () => window.close(), '/');
}

if (!app.requestSingleInstanceLock()) app.quit();
else {
  app.on('second-instance', () => {
    if (window?.isMinimized()) window.restore();
    window?.focus();
  });
  app.on('window-all-closed', () => app.quit());
  app.whenReady().then(async () => {
    const profile = session.fromPartition('persist:any-desktop');
    profile.protocol.handle(scheme, serve);
    profile.setPermissionRequestHandler((_contents, _permission, callback) => callback(false));
    profile.setPermissionCheckHandler(() => false);
    profile.on('will-download', (event, item) => {
      if (!(item.getURL().startsWith(origin + '/') || item.getURL().startsWith('blob:' + origin + '/'))) {
        event.preventDefault();
      }
    });
    const initialPrefs = readDesktopPrefs();
    const initialTheme = initialPrefs.theme === 'dark' ? 'dark' : 'light';
    window = new BrowserWindow({
      title: 'AnY', width: 1280, height: 860, minWidth: 800, minHeight: 600,
      backgroundColor: initialTheme === 'dark' ? '#121110' : '#f4f3f0',
      autoHideMenuBar: true,
      titleBarStyle: 'hidden',
      titleBarOverlay: captionOverlay(initialTheme),
      webPreferences: { session: profile, preload: path.join(__dirname, 'preload.cjs'),
        contextIsolation: true, sandbox: true, nodeIntegration: false },
    });
    window.setMenuBarVisibility(false);
    window.on('maximize', sendWindowState);
    window.on('unmaximize', sendWindowState);
    window.on('enter-full-screen', sendWindowState);
    window.on('leave-full-screen', sendWindowState);
    Menu.setApplicationMenu(Menu.buildFromTemplate([
      ...(process.platform === 'darwin' ? [{ role: 'appMenu' }] : []),
      { label: '编辑', submenu: [{ role: 'undo' }, { role: 'redo' }, { type: 'separator' },
        { role: 'cut' }, { role: 'copy' }, { role: 'paste' }, { role: 'selectAll' }] },
      { label: '窗口', submenu: [{ role: 'minimize' }, { role: 'close' }] },
    ]));
    window.on('page-title-updated', event => event.preventDefault());
    window.on('close', closeWindow);
    window.webContents.on('will-navigate', (event, url) => {
      event.preventDefault();
      external(url);
    });
    window.webContents.setWindowOpenHandler(({ url }) => {
      external(url);
      return { action: 'deny' };
    });
    window.webContents.on('context-menu', (_event, info) => {
      const items = [];
      if (info.isEditable) items.push({ role: 'cut' });
      if (info.selectionText || info.isEditable) items.push({ role: 'copy' });
      if (info.isEditable) items.push({ role: 'paste' }, { role: 'selectAll' });
      if (items.length) Menu.buildFromTemplate(items).popup({ window });
    });
    registerIpc();
    await window.loadURL(startup);
    connect();
  }).catch(async error => {
    await logStartupError(error);
    dialog.showErrorBox('无法打开 AnY', error.message);
    app.exit(1);
  });
}
