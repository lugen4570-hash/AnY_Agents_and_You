const assert = require('node:assert/strict');
const { spawn } = require('node:child_process');
const { once } = require('node:events');
const fs = require('node:fs');
const net = require('node:net');
const os = require('node:os');
const path = require('node:path');
const { setTimeout: delay } = require('node:timers/promises');

const exe = path.resolve(process.argv[2] || path.join(__dirname, '..', 'dist', 'win-unpacked', 'AnY.exe'));

async function main() {
  assert.ok(fs.existsSync(exe), `Packaged executable not found: ${exe}`);
  const distMeta = path.join(path.dirname(exe), 'resources', 'distribution.json');
  assert.ok(fs.existsSync(distMeta), `MSIX distribution.json missing: ${distMeta}`);

  const scratch = fs.mkdtempSync(path.join(os.tmpdir(), 'any-msix-e2e-'));
  const fakeHome = path.join(scratch, 'home');
  const fakeLocal = path.join(scratch, 'local');
  const legacyData = path.join(fakeLocal, 'Programs', 'AnY', 'data');
  fs.mkdirSync(path.join(legacyData, 'meetings'), { recursive: true });
  fs.writeFileSync(path.join(legacyData, 'devices.json'), '{"migrated":true}');
  const profile = path.join(scratch, 'profile');

  const sock = net.createServer();
  sock.listen(0, '127.0.0.1');
  await once(sock, 'listening');
  const port = sock.address().port;
  await new Promise(resolve => sock.close(resolve));

  const env = {
    ...process.env,
    ANY_HOME_DIR: fakeHome,
    USERPROFILE: fakeHome,
    HOME: fakeHome,
    LOCALAPPDATA: fakeLocal,
    ROUNDTABLE_PORT: String(port),
    ROUNDTABLE_LAN_PORT: '0',
    ROUNDTABLE_TAILSCALE_PORT: '0',
  };
  delete env.ROUNDTABLE_LOG_DIR;

  const child = spawn(exe, ['--user-data-dir=' + profile], {
    cwd: path.dirname(exe),
    env,
    stdio: 'ignore',
    windowsHide: true,
  });
  const exited = once(child, 'exit');
  const base = 'http://127.0.0.1:' + port;
  let token;
  try {
    const deadline = Date.now() + 60000;
    while (Date.now() < deadline && child.exitCode === null) {
      const res = await fetch(base + '/', { signal: AbortSignal.timeout(1500) }).catch(() => null);
      if (res?.ok) {
        const html = await res.text();
        const match = /name="rt-token" content="([^"]+)"/.exec(html);
        if (match && match[1] !== '__RT_TOKEN__') {
          token = match[1];
          break;
        }
      }
      await delay(250);
    }
    assert.ok(token, `Packaged MSIX app failed to boot AnYCore (exit: ${child.exitCode})`);
    const headers = { 'X-RT-Token': token };

    const runtime = await (await fetch(base + '/api/server/runtime', { headers })).json();
    const expectedData = fs.realpathSync.native(path.join(fakeHome, '.any', 'data')).toLowerCase();
    assert.equal(fs.realpathSync.native(runtime.data).toLowerCase(), expectedData, 'MSIX must use ~/.any/data');
    assert.equal(fs.readFileSync(path.join(fakeHome, '.any', 'data', 'devices.json'), 'utf8'), '{"migrated":true}');
    assert.equal(fs.existsSync(path.join(path.dirname(exe), 'data')), false, 'MSIX must NOT write next to AnY.exe');

    const upd = await (await fetch(base + '/api/update/check', { headers })).json();
    assert.equal(upd.state, 'store_managed');
    assert.equal(upd.channel, 'microsoft_store');
    assert.equal(upd.can_install, false);
    assert.equal(upd.store_url, 'https://apps.microsoft.com/detail/9NZST5K4R2LT');

    const dl = await fetch(base + '/api/update/download', {
      method: 'POST',
      headers: { ...headers, 'Content-Type': 'application/json' },
      body: '{}',
    });
    assert.equal(dl.status, 409);

    const inst = await fetch(base + '/api/update/install', {
      method: 'POST',
      headers: { ...headers, 'Content-Type': 'application/json' },
      body: '{}',
    });
    assert.equal(inst.status, 409);

    console.log('Packaged MSIX runtime E2E passed:', {
      data: runtime.data,
      updateState: upd.state,
      storeUrl: upd.store_url,
    });
  } finally {
    if (token) {
      await fetch(base + '/api/server/exit', {
        method: 'POST',
        headers: { 'X-RT-Token': token },
        body: '{}',
        signal: AbortSignal.timeout(3000),
      }).catch(() => {});
    }
    child.kill();
    await Promise.race([exited, delay(5000)]);
    await delay(500);
    fs.rmSync(scratch, { recursive: true, force: true });
  }
}

main().catch(error => {
  console.error(error);
  process.exitCode = 1;
});
