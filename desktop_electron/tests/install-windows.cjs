const assert = require('node:assert/strict');
const { execFileSync, spawn } = require('node:child_process');
const { once } = require('node:events');
const fs = require('node:fs');
const net = require('node:net');
const os = require('node:os');
const path = require('node:path');
const { setTimeout: delay } = require('node:timers/promises');

const testInstaller = path.resolve(process.argv[2] || '');
const production = process.argv[3] === '--production';
if (production) assert.equal(process.env.RUNNER_ENVIRONMENT, 'github-hosted', 'Production smoke tests require a disposable hosted runner');
assert.match(path.basename(testInstaller), production ? /^AnY-Setup-\d+\.\d+\.\d+\.exe$/ : /^AnY-Setup-\d+\.\d+\.\d+-test\.exe$/);
const previousInstaller = production ? path.resolve(process.argv[4] || '') : null;
if (previousInstaller) {
  assert.match(path.basename(previousInstaller), /^AnY-Setup-\d+\.\d+\.\d+\.exe$/);
  assert.notEqual(path.basename(previousInstaller), path.basename(testInstaller));
}
const expectedVersion = path.basename(testInstaller).match(/\d+\.\d+\.\d+/)[0];
const scratch = fs.mkdtempSync(path.join(os.tmpdir(), 'any-install-test-'));
const install = path.join(scratch, 'application');
const data = path.join(install, 'data');
const sentinel = path.join(data, 'keep.txt');
const shell = path.join(install, 'AnY.exe');
const core = path.join(install, 'resources', 'core', 'AnYCore.exe');
const uninstall = path.join(install, 'unins000.exe');
const profile = path.join(scratch, 'profile');
const silent = ['/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART'];
const setupArgs = [...silent, '/NOCLOSEAPPLICATIONS', '/TASKS=', '/DIR=' + install];

function canonical(file) {
  return fs.realpathSync.native(file).toLowerCase();
}

function run(file, args) {
  try {
    execFileSync(file, args, { stdio: 'ignore', windowsHide: true, timeout: 120000 });
    return 0;
  } catch (error) {
    if (Number.isInteger(error.status)) return error.status;
    throw error;
  }
}

async function test() {
  fs.mkdirSync(data, { recursive: true });
  fs.writeFileSync(sentinel, 'retain existing data');
  if (previousInstaller) {
    assert.equal(run(previousInstaller, setupArgs), 0, 'The deployed version must install before the upgrade');
    assert.ok(fs.existsSync(uninstall));
  }
  fs.mkdirSync(path.join(install, '_internal'), { recursive: true });
  assert.equal(run(testInstaller, setupArgs), 0);
  assert.equal(fs.existsSync(path.join(install, '_internal')), false);
  assert.ok(fs.existsSync(shell) && fs.existsSync(core));
  assert.ok(fs.existsSync(path.join(install, 'resources', 'ui', 'index.html')));
  assert.equal(fs.readFileSync(sentinel, 'utf8'), 'retain existing data');

  const socket = net.createServer();
  socket.listen(0, '127.0.0.1');
  await once(socket, 'listening');
  const port = socket.address().port;
  await new Promise(resolve => socket.close(resolve));
  const env = { ...process.env, ROUNDTABLE_PORT: String(port), ROUNDTABLE_LAN_PORT: '0',
    ROUNDTABLE_TAILSCALE_PORT: '0' };
  delete env.ROUNDTABLE_LOG_DIR;
  const app = spawn(shell, ['--user-data-dir=' + profile], {
    cwd: install, env, stdio: 'ignore', windowsHide: true,
  });
  const exited = once(app, 'exit');
  const base = 'http://127.0.0.1:' + port;
  let token;
  let probe = 'no response';
  try {
    const deadline = Date.now() + 70000;
    while (Date.now() < deadline && app.exitCode === null) {
      const page = await fetch(base + '/', { signal: AbortSignal.timeout(1500) }).catch(error => {
        probe = error.cause?.code || error.name;
        return null;
      });
      if (page) probe = 'HTTP ' + page.status;
      if (page?.ok) {
        token = /name="rt-token" content="([^"]+)"/.exec(await page.text())?.[1];
        if (token && token !== '__RT_TOKEN__') break;
        token = undefined;
      }
      await delay(250);
    }
    assert.ok(token, `The installed app must start its core (last probe: ${probe}; desktop exit: ${app.exitCode})`);
    const runtime = await (await fetch(base + '/api/server/runtime', { headers: { 'X-RT-Token': token } })).json();
    assert.equal(canonical(runtime.data), canonical(data));
    assert.equal(canonical(runtime.install), canonical(core));
    assert.notEqual(run(testInstaller, setupArgs), 0, 'Setup must block while the app is running');
    assert.notEqual(run(uninstall, silent), 0, 'Uninstall must block while the app is running');
    assert.equal(app.exitCode, null);
    const info = await (await fetch(base + '/api/server/info')).json();
    assert.equal(info.version, expectedVersion, 'The installed core must be the version under test');
  } finally {
    app.kill();
    await Promise.race([exited, delay(5000)]);
    if (token) {
      await fetch(base + '/api/server/exit', {
        method: 'POST', body: '{}', headers: { 'X-RT-Token': token }, signal: AbortSignal.timeout(3000),
      }).catch(() => {});
    }
  }
  assert.equal(run(testInstaller, setupArgs), 0, 'Overlay install must succeed after exit');
  assert.equal(run(uninstall, silent), 0);
  assert.equal(fs.existsSync(shell), false);
  assert.equal(fs.readFileSync(sentinel, 'utf8'), 'retain existing data');
  console.log('Installed startup, runtime locks, overlay install and uninstall data retention passed.');
}

test().catch(error => {
  console.error(error);
  for (const file of [path.join(profile, 'startup.log'), path.join(data, 'any.log'), path.join(data, 'bridge.log')]) {
    if (fs.existsSync(file)) console.error(file + '\n' + fs.readFileSync(file, 'utf8').slice(-6000));
  }
  console.error('Test files:', scratch);
  process.exitCode = 1;
});
