# AnY 增量热更新与底座分离架构设计（方案 1 进阶）

- **日期**：2026-12-10
- **状态**：待评审与确认
- **目标版本线**：底座首次升级后（例如 `2.9.0`+），后续常规迭代走轻量业务包增量更新

---

## 1. 背景与设计意图

当前 AnY 桌面端每次发布新版本，用户都必须重新下载完整的 `AnY-Setup-{version}.exe`（`2.8.64` 实测 `155,158,440` 字节 ≈ 148 MB），由 `bridge/updater.py` 拉起 Inno Setup 静默覆盖安装。同时，Windows 便携版（`AnY-Portable.exe`）与 macOS Electron 版（`AnY-{version}-macOS-{arch}.dmg`）目前尚不支持应用内自动安装。

对已安装目录（`d:\AnY`）的体积拆解显示，安装包中绝大部分体积来自极少变动的运行时底座：
- **Electron / Chromium 底座**：`AnY.exe`（238.88 MB）、`locales/`（48.82 MB）、`dxcompiler.dll` / `resources.pak` / `icudtl.dat` 等静态二进制与资源；
- **Python 运行时底座**：`resources/core/_internal/`（27.1 MB）；`pyproject.toml` 中核心后端 `dependencies = []`，仅依赖 Python 3.12 标准库；
- **高频变动的业务层**：`resources/ui/`（`index.html` + `static/` 共 1.31 MB）与 `bridge/` 纯 Python 业务代码（压缩后合计仅约 1–3 MB）。

本设计的目的是将**稳定运行时底座**与**高频业务层**彻底解耦，让 90% 以上的版本更新从 ~148 MB 降到 **~2–3 MB**，并实现应用内秒级热重启生效，同时把应用内自动更新能力同步覆盖到 Windows 安装版、Windows 便携版和 macOS Electron 版（arm64 与 x86_64）。

---

## 2. 目标、非目标与反目标

### 目标（Goals）
1. **业务包增量更新**：常规迭代仅下载 `AnY-App-{version}.zip`（约 2–3 MB），包含 `bridge/`、`index.html`、`static/`（含最新 `member-connector.zip`）、`BUNDLE.json` 与 `CHECKSUMS.json`。
2. **底座兼容锁与自动回退**：引入 `RUNTIME_ABI`。当新版本底座未变化时走轻量热更（并支持**纯业务包发版 Bundle-only release**，无需重编 ~148 MB 安装包与 DMG）；当 Electron 壳（`desktop_electron/*.cjs`、`renderer/*`）或底层 Python 运行时依赖变化时，自动回退全量安装包更新流程（Electron 走 `AnY-Setup-{ver}.exe` / `.dmg`，Windows 便携版走 `portable` 条目对应的 `AnY-Portable-{ver}.exe`）。
3. **应用内热重启（Electron）**：在 `RUNTIME_ABI` 匹配时，Electron 主窗口不退出，只重启后台 `AnYCore` 并刷新页面（约 1–2 秒完成），避免打断窗口状态。
4. **多代目录与自动回滚**：沿用 `bridge/cli_updater.py` 已验证的多代目录思路，支持新版本启动自检；若新版本核心启动失败或握手失败，自动回退到上一个健康版本或安装包内置兜底版本。
5. **跨端与向下兼容**：
   - Windows Electron 安装版、Windows 便携版（`AnY-Portable.exe`）、macOS Electron（arm64 & x86_64）全部启用 ~2–3 MB 应用内增量更新；`macOS-Python` 保持现有 ~2 MB ZIP 手动更新流程不变（避免与 Electron 共用 `~/Library/Application Support/AnY` 时发生 `state.json` 冲突或干扰源码开发运行）；
   - `website/update.json`（及 macOS 清单）保留原有顶级全量安装包字段，确保 `<= 2.8.64` 老版本客户端能正常通过最后一次全量安装升级到新底座。

### 非目标（Non-Goals）
- 不改造 Microsoft Store（MSIX）更新方式：MSIX 受限于系统只读安装目录与商店审核策略，继续保持 `store_managed`（由 Microsoft Store 分发块级差分更新）。
- 不替换 AnY CLI 的更新机制：CLI 已通过 `bridge/cli_updater.py`（`cli/current.json` + `any-cli-<commit>.tar.gz`）实现轻量化更新，本设计保持其独立性并对齐版本元数据。
- 不做面向 Inno Setup `.exe` 的二进制 `bsdiff` 或 `electron-updater` `.blockmap` 改造。

### 反目标（Anti-Goals）
- **禁止静默执行未校验代码**：业务包内含可执行 Python 代码，未经 HTTPS 固定源 + 全量 SHA-256 + `CHECKSUMS.json` 校验绝不激活。
- **禁止破坏壳签名**：不得直接修改已签名的 `AnY.exe`、`AnYCore.exe` 或 macOS `AnY.app/Contents/*` 内部文件。
- **禁止升级变砖或丢数据**：绝不覆盖用户 `data/` 目录；热更失败必须可自动回退，不能因业务包损坏导致应用打不开。
- **禁止打断运行中任务**：沿用现有规则，会议室仍有任务运行或排队时不允许直接重启核心。

---

## 3. 备选方案对比

| 方案 | 每次更新下载量 | 跨端能力（Win/Mac/便携） | 对现有签名与打包影响 | 结论 |
| --- | --- | --- | --- | --- |
| **方案 1 进阶：稳定底座 + 业务热更包（本设计）** | **~2–3 MB** | Windows 安装版、便携版、macOS Electron 全部支持应用内更新 | 不修改 `AnY.exe` / `AnY.app`，保留 Inno Setup 全量兜底与已有签名流程 | **采纳** |
| **方案 2：切换 `electron-builder` 原生 NSIS + `.blockmap`** | ~20–40 MB | 仅安装版；便携版仍无解；macOS 未公证无法自动更新 | 需放弃 `packaging/any-desktop.iss` 并重写 NSIS 安装/清理/中文逻辑 | 放弃 |
| **方案 3：二进制差分补丁（`bsdiff` / `zstd`）** | 视版本跨度而定 | 多版本矩阵维护复杂，跨多版本仍回退全量 | 与 `SolidCompression=yes` 冲突，对压缩 EXE 收益很低 | 放弃 |

---

## 4. 总体架构与核心机制

### 4.1 底座与业务层边界

- **稳定底座（Base Runtime）**：
  - Electron 壳：`AnY.exe` / `AnY.app`、`resources/app.asar`（`main.cjs`、`core.cjs`、`preload.cjs`、`renderer/*`）、`resources/version.py`（记录底座构建时的 `VERSION`、`API_REVISION`、`RUNTIME_ABI`）。
  - 核心底座：`AnYCore.exe` / `AnYCore`（PyInstaller 打包，内含 Python 解释器、标准库、引导入口 `roundtable.py` 与一份**内置兜底业务副本** `bridge/` + `index.html` + `static/`）。
- **可热更业务包（App Bundle：`AnY-App-{version}.zip`）**：
  - 结构：
    ```text
    AnY-App-{version}.zip
      ├── BUNDLE.json          # {"app":"AnY","version":"2.9.1","api_revision":3,"runtime_abi":1}
      ├── CHECKSUMS.json       # 包内所有文件的相对路径 -> sha256
      ├── index.html
      ├── static/              # 含 static/member-connector.zip
      └── bridge/              # 含 *.py, pal/*.py, presets/*.json, catalog/*.json, version.py
    ```
  - 体积：压缩后约 2–3 MB（不含 `__pycache__`、不含用户数据与凭据）。

### 4.2 版本号与 `RUNTIME_ABI` 规则

在 `bridge/version.py` 中新增：
```python
RUNTIME_ABI = 1
```
**必须递增 `RUNTIME_ABI` 的场景**（客户端因此自动回退全量安装包）：
1. 修改了 `desktop_electron/` 下的主进程或预加载/启动界面代码（`main.cjs`、`core.cjs`、`preload.cjs`、`renderer/*`、`package.json`、`package-desktop.cjs`）；
2. 升级了 Electron 版本或 PyInstaller 打包出的 Python 版本 / 二进制依赖；
3. `bridge/` 新增了此前未被 PyInstaller 冻结进底座 `_internal` 的 Python 标准库或三方扩展模块（需在构建/校验脚本中对 `AnYCore` 的冻结模块集合与 `bridge` import 做静态检查，防止漏收导致热更后 `ImportError`）。

> 注：通过 `AnYCore.spec` 预先显式收集常用标准库（如 `sqlite3`、`email`、`html`、`xml`、`zipfile`、`tarfile`、`asyncio`、`concurrent.futures` 等）可使 `RUNTIME_ABI` 长期稳定，只在真正改动 Electron 壳或底层依赖时才递增。

### 4.3 更新清单（Manifest）结构、纯业务包发布与向下兼容

支持**底座与业务包版本解耦**，同时兼容 `<= 2.8.64` 老版本客户端和跨平台异步底座版本：

```json
{
  "app": "AnY",
  "version": "2.9.0",
  "url": "https://lugen4570-hash.github.io/AnY_Agents_and_You/downloads/AnY-Setup-2.9.0.exe",
  "sha256": "<full_installer_sha256>",
  "size": 155158440,
  "notes": "底座与热更新能力说明...",
  "runtime_abi": 1,
  "windows_release": "v2.9.0",
  "macos_version": "2.9.0",
  "macos_release": "v2.9.0",
  "portable": {
    "version": "2.9.0",
    "url": "https://lugen4570-hash.github.io/AnY_Agents_and_You/downloads/AnY-Portable-2.9.0.exe",
    "sha256": "<portable_exe_sha256>",
    "size": 14200000
  },
  "bundle": {
    "version": "2.9.1",
    "api_revision": 3,
    "runtime_abi": 1,
    "url": "https://lugen4570-hash.github.io/AnY_Agents_and_You/downloads/AnY-App-2.9.1.zip",
    "sha256": "<bundle_zip_sha256>",
    "size": 2450120,
    "notes": "仅业务包迭代说明..."
  }
}
```

- **纯业务包发布（Bundle-only release）**：
  - 当仅修改 `bridge/` 或前端 `index.html` / `static/` 且 `RUNTIME_ABI` 未变时，无需重新构建 148 MB 全量安装包与 macOS `.dmg`；
  - `website/update.json` 中的顶级 `version`、`windows_release`、`macos_version`、`macos_release` 继续指向**已发布的最新全量底座版本**（例如 `2.9.0`），而 `bundle.version`（或 `bundle_ref`）指向当前业务版本（例如 `2.9.1`）；
  - `.github/workflows/pages.yml` 放开原先 `$manifest.version -eq $source` 的单一校验，改为允许 `($manifest.version -eq $source) -or ($manifest.bundle.version -eq $source)`，并在组装站点时（通过 `packaging/build_app_bundle.py` 从已验证提交/tag 构建或从 Release 拉取）输出 `_site/downloads/AnY-App-{bundle_version}.zip`，同步把同一 `bundle` 块与 `runtime_abi` 写入 `_site/update.json`、`_site/macos-update-arm64.json`、`_site/macos-update-x86_64.json`。
  - 即使 Windows 与 macOS 底座版本存在差异（例如 Windows 底座 `2.9.0`，macOS 底座 `2.8.63`，只要两者 `runtime_abi` 相同或 macOS 清单带各自 `runtime_abi`），客户端均按各自平台清单判断：底座 `runtime_abi` 兼容即拉取 `bundle`；若某端尚未升到新 `runtime_abi`，则自动回退到该端自己的顶级全量包升级底座。
- **Windows 便携版全量兜底（`portable`）**：
  - `.github/workflows/pages.yml` 原本就会拉取并校验 `AnY-Portable-{version}.exe` 部署到 `_site/downloads/`；由 `pages.yml` / `make_update_manifest.py` 一并写入 `portable` 元数据（`version`、`url`、`sha256`、`size`）。
  - `AnY-Portable.exe` 运行时在 `RUNTIME_ABI` 不匹配时走 `update_mode: "full"`，直接下载对应的 `AnY-Portable-{version}.exe`（而非 `AnY-Setup-{version}.exe`），并在可写目录下通过独立 PowerShell 脚本完成无冲突自替换与重启（不可写时降级为在文件管理器中展示供手动替换）。
- **安全约束**：
  - `updater.parse_manifest()` 沿用严格白名单校验：仅允许 `DOWNLOAD_ROOT`（`https://lugen4570-hash.github.io/AnY_Agents_and_You/downloads/`）与 `_TRUSTED_REDIRECT_HOSTS`，校验 `AnY-App-{version}.zip`、`AnY-Portable-{version}.exe` 等文件名规范、SHA-256（64 位 hex）和大小上限（`MAX_BUNDLE = 32 * 1024 * 1024`）。
  - 下载完成后逐文件校验 `CHECKSUMS.json`，解压过程禁止路径穿越（`..`、绝对路径、盘符、symlink）。

---

## 5. 本地存储、加载与自愈回滚流程

### 5.1 存储目录规划

统一落在冻结发行版各自可写的数据目录下（`app/` 子目录）：
- **Windows Electron 安装版**：`<install_root>/data/app/`（`core.cjs` 定位的 `data` 目录；若自定义安装到只读目录如 `Program Files` 导致 `data/` 不可写，则自动降级为 `can_install_bundle = False`，回退全量更新提示/安装）。
- **Windows 便携版（`AnY-Portable.exe`）**：`<exe_dir>/data/app/`。
- **macOS Electron 版**：`~/Library/Application Support/AnY/app/`（完全不改动 `AnY.app`，保留 `.app` 签名）。
- **macOS-Python 版（`sys.frozen == False`）**：不接入热更目录，继续沿用约 2 MB 的 `AnY-{ver}-macOS-Python.zip` 手动覆盖流程，且不读取/修改 Electron 的 `~/Library/Application Support/AnY/app/state.json`。
- **MSIX 商店版**：显式禁用业务包热更（由 `pal.is_msix_packaged()` 拦截返回 `store_managed`）。

目录结构：
```text
<data>/app/
  ├── state.json
  ├── release-2.9.1-a1b2c3d4e5f6/
  │     ├── .complete             # 写入 bundle zip sha256，最后原子落盘
  │     ├── BUNDLE.json
  │     ├── CHECKSUMS.json
  │     ├── index.html
  │     ├── static/
  │     └── bridge/
  └── release-2.9.0-.../          # 上一个已验证健康的代，供回滚使用
```

`state.json` 结构（原子写 `.tmp` + `os.replace`）：
```json
{
  "active": {
    "dir": "release-2.9.1-a1b2c3d4e5f6",
    "version": "2.9.1",
    "api_revision": 3,
    "runtime_abi": 1,
    "sha256": "..."
  },
  "previous": {
    "dir": "release-2.9.0-...",
    "version": "2.9.0",
    "api_revision": 3,
    "runtime_abi": 1,
    "sha256": "..."
  },
  "pending": {
    "dir": "release-2.9.1-a1b2c3d4e5f6",
    "attempts": 0
  }
}
```

### 5.2 启动加载与回滚机制（Electron + `AnYCore` 协同）

1. **底座内置引导层（不随业务包覆盖）**：
   - 将引导逻辑放在冻结在 `AnYCore` 内部的轻量纯标准库模块（如 `bridge_boot.py` + `roundtable.py`；注意 `bridge_boot.py` 置于 `bridge` 包外，确保不被热更目录覆盖）。
   - `roundtable.py` 启动最开始（在 `import bridge.*` 之前）解析 `LOG_DIR` 并读取 `<LOG_DIR>/app/state.json`：
     - 若存在 `active`，校验：
       1. `active.runtime_abi == BASE_RUNTIME_ABI`（若不一致——例如用户刚刚通过全量安装包升级了新底座——自动失效 `active` 并使用新版底座内置代码，同时清理旧代）；
       2. 目标目录存在 `.complete` 且与 `state.json` 的 `sha256` 一致；
       3. 若 `pending.dir == active.dir` 且 `pending.attempts >= 2`，判定新业务包连续启动失败，**自动回滚**：将 `active` 恢复为 `previous`（或置空回退到底座内置兜底版），清除 `pending`；
       4. 校验 `BUNDLE.json` 与 `CHECKSUMS.json` 中每个文件的 SHA-256（~2–3 MB 文件在现代磁盘上耗时约 5–15 ms）。
     - 若处于 `pending` 状态，先将 `attempts + 1` 写回 `state.json`。
     - 将 `<active_dir>` 插入 `sys.path[0]`，并设置 `os.environ["ANY_ACTIVE_BUNDLE_DIR"] = str(active_dir)`。
2. **`bridge/common.py` 资源路径**：
   - 若 `ANY_ACTIVE_BUNDLE_DIR` 已设置且有效，则 `HERE = ANY_ACTIVE_BUNDLE_DIR`（使 `index.html`、`static/`、`bridge/presets`、`bridge/catalog` 全部读取热更目录），而 `server_runtime.installation()` 保持返回 `sys.executable` 不变，确保 `samePath(runtime.install, location.install)` 校验继续通过。
3. **健康标记与异常兜底**：
   - `bridge.web` 成功绑定本地端口、完成初始化并启动服务循环后，调用引导层 `mark_bundle_healthy()`：若 `pending.dir == active.dir`，清除 `pending` 并将上一代记录到 `previous`，同时清理更早的过期 `release-*` 目录（只保留 `active` 与 `previous`）。
   - 若 `roundtable.py` 在 `mark_bundle_healthy()` 之前抛出未捕获异常，捕获并触发回滚 `active -> previous`，退出非零码以便宿主重连时立即切回健康版本。
4. **Electron 壳侧协同（`desktop_electron/core.cjs` 与 `main.cjs`）**：
   - `core.cjs` 新增 `resolveBundleState(dataDir, baseVersionFile, baseAssetsDir)`：按完全一致的规则检查 `<dataDir>/app/state.json`（`active.runtime_abi === baseRuntimeAbi`、`.complete` 存在、且 `pending.attempts < 2`），读取对应 `<active_dir>/bridge/version.py` 的 `VERSION` / `API_REVISION`，并将 `assetsDir` 指向 `<active_dir>`；否则使用底座内置的 `resources/version.py` 与 `resources/ui`。
   - `main.cjs` 的 `serve()` 每次按当前 `core.activeAssetsDir()` 解析 `index.html` 与 `/static/*`，不再在进程启动时写死 `const assets`。
   - 若 `AnYCore` 在 `pending` 状态下启动崩溃或超时未握手，Electron `connect()` 可触发一次自动重连（`roundtable.py` 已经回滚或由 `core.cjs` 在达到失败阈值时清理无效 `pending`），在界面提示或无缝回到旧版继续工作。

### 5.3 热更新执行流程

1. **检查更新（`GET /api/update/check`）**：
   - `updater.check()` 读取清单后，分别比较全量目标版本与 `bundle` 目标版本（支持 `bundle.version > top_level.version`）：
   - 若存在 `bundle`、且 `bundle.version > current`、且 `bundle.runtime_abi == BASE_RUNTIME_ABI`、且当前为可写冻结环境（Windows Electron 安装版 / Windows 便携版 / macOS Electron）：
     - 返回 `update_mode: "bundle"`、`latest: bundle.version`、`size: bundle.size`、`notes: bundle.notes || top.notes`、`can_install: true`、`hot_restart: <is_electron_shell>`；
   - 否则若全量目标版本 `> current`（如 `runtime_abi` 不一致、或未提供兼容 `bundle`）：
     - 返回 `update_mode: "full"`：Windows 便携版若有 `portable` 条目则走 `AnY-Portable-{ver}.exe`，Electron 版走现有 `AnY-Setup-{ver}.exe` / macOS `.dmg` 下载路径；`macOS-Python` 保持现有 ZIP 提示。
2. **下载与校验（`POST /api/update/download`）**：
   - 下载 ~2–3 MB 的 `AnY-App-{version}.zip`（同样支持进度汇报与取消）；
   - 校验文件大小、整包 SHA-256、ZIP 安全路径以及解压后 `BUNDLE.json`（版本、API 版本、`runtime_abi`）与 `CHECKSUMS.json`；
   - 安装准备阶段原子写入 `<data>/app/release-{version}-{sha12}/` 及 `.complete`。
3. **应用生效（`POST /api/update/install`）**：
   - 先校验没有运行中或排队中的会议室任务（沿用现有 `busy` 检查）；
   - 将 `<data>/app/state.json` 更新为新代（`pending.dir = new_dir, attempts = 0, previous = old_active`）；
   - **各平台重启策略**：
     - **Electron 桌面端（Windows / macOS）**：`updater` 进入 `state = "restarting"`，调用 `stop_backend()` 优雅关闭 `AnYCore`；`main.cjs` 检测到 `restarting` 后**不退出 Electron 窗口**，先切到 `startup.html` 展示「正在应用更新并重启核心…」，等待原 `core` 子进程退出后调用 `core.reconnect()` 拉起新版 `AnYCore`、重新解析 `activeAssetsDir()` 与 `versionFile` 并加载 `origin + '/' + workspaceQuery`（约 1–2 秒）。
     - **Windows 便携版（`AnY-Portable.exe`）**：`bundle` 模式下通过独立 PowerShell 脚本等待当前进程释放 `.any-core.lock` 与端口后，带 `ROUNDTABLE_NO_BROWSER=1`（已有浏览器页自动重连，或无活跃标签时正常打开）重新拉起 `AnY-Portable.exe`；`full` 模式下用同一机制替换下载并校验好的新 `AnY-Portable-{ver}.exe` 后拉起。
     - **Electron 外部兜底**：若当前核心是由外部终端独立启动（非 Electron 自己 `spawn` 的子进程，即 `child` 为空），Electron 提示或等待用户重启外部核心；若无法通过重启连接，明确报错提示。

---

## 6. 全端与发布链路同步范围

对照仓库同步迭代要求，本次需统一更新与验证：
1. **Windows 桌面安装版**（`AnY-Setup-{ver}.exe`、`AnY-Desktop-{ver}-win64.zip`）：支持热更与底座升级自动回退。
2. **Windows 便携版**（`AnY-Portable-{ver}.exe`、`AnY-{ver}-win64.zip`）：由当前“不支持应用内更新”升级为支持 `bundle` 2–3 MB 应用内自更新；底座升级时回退 `portable` 条目对应的 `AnY-Portable-{ver}.exe`。
3. **macOS Electron（arm64 & x86_64）**（`AnY-{ver}-macOS-{arch}.dmg/.zip`）：由当前“仅下载 DMG 手动拖放”升级为支持 `bundle` 2–3 MB 应用内热更新，且不破坏 `.app` 签名；底座更新时继续回退 DMG。
4. **macOS-Python**（`AnY-{ver}-macOS-Python.zip`）：保持现有约 2 MB 手动 ZIP 更新流程不变（仅确认其 `start-any.command` 不受冻结版 `state.json` 影响）。
5. **Windows Store MSIX**（`AnY-{ver}-win-{arch}.msix`）：显式保持 `store_managed`，新增测试确保 MSIX 下绝不走外部热更。
6. **AnY CLI & Linux CLI**：继续使用 `bridge/cli_updater.py`；验证 `bridge/version.py` 新增 `RUNTIME_ABI` 不影响 `CLI_VERSION`、`make_cli_manifest.py` 及 `smoke_cli_install.py`。
7. **成员连接端（`AnY-Member-{ver}.zip`）**：打包在 `static/member-connector.zip` 内，已自然随 `AnY-App-{ver}.zip` 一并更新。
8. **构建与发布脚本**：
   - 更新 `AnYCore.spec`、`build_exe.ps1`、`packaging/build_macos.sh`（包含 `bridge_boot.py` 底座引导模块与标准库兜底收集）；
   - 新增 `packaging/build_app_bundle.py` 产出确定性的 `dist/AnY-App-{ver}.zip` 及其 SHA-256 校验；
   - 更新 `packaging/make_update_manifest.py`、`.github/workflows/pages.yml` 与 `.github/workflows/publish-release.yml`，支持纯业务包发布（`bundle.version` 独立于底座版本）与全量发布（同步生成 `bundle` 与 `portable` 元数据）；
   - 在静态检查/CI 中增加 `RUNTIME_ABI` 与冻结标准库 import 守卫，防止修改 `desktop_electron/` 壳代码或引入未冻结模块时漏递增 `RUNTIME_ABI`。

---

## 7. 我方补充的工程决策（供核对）

以下默认决策已写入本设计，如有异议请指出：
1. **启动全文件校验**：`bridge_boot.py` 在每次启动激活热更目录时，均依据 `CHECKSUMS.json` 对包内文件做 SHA-256 校验（~2–3 MB 耗时约 5–15 ms），确保可写目录被篡改时不会加载损坏代码；
2. **仅冻结包启用热更**：仅在 `sys.frozen` 下启用 `<data>/app/state.json` 热更激活，保证源码开发模式（`python roundtable.py` / `npm start`）及 `macOS-Python` 行为零干扰；
3. **跨平台独立清单兼容**：`pages.yml` 继续为 Windows（`update.json`）与 macOS（`macos-update-{arch}.json`）分别保留各自底座版本，同时共享 `bundle` 区块，允许某端底座未升级前按需回退全量包。

---

## 8. 留给实施规划阶段的工程细节

以下实现细节不在设计阶段硬编码，交由后续实施计划确定：
1. `bridge_boot.py` 与 `roundtable.py` 的具体函数签名与单测 mock 边界；
2. `static/update.js` 中热更新弹窗的具体文案区分（如显示「轻量更新 2.4 MB（无需重新安装）」vs「完整更新 148 MB（包含运行环境升级）」）；
3. `packaging/build_release.py` 与 `.github/workflows/` 中产物的具体上传步骤与 SHA-256 清单字段格式。
