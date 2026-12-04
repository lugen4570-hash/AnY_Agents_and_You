const fs = require('node:fs');
const path = require('node:path');
const { Arch, Platform, build } = require('electron-builder');

const root = path.resolve(__dirname, '..');
const target = process.argv[2];
const requestedArch = process.argv[3] || process.arch;
const arch = requestedArch === 'x86_64' ? 'x64' : requestedArch;
const releaseLayout = process.argv.includes('--release-layout');
const formats = process.argv.includes('--dir') ? ['dir']
  : target === 'win' ? ['nsis'] : releaseLayout ? ['dmg', 'zip'] : ['dmg'];
if (!['win', 'mac'].includes(target) || !['x64', 'arm64'].includes(arch) ||
    (target === 'mac' && process.platform !== 'darwin')) {
  throw Error('请指定 win 或 mac 及 x64 或 arm64 架构，并在 macOS 上构建 mac 版。');
}
const corePath = path.join(root, 'dist', 'AnYCore');
const coreExecutable = target === 'win' ? path.join(corePath, 'AnYCore.exe') : corePath;
if (!fs.statSync(coreExecutable, { throwIfNoEntry: false })?.isFile()) {
  throw Error('缺少目标架构的 AnYCore，请先用仓库的 PyInstaller 脚本构建核心。');
}
const version = /^VERSION\s*=\s*"([^"]+)"/m.exec(fs.readFileSync(path.join(root, 'bridge', 'version.py'), 'utf8'))?.[1];
if (!version) throw Error('无法读取 AnY 版本。');
const icon = path.join(root, target === 'win' ? 'roundtable.ico' : 'roundtable.icns');

build({
  projectDir: __dirname,
  targets: (target === 'win' ? Platform.WINDOWS : Platform.MAC)
    .createTarget(formats, Arch[arch]),
  publish: 'never',
  config: {
    appId: releaseLayout ? 'com.any.desktop' : 'com.any.desktop.electron',
    productName: releaseLayout ? 'AnY' : 'AnY Electron',
    extraMetadata: { version },
    artifactName: target === 'mac' && releaseLayout
      ? `AnY-\${version}-macOS-${arch === 'x64' ? 'x86_64' : arch}.\${ext}`
      : 'AnY-Electron-${version}-preview.2-${arch}.${ext}',
    files: ['*.cjs', 'startup-fallback.html', 'renderer/**/*', '!package-desktop.cjs'],
    extraResources: [
      { from: path.join(root, 'index.html'), to: 'ui/index.html' },
      { from: path.join(root, 'static'), to: 'ui/static' },
      { from: path.join(root, 'bridge', 'version.py'), to: 'version.py' },
      { from: corePath, to: target === 'win' ? 'core' : 'core/AnYCore' },
      ...(target === 'mac' ? [{ from: path.join(root, 'dist', 'AnYCore-ca.pem'), to: 'core/ca.pem' }] : []),
    ],
    ...(fs.existsSync(icon) ? { icon } : {}),
    win: { executableName: releaseLayout ? 'AnY' : 'AnY-Electron' },
    nsis: { oneClick: false, perMachine: false, allowToChangeInstallationDirectory: true },
    mac: {
      minimumSystemVersion: '13.0',
      identity: '-',
      hardenedRuntime: false,
      notarize: false,
      binaries: ['Contents/Resources/core/AnYCore'],
    },
    dmg: {
      contents: [{ x: 130, y: 220, type: 'file' }, { x: 410, y: 220, type: 'link', path: '/Applications' }],
    },
    npmRebuild: false,
  },
}).catch(error => { console.error(error); process.exitCode = 1; });
