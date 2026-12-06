const fs = require('node:fs');
const path = require('node:path');
const { spawn } = require('node:child_process');
const { setTimeout: delay } = require('node:timers/promises');
const { net } = require('electron');

function readDistribution(app) {
  if (!app.isPackaged) return null;
  const metaPath = path.join(process.resourcesPath, 'distribution.json');
  try {
    if (fs.existsSync(metaPath)) {
      const parsed = JSON.parse(fs.readFileSync(metaPath, 'utf8'));
      if (parsed && typeof parsed === 'object') return parsed;
    }
  } catch { /* ignore unreadable distribution metadata */ }
  return null;
}

function isMsixRuntime(app, distribution) {
  if (process.platform !== 'win32' || !app.isPackaged) return false;
  if (process.windowsStore === true) return true;
  if (distribution?.format === 'msix' || distribution?.channel === 'microsoft_store') return true;
  return /[\\/]windowsapps[\\/]/i.test(process.execPath || '');
}

function hasExistingUserData(dir) {
  if (!dir || !fs.existsSync(dir)) return false;
  return ['meetings', 'devices.json', 'connections.json', 'agent_settings.json'].some(
    entry => fs.existsSync(path.join(dir, entry))
  );
}

function ensureMsixDataDir(homeDir, localAppDataDir) {
  // Store MSIX data in a non-virtualized user folder so it survives uninstall/reinstall
  // and stays visible to external CLIs (Claude Code, Codex, Gemini CLI, AnY CLI).
  const target = path.join(homeDir, '.any', 'data');
  if (!fs.existsSync(target)) {
    const legacy = localAppDataDir ? path.join(localAppDataDir, 'Programs', 'AnY', 'data') : '';
    if (legacy && hasExistingUserData(legacy)) {
      try {
        fs.mkdirSync(path.dirname(target), { recursive: true });
        fs.cpSync(legacy, target, { recursive: true, errorOnExist: false });
      } catch {
        fs.mkdirSync(target, { recursive: true });
      }
    } else {
      fs.mkdirSync(target, { recursive: true });
    }
  }
  return target;
}

function locateCore(app) {
  const root = path.resolve(__dirname, '..');
  const cwd = app.isPackaged ? path.join(process.resourcesPath, 'core') : root;
  const script = path.join(root, 'roundtable.py');
  const executable = path.join(cwd, process.platform === 'win32' ? 'AnYCore.exe' : 'AnYCore');
  const distribution = readDistribution(app);
  const msix = isMsixRuntime(app, distribution);
  const support = path.join(app.getPath('home'), 'Library', 'Application Support');
  const macData = path.join(support, 'AnY');
  const legacyMacData = path.join(support, 'Cojam');
  const localAppData = process.env.LOCALAPPDATA || path.join(app.getPath('home'), 'AppData', 'Local');
  const msixHome = process.env.ANY_HOME_DIR || app.getPath('home');
  const windowsData = msix
    ? ensureMsixDataDir(msixHome, localAppData)
    : path.join(path.dirname(process.execPath), 'data');
  const portable = process.env.PORTABLE_EXECUTABLE_DIR;
  const defaultData = !app.isPackaged ? path.join(root, 'data')
    : portable ? path.join(portable, 'data')
    : process.platform === 'darwin' ? (!fs.existsSync(macData) && fs.existsSync(legacyMacData) ? legacyMacData : macData)
    : windowsData;
  const versionFile = app.isPackaged
    ? path.join(process.resourcesPath, 'version.py') : path.join(root, 'bridge', 'version.py');
  return {
    cwd,
    executable: app.isPackaged ? executable : (process.env.ROUNDTABLE_PYTHON?.trim() ||
      (process.platform === 'win32' ? 'python' : 'python3')),
    args: app.isPackaged ? [] : [script],
    install: app.isPackaged ? executable : root,
    data: path.resolve(cwd, process.env.ROUNDTABLE_LOG_DIR || defaultData),
    versionFile,
    distribution,
    isMsix: msix,
  };
}

function samePath(left, right) {
  if (!left || !right) return false;
  const normalize = value => {
    const canonical = fs.realpathSync.native(value);
    return process.platform === 'win32' ? canonical.toLowerCase() : canonical;
  };
  try { return normalize(left) === normalize(right); }
  catch { return false; }
}

function coreEnvironment(app, location, port) {
  const env = { ...process.env, ROUNDTABLE_NO_BROWSER: '1', ROUNDTABLE_OWNER_LIFECYCLE: '1',
    ROUNDTABLE_LOG_DIR: location.data, ROUNDTABLE_PORT: String(port) };
  if (app.isPackaged) env.ROUNDTABLE_CORE_BOOT_LOG = '1';
  if (location.isMsix || location.distribution?.channel === 'microsoft_store') {
    env.ANY_DISTRIBUTION_CHANNEL = location.distribution?.channel || 'microsoft_store';
    if (location.distribution?.storeUrl) env.ANY_STORE_URL = location.distribution.storeUrl;
  }
  if (process.platform === 'darwin') {
    const home = app.getPath('home');
    env.PATH = [
      path.join(home, '.local', 'bin'), path.join(home, '.npm-global', 'bin'),
      '/opt/homebrew/bin', '/usr/local/bin', env.PATH || '/usr/bin:/bin',
    ].join(path.delimiter);
    if (app.isPackaged && !env.SSL_CERT_FILE && !env.SSL_CERT_DIR) {
      env.SSL_CERT_FILE = path.join(location.cwd, 'ca.pem');
    }
  }
  return env;
}

function createCore(app) {
  const location = locateCore(app);
  const basePort = Number(process.env.ROUNDTABLE_PORT || '8765');
  if (!Number.isInteger(basePort) || basePort < 1 || basePort > 65535) throw Error('AnY 本机端口无效。');
  let port = basePort;
  let origin = `http://127.0.0.1:${port}`;
  let token = '';
  let child;
  let childError;

  function setPort(nextPort) {
    port = nextPort;
    origin = `http://127.0.0.1:${port}`;
  }

  function request(route, options = {}) {
    // Assign pathname/search independently so a route can never replace the core origin.
    const url = new URL(origin + route);
    if (url.origin !== origin || !route.startsWith('/')) throw Error('AnY 本机请求地址无效。');
    const headers = new Headers(options.headers);
    if (token) headers.set('X-RT-Token', token);
    // Keep loopback response streaming off Node's Undici HTTP parser.
    return net.fetch(url.href, { ...options, headers, redirect: 'error', cache: 'no-store', credentials: 'omit',
      signal: options.signal || AbortSignal.timeout(3000) });
  }

  async function identity({ starting = false } = {}) {
    let response;
    try {
      response = await request('/api/server/info', { signal: AbortSignal.timeout(750) });
    } catch (error) {
      if (error.message === 'net::ERR_CONNECTION_REFUSED' || (starting && error.name === 'TimeoutError')) return null;
      const err = Error(`无法连接本机端口 ${port}，请检查是否被其他程序占用。`);
      err.portOccupied = true;
      throw err;
    }
    if (!response.ok) {
      const err = Error(`本机端口 ${port} 已被其他程序占用。`);
      err.portOccupied = true;
      throw err;
    }
    const info = await response.json().catch(() => null);
    if (info?.app !== 'AI Bridge') {
      const err = Error(`本机端口 ${port} 已被其他程序占用。`);
      err.portOccupied = true;
      throw err;
    }
    return info;
  }

  async function pickAvailablePort() {
    const maxAttempts = 35;
    for (let offset = 0; offset < maxAttempts; offset++) {
      const candidate = basePort + offset;
      if (candidate > 65535) break;
      setPort(candidate);
      try {
        const info = await identity();
        if (!info) return null;
        return info;
      } catch (error) {
        if (error && error.portOccupied) continue;
        throw error;
      }
    }
    setPort(basePort);
    throw Error(`本机端口 ${basePort}-${Math.min(65535, basePort + maxAttempts - 1)} 均已被占用，请释放端口后重试。`);
  }

  async function connect() {
    token = '';
    const versionText = fs.readFileSync(location.versionFile, 'utf8');
    const version = /^VERSION\s*=\s*"([^"]+)"/m.exec(versionText)?.[1];
    const revision = Number(/^API_REVISION\s*=\s*(\d+)/m.exec(versionText)?.[1]);
    let info = await pickAvailablePort();
    if (!info) {
      if (!child) {
        childError = null;
        child = spawn(location.executable, location.args, {
          cwd: location.cwd, windowsHide: true, stdio: 'ignore',
          env: coreEnvironment(app, location, port),
        });
        child.once('error', error => { childError = error; child = null; });
        child.once('exit', (code, signal) => {
          childError = Error(`后台退出（${signal || code}）。`);
          child = null;
        });
      }
      const deadline = Date.now() + 60000;
      while (!info && Date.now() < deadline) {
        if (childError) throw Error(`无法启动 AnY 本机核心。 ${childError.message}`);
        await delay(250);
        // The port can accept TCP before the core starts serving HTTP.
        info = await identity({ starting: true });
      }
      if (!info) throw Error('AnY 本机核心启动超时。请查看日志后重试。');
    }
    if (!version || !Number.isSafeInteger(revision) || info.version !== version || info.api_revision !== revision) {
      throw Error('本机核心版本与桌面端不一致。请先退出旧版 AnY，再重试。');
    }
    const page = await request('/');
    const credential = page.ok && /name="rt-token" content="([a-zA-Z0-9_-]+)"/.exec(await page.text())?.[1];
    if (!credential || credential === '__RT_TOKEN__') throw Error('无法验证本机核心身份。');
    const response = await request('/api/server/runtime', { headers: { 'X-RT-Token': credential } });
    const runtime = response.ok && await response.json();
    if (!samePath(runtime?.install, location.install) || !samePath(runtime?.data, location.data)) {
      throw Error('端口上已有另一份 AnY。请先退出它，再打开当前桌面应用。');
    }
    token = credential;
  }

  async function lease(tab, action) {
    const response = await request('/api/ui/session', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ tab, action, instance: tab }),
    });
    if (!response.ok) throw Error('无法连接本机核心，请重试。');
  }

  return {
    connect, lease, request,
    get origin() { return origin; },
    get port() { return port; },
    log: path.join(location.data, 'bridge.log'),
  };
}

module.exports = { createCore, ensureMsixDataDir, isMsixRuntime, readDistribution };
