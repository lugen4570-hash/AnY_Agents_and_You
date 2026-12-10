const assert = require('node:assert/strict');
const fs = require('node:fs');
const Module = require('node:module');
const os = require('node:os');
const path = require('node:path');

function loadCore() {
  const origLoad = Module._load;
  Module._load = function (req, ...rest) {
    if (req === 'electron') return { net: {} };
    return origLoad.call(this, req, ...rest);
  };
  try {
    delete require.cache[require.resolve('../core.cjs')];
    return require('../core.cjs');
  } finally {
    Module._load = origLoad;
  }
}

function writeVersionPy(file, version, apiRevision, runtimeAbi) {
  fs.mkdirSync(path.dirname(file), { recursive: true });
  fs.writeFileSync(
    file,
    `VERSION = "${version}"\nCLI_VERSION = "2.8.55"\nAPI_REVISION = ${apiRevision}\nRUNTIME_ABI = ${runtimeAbi}\n`,
    'utf8'
  );
}

function test() {
  const coreMod = loadCore();
  assert.equal(typeof coreMod.resolveBundleState, 'function', 'resolveBundleState must be exported');
  assert.equal(typeof coreMod.rollbackPendingBundle, 'function', 'rollbackPendingBundle must be exported');

  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'any-electron-bundle-'));
  try {
    const baseVersion = path.join(tmp, 'resources', 'version.py');
    const baseAssets = path.join(tmp, 'resources', 'ui');
    const dataDir = path.join(tmp, 'data');
    const appDir = path.join(dataDir, 'app');
    writeVersionPy(baseVersion, '2.9.0', 3, 1);
    fs.mkdirSync(baseAssets, { recursive: true });
    fs.writeFileSync(path.join(baseAssets, 'index.html'), 'base', 'utf8');

    // 1. Missing state.json -> falls back to base
    let resolved = coreMod.resolveBundleState(dataDir, baseVersion, baseAssets, { isPackaged: true });
    assert.equal(resolved.isBundle, false);
    assert.equal(resolved.versionFile, baseVersion);
    assert.equal(resolved.assetsDir, baseAssets);

    // 2. Unpackaged dev mode -> never activates hot bundle
    const genDir = path.join(appDir, 'release-2.9.1-aaaaaaaaaaaa');
    writeVersionPy(path.join(genDir, 'bridge', 'version.py'), '2.9.1', 3, 1);
    fs.writeFileSync(path.join(genDir, 'index.html'), 'hot', 'utf8');
    fs.writeFileSync(path.join(genDir, '.complete'), 'a'.repeat(64) + '\n', 'utf8');
    fs.writeFileSync(
      path.join(appDir, 'state.json'),
      JSON.stringify({
        active: { dir: 'release-2.9.1-aaaaaaaaaaaa', version: '2.9.1', api_revision: 3, runtime_abi: 1, sha256: 'a'.repeat(64) },
        previous: { dir: 'release-2.8.9-bbbbbbbbbbbb', version: '2.8.9', api_revision: 3, runtime_abi: 1, sha256: 'b'.repeat(64) },
        pending: { dir: 'release-2.9.1-aaaaaaaaaaaa', attempts: 0 },
      }),
      'utf8'
    );
    resolved = coreMod.resolveBundleState(dataDir, baseVersion, baseAssets, { isPackaged: false });
    assert.equal(resolved.isBundle, false);

    // 3. Packaged mode with valid .complete + matching runtime_abi -> resolves to bundle
    resolved = coreMod.resolveBundleState(dataDir, baseVersion, baseAssets, { isPackaged: true });
    assert.equal(resolved.isBundle, true);
    assert.equal(resolved.versionFile, path.join(genDir, 'bridge', 'version.py'));
    assert.equal(resolved.assetsDir, genDir);

    // 4. runtime_abi mismatch -> falls back to base
    writeVersionPy(baseVersion, '3.0.0', 3, 2);
    resolved = coreMod.resolveBundleState(dataDir, baseVersion, baseAssets, { isPackaged: true });
    assert.equal(resolved.isBundle, false);

    // 5. Missing .complete -> falls back to base
    writeVersionPy(baseVersion, '2.9.0', 3, 1);
    fs.unlinkSync(path.join(genDir, '.complete'));
    resolved = coreMod.resolveBundleState(dataDir, baseVersion, baseAssets, { isPackaged: true });
    assert.equal(resolved.isBundle, false);

    // 6. rollbackPendingBundle reverts active -> previous and clears pending
    fs.writeFileSync(path.join(genDir, '.complete'), 'a'.repeat(64) + '\n', 'utf8');
    const prevDir = path.join(appDir, 'release-2.8.9-bbbbbbbbbbbb');
    writeVersionPy(path.join(prevDir, 'bridge', 'version.py'), '2.8.9', 3, 1);
    fs.writeFileSync(path.join(prevDir, 'index.html'), 'prev', 'utf8');
    fs.writeFileSync(path.join(prevDir, '.complete'), 'b'.repeat(64) + '\n', 'utf8');
    assert.equal(coreMod.rollbackPendingBundle(dataDir, baseVersion), true);
    const saved = JSON.parse(fs.readFileSync(path.join(appDir, 'state.json'), 'utf8'));
    assert.equal(saved.active.dir, 'release-2.8.9-bbbbbbbbbbbb');
    assert.equal(saved.pending, null);

    // 7. main.cjs wires restarting state without app.quit
    const mainSrc = fs.readFileSync(path.join(__dirname, '..', 'main.cjs'), 'utf8');
    assert.match(mainSrc, /restartCoreForUpdate/);
    assert.match(mainSrc, /activeAssetsDir/);
  } finally {
    fs.rmSync(tmp, { recursive: true, force: true });
  }
}

test();
console.log('bundle-hot-restart checks passed');
