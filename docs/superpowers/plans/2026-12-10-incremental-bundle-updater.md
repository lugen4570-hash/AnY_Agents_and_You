# AnY 增量热更新与底座分离架构实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 将 AnY 桌面端与便携版的常规迭代更新从 ~148 MB 全量安装包拆分为「稳定运行时底座 + ~2–3 MB 可校验业务热更包（`AnY-App-{ver}.zip`）」，实现 Windows 安装版、Windows 便携版和 macOS Electron（arm64/x86_64）的秒级应用内增量更新、无感核心重启与失败自动回滚。

**Architecture:** 在 `bridge/version.py` 引入 `RUNTIME_ABI` 锁定 Electron 壳与 PyInstaller 底座兼容性；由冻结在底座中的极简纯标准库模块 `bridge_boot.py` 与 `desktop_electron/core.cjs` 共同按 `<data>/app/state.json` 解析激活的业务代（`release-<ver>-<sha12>`），通过 `CHECKSUMS.json` 校验与 `pending`/`previous` 状态机实现自动回滚。`bridge/updater.py` 与 `.github/workflows/pages.yml` 支持纯业务包发版（`bundle.version > version`）及底座升级时全量回退（含 Windows 便携版 `portable` 条目）。

**Tech Stack:** Python 3.12（纯标准库）、PyInstaller 6、Electron（CommonJS / Node `node:test` 或 `assert`）、Inno Setup 6、PowerShell / POSIX shell、GitHub Actions。

**Spec:** [2026-12-10-incremental-bundle-updater-design.md](file:///d:/AnY-source/docs/superpowers/specs/2026-12-10-incremental-bundle-updater-design.md)

## Global Constraints

- 核心后端 `pyproject.toml` `dependencies = []`：热更引导与运行时代码必须仅使用 Python 3.12 标准库，不引入新的三方运行时依赖。
- 严格安全来源白名单：`updater.py` 仅接受 `https://lugen4570-hash.github.io/AnY_Agents_and_You/` 及 `_TRUSTED_REDIRECT_HOSTS`，全包 SHA-256 + 解压逐文件 `CHECKSUMS.json` 校验，禁止路径穿越与符号链接。
- 绝不修改已签名的 `AnY.exe`、`AnYCore.exe` 或 macOS `AnY.app/Contents/*`，所有热更产物写入可写 `<data>/app/` 目录。
- Microsoft Store（MSIX）维持 `store_managed`，`macOS-Python`（非冻结源码版）与源码开发态维持现行方式、不激活 `<data>/app/state.json`，AnY CLI 维持 `bridge/cli_updater.py`。
- 兼容 `<= 2.8.64` 老客户端：`website/update.json` 保留顶级全量包字段；新增 `bundle` 与 `portable` 区块。
- Python 单测必须按文件单独运行（`python -m unittest <module>` 或 `python tests/run_all.py`），避免跨测试文件 `LOG_DIR` 串扰。

## Review Focus

- **篡改或残缺的本地 `release-*` 目录**：缺少 `.complete`、文件内容被改或缺失时，`bridge_boot.verify_generation()` 必须拒绝激活并自动回滚到 `previous` 或底座内置版本。
- **ZIP 路径穿越与不安全条目**：`AnY-App-*.zip` 含 `../`、`\`、盘符或 symlink 时，解压阶段必须在落盘前中止并清理临时目录。
- **新业务包启动崩溃死循环**：包内代码可解压通过校验但启动抛错时，`roundtable.py` 必须在 `mark_bundle_healthy()` 前捕获异常并触发回滚，且 `attempts >= 2` 强制停用坏版本。
- **底座全量升级后遗留旧热更状态**：用户从 `runtime_abi=1` 升到 `runtime_abi=2` 全量安装包后，旧 `data/app/state.json` 仍指向旧代时，`bridge_boot` 与 `core.cjs` 必须识别 `runtime_abi` 不匹配并忽略/清理旧代，防止旧 `bridge/` 覆盖新底座。
- **运行中任务保护与 MSIX 隔离**：有房间 `running` 或 `queued` 时拒绝热重启；`is_msix_packaged()` 为真时拒绝所有热更下载与安装。

---

### Task 1: Base Bootloader, Version Contract & Rollback State Machine

**Files:**
- Modify: `bridge/version.py:1-4`
- Create: `bridge_boot.py`
- Modify: `roundtable.py:49-90`
- Modify: `bridge/common.py:13-20`
- Modify: `bridge/web.py` (right before server loop starts accepting / after port bind)
- Test: `tests/test_bundle_boot.py`

**Interfaces:**
- Consumes: `ROUNDTABLE_LOG_DIR` / `sys.executable`, `bridge.version.RUNTIME_ABI`
- Produces:
  - `bridge.version.RUNTIME_ABI: int`
  - `bridge_boot.resolve_data_dir(frozen: bool, executable: str, environ: Mapping[str, str] | None = None) -> Path`
  - `bridge_boot.verify_generation(gen_dir: Path, expected_sha256: str, base_runtime_abi: int) -> dict[str, Any]`
  - `bridge_boot.activate_bundle(frozen: bool, executable: str, base_runtime_abi: int, environ: MutableMapping[str, str] | None = None, sys_path: list[str] | None = None) -> Path | None`
  - `bridge_boot.mark_bundle_healthy(data_dir: Path | None = None) -> None`
  - `bridge_boot.rollback_active_bundle(data_dir: Path | None = None) -> bool`

- [ ] **Step 1: Write failing tests in `tests/test_bundle_boot.py`**

Cover:
1. `test_activate_skips_unfrozen_and_msix`: `frozen=False` returns `None` and does not mutate `sys_path`; MSIX environment returns `None`.
2. `test_activate_verifies_checksums_and_rejects_tampered_file`: valid generation with `.complete`, `BUNDLE.json`, `CHECKSUMS.json` activates and prepends `gen_dir` to `sys_path` and sets `ANY_ACTIVE_BUNDLE_DIR`; modifying 1 byte in `index.html` causes rejection and rollback to `previous` (or `None`).
3. `test_runtime_abi_mismatch_clears_stale_active_state`: `state.json` with `active.runtime_abi = 1` under `base_runtime_abi = 2` clears `active`/`pending` and returns `None`.
4. `test_pending_attempts_threshold_triggers_rollback_and_healthy_clears_pending`: `attempts == 0 -> 1` on first boot; if `attempts >= 2`, reverts `active` to `previous`; calling `mark_bundle_healthy()` clears `pending` and prunes generations older than `active`/`previous`.
5. `test_common_here_uses_active_bundle_dir_when_frozen`: when `sys.frozen=True` and `ANY_ACTIVE_BUNDLE_DIR` points to a valid directory, `bridge.common.HERE` resolves to that directory while `server_runtime.installation()` stays `sys.executable`.

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m unittest tests.test_bundle_boot`
Expected: FAIL (`ModuleNotFoundError: No module named 'bridge_boot'`).

- [ ] **Step 3: Implement `RUNTIME_ABI` in `bridge/version.py` and `bridge_boot.py`**

- In `bridge/version.py`: add `RUNTIME_ABI = 1`.
- In `bridge_boot.py`: pure stdlib implementation of `resolve_data_dir`, `read_state`, `write_state_atomic`, `verify_generation` (checks `.complete` text == `expected_sha256`, validates `BUNDLE.json` fields, validates every entry in `CHECKSUMS.json` with safe relative-path checks and SHA-256 match), `activate_bundle` (handles `runtime_abi` mismatch, `pending.attempts >= 2` rollback, attempt increment, `sys.path.insert(0, ...)` and `ANY_ACTIVE_BUNDLE_DIR`), `mark_bundle_healthy` (clears `pending` and prunes non-active/non-previous `release-*` dirs), and `rollback_active_bundle`.
- Wire `roundtable.py`: when `getattr(sys, "frozen", False)` is True, call `bridge_boot.activate_bundle(True, sys.executable, BASE_RUNTIME_ABI)` before importing `bridge.*`, and wrap `run()` so an uncaught exception before `mark_bundle_healthy()` invokes `bridge_boot.rollback_active_bundle()`.
- Wire `bridge/common.py`: when `getattr(sys, "frozen", False)` and `ANY_ACTIVE_BUNDLE_DIR` is an existing directory, assign `HERE` to `os.path.realpath(ANY_ACTIVE_BUNDLE_DIR)`.
- Wire `bridge/web.py`: call `bridge_boot.mark_bundle_healthy(Path(common.LOG_DIR))` inside `main()` immediately after the HTTP server binds and starts serving.

- [ ] **Step 4: Run tests to verify they pass**

Run: `python -m unittest tests.test_bundle_boot` and `python -m unittest tests.test_server_runtime`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add bridge/version.py bridge_boot.py roundtable.py bridge/common.py bridge/web.py tests/test_bundle_boot.py
git commit -m "feat(boot): add runtime ABI and verified bundle bootloader with rollback"
```

---

### Task 2: Deterministic App Bundle Builder & Base Packaging Guard

**Files:**
- Create: `packaging/build_app_bundle.py`
- Create: `packaging/check_runtime_abi.py`
- Modify: `AnYCore.spec:4-16`
- Modify: `build_exe.ps1:20-34`
- Modify: `packaging/build_macos.sh:31-36`
- Test: `tests/test_app_bundle_build.py`

**Interfaces:**
- Consumes: `bridge.version` (`VERSION`, `API_REVISION`, `RUNTIME_ABI`), `bridge.member_package.build`
- Produces:
  - `packaging.build_app_bundle.build_bundle(root: Path, output_dir: Path, *, source_ref: str | None = None) -> dict[str, Any]` returning `{"path": Path, "version": str, "api_revision": int, "runtime_abi": int, "sha256": str, "size": int}`
  - `packaging/check_runtime_abi.py` CLI exit 0 when all `bridge` imports resolve within stdlib / frozen base allowlist.

- [ ] **Step 1: Write failing tests in `tests/test_app_bundle_build.py`**

Cover:
1. `test_build_bundle_contains_required_entries_and_valid_checksums`: builds `AnY-App-{ver}.zip` into a temp dir, checks `BUNDLE.json` (`app == "AnY"`, `version`, `api_revision`, `runtime_abi`), checks `index.html`, `static/member-connector.zip`, `bridge/version.py`, excludes `__pycache__` and `data/`, and verifies every archived file matches `CHECKSUMS.json`.
2. `test_build_bundle_is_deterministic_across_repeated_runs`: running `build_bundle` twice produces identical ZIP bytes and SHA-256 (fixed ZIP entry timestamps / sorted entries).
3. `test_check_runtime_abi_accepts_current_bridge_imports`: running `check_runtime_abi` against `bridge/` passes with exit code 0 and detects a synthetic disallowed third-party import.

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m unittest tests.test_app_bundle_build`
Expected: FAIL (`ModuleNotFoundError: No module named 'packaging.build_app_bundle'`).

- [ ] **Step 3: Implement `packaging/build_app_bundle.py`, `packaging/check_runtime_abi.py`, and update `AnYCore` build specs**

- `packaging/build_app_bundle.py`: calls `bridge.member_package.build(root)` (or builds clean staging tree when `--source-ref` is passed via `git archive`), writes deterministic ZIP (`date_time=(2026, 1, 1, 0, 0, 0)`, sorted entries) containing `bridge/`, `index.html`, `static/`, `BUNDLE.json`, `CHECKSUMS.json`, plus `.sha256` sidecar file.
- `AnYCore.spec`, `build_exe.ps1`, `packaging/build_macos.sh`: add `--hidden-import bridge_boot` and explicit stdlib hidden imports (`sqlite3`, `html.parser`, `xml.etree.ElementTree`, `zipfile`, `tarfile`, `asyncio`, `concurrent.futures`, `csv`, `hmac`, `secrets`, `mimetypes`) so minor `bridge/` changes don't hit missing frozen stdlib modules.
- `packaging/check_runtime_abi.py`: AST-scans `bridge/**/*.py` & `bridge_boot.py` imports and verifies every non-local module is in `sys.stdlib_module_names` (or explicit frozen allowlist).

- [ ] **Step 4: Run tests and static check**

Run: `python -m unittest tests.test_app_bundle_build` and `python packaging/check_runtime_abi.py`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add packaging/build_app_bundle.py packaging/check_runtime_abi.py AnYCore.spec build_exe.ps1 packaging/build_macos.sh tests/test_app_bundle_build.py
git commit -m "build(packaging): add deterministic AnY-App bundle builder and ABI import check"
```

---

### Task 3: PAL Detection, Bundle Downloader/Installer & Portable Fallback

**Files:**
- Modify: `bridge/pal/__init__.py`
- Modify: `bridge/pal/_win32.py`
- Modify: `bridge/pal/_posix.py`
- Modify: `bridge/updater.py`
- Modify: `bridge/web.py:860-895`
- Test: `tests/test_updater.py`

**Interfaces:**
- Consumes: `bridge_boot` (`read_state`, `write_state_atomic`, `verify_generation`), `bridge.version` (`VERSION`, `API_REVISION`, `RUNTIME_ABI`)
- Produces:
  - `pal.bundle_install_root(frozen=None, executable=None, platform=None, environ=None, log_dir=None) -> tuple[Path | None, str]` (mode in `"windows_electron" | "portable" | "macos_electron" | "msix" | "source" | "readonly"`)
  - `updater.parse_manifest(data, *, macos=False, macos_arch=None, portable=False) -> dict[str, Any]`
  - `updater.check()` returning `update_mode` (`"bundle" | "full"`), `hot_restart` (`bool`), `portable_exe` (`bool`), `can_install` (`bool`), `latest`, `size`, `notes`
  - `updater.start_install(stop_backend=None)` supporting `state="restarting"` for Electron bundle hot-restart, detached PowerShell relaunch/self-replace for Windows Portable, and existing `_INSTALL_HELPER` for Windows Electron full setup.

- [ ] **Step 1: Write failing tests in `tests/test_updater.py`**

Add tests for:
1. `test_pal_bundle_install_root_modes`: Windows Electron frozen -> `(data/app, "windows_electron")`; Windows Portable (`--onefile`, no `resources/core`) -> `(data/app, "portable")`; macOS frozen `AnYCore` -> `(~/Library/Application Support/AnY/app, "macos_electron")`; macOS unfrozen (`macOS-Python`) -> `(None, "source")`; MSIX -> `(None, "msix")`.
2. `test_parse_manifest_supports_bundle_and_portable_and_validates_urls`: accepts valid `bundle` (`AnY-App-{ver}.zip` under `DOWNLOAD_ROOT`, `MAX_BUNDLE = 32 MiB`) and `portable` (`AnY-Portable-{ver}.exe` under `DOWNLOAD_ROOT`); rejects untrusted URLs, path traversal, invalid `runtime_abi`, oversized `bundle`.
3. `test_check_selects_bundle_when_runtime_abi_matches_and_falls_back_when_mismatched`: when `bundle.version > VERSION` and `bundle.runtime_abi == RUNTIME_ABI` on Electron/Portable/macOS-Electron -> `update_mode == "bundle"`, `can_install == True`; when `bundle.runtime_abi != RUNTIME_ABI` -> `update_mode == "full"` (using `portable` for Portable, `AnY-Setup` for Windows Electron, `.dmg` for macOS Electron). Also tests bundle-only manifest where `bundle.version > top.version == current`.
4. `test_bundle_download_extract_rejects_traversal_and_writes_complete_generation`: rejects zip with `../evil` or symlink or bad `CHECKSUMS.json`; valid zip extracts to `release-{ver}-{sha12}`, writes `.complete` atomically.
5. `test_bundle_start_install_sets_state_pending_and_restarting`: sets `state.json` `pending` & `previous`, calls `stop_backend()`, sets `STATE['state'] = 'restarting'` on Electron; verifies `busy()` still blocks install.

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m unittest tests.test_updater`
Expected: FAIL on the newly added tests.

- [ ] **Step 3: Implement PAL helper and bundle updater in `bridge/updater.py`**

- Implement `bundle_install_root` across `bridge/pal/__init__.py`, `_win32.py`, `_posix.py` (with directory writability check).
- Extend `bridge/updater.py` `parse_manifest`, `check`, `_download` (for `bundle`: download into `<app_dir>/.tmp`, validate SHA-256, safe extract into `release-{ver}-{sha12}`, run `bridge_boot.verify_generation`, write `.complete`; for `portable`: download `AnY-Portable-{ver}.exe`), and `start_install`:
  - `bundle` mode: update `<app_dir>/state.json` (`previous=active`, `active=new`, `pending={dir, attempts: 0}`), set `STATE['state'] = 'restarting'` for Electron shell (`ROUNDTABLE_OWNER_LIFECYCLE == "1"` and `mode in ("windows_electron", "macos_electron")`), or spawn hidden PowerShell relauncher for `"portable"`, then invoke `stop_backend()`.
  - `portable` `full` mode: spawn hidden PowerShell helper that waits for PID exit, copies verified new exe over `sys.executable`, and relaunches it.
  - Ensure `bridge/web.py` passes `allow_restarting` / treats `restarting` cleanly alongside `installing`.

- [ ] **Step 4: Run tests to verify they pass**

Run: `python -m unittest tests.test_updater`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add bridge/pal/__init__.py bridge/pal/_win32.py bridge/pal/_posix.py bridge/updater.py bridge/web.py tests/test_updater.py
git commit -m "feat(updater): support runtime-gated incremental bundle updates and portable fallback"
```

---

### Task 4: Electron Shell Bundle Resolution & In-App Hot Restart

**Files:**
- Modify: `desktop_electron/core.cjs`
- Modify: `desktop_electron/main.cjs`
- Test: `desktop_electron/tests/bundle-hot-restart.cjs` (and verify `desktop_electron/tests/smoke.cjs` + `tests/test_update_ui.py`)

**Interfaces:**
- Consumes: `<dataDir>/app/state.json`, `<active_dir>/bridge/version.py`, `/api/update/status` (`state: 'restarting' | 'installing'`)
- Produces:
  - `core.cjs`: `resolveBundleState(dataDir, baseVersionFile, baseAssetsDir)`
  - `core.cjs`: `rollbackPendingBundle(dataDir)`
  - `core` instance methods: `activeAssetsDir() -> string`, `restartForBundleUpdate() -> Promise<void>`
  - `main.cjs`: `restartCoreForUpdate()` handling `state === 'restarting'` without quitting Electron.

- [ ] **Step 1: Write failing Node tests in `desktop_electron/tests/bundle-hot-restart.cjs`**

Cover:
1. `resolveBundleState` returns base paths when `state.json` is absent or `active.runtime_abi !== baseRuntimeAbi` or `.complete` is missing or `pending.attempts >= 2`.
2. `resolveBundleState` returns `<gen>/bridge/version.py` and `<gen>` when `active` is valid and `runtime_abi` matches base.
3. `rollbackPendingBundle` reverts `active` to `previous` and clears `pending` when `pending` fails.
4. `main.cjs` / `core.cjs` integration: when `/api/update/status` enters `'restarting'`, `main.cjs` switches to `startup.html` and calls `core.restartForBundleUpdate()` rather than `app.quit()` (while `'installing'` still triggers `quitForUpdate()`).

- [ ] **Step 2: Run test to verify it fails**

Run: `node desktop_electron/tests/bundle-hot-restart.cjs`
Expected: FAIL (`resolveBundleState is not a function`).

- [ ] **Step 3: Implement bundle resolution and hot restart in `desktop_electron/core.cjs` and `desktop_electron/main.cjs`**

- In `core.cjs`:
  - Export `resolveBundleState` and `rollbackPendingBundle` (parsing `VERSION`, `API_REVISION`, `RUNTIME_ABI` from `version.py`).
  - Inside `createCore(app)`: compute `bundleState` lazily on each `connect()` and expose `activeAssetsDir()`.
  - Add `restartForBundleUpdate()`: wait up to 15s for `child` exit (if managed child exists; if no `child` because external core was reused, throw clear error so `main.cjs` prompts user), reset `child`/`token`, and let `connect()` spawn the new core with refreshed `bundleState`; if `connect()` fails while `pending` is set, call `rollbackPendingBundle(location.data)` and retry once on the rolled-back bundle.
- In `main.cjs`:
  - Replace static `const assets = ...` usage inside `serve()` with `(core?.activeAssetsDir?.() || defaultAssets)` so `/` and `/static/*` read from the active bundle immediately after restart.
  - Update `pollUpdateState` / `watchUpdateState`: `'installing'` -> `quitForUpdate()`; `'restarting'` -> `restartCoreForUpdate()` (loads `startup`, waits for `core.restartForBundleUpdate()`, restores `origin + '/' + workspaceQuery`, resumes heartbeat).

- [ ] **Step 4: Run Node tests & Electron smoke test**

Run: `node desktop_electron/tests/bundle-hot-restart.cjs` and `npm.cmd --prefix desktop_electron run test:smoke`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add desktop_electron/core.cjs desktop_electron/main.cjs desktop_electron/tests/bundle-hot-restart.cjs
git commit -m "feat(electron): resolve hot-updated bundle assets and restart core in-app"
```

---

### Task 5: Frontend Update Modal & Restarting State UI

**Files:**
- Modify: `static/update.js:1-82`
- Modify: `tests/test_update_ui.py`

**Interfaces:**
- Consumes: `/api/update/check`, `/api/update/status` (`update_mode`, `hot_restart`, `portable_exe`, `state === 'restarting'`)
- Produces: UI controls and `window.anyDesktop.reportUpdateState('restarting' | 'installing' | ...)` notifications.

- [ ] **Step 1: Write failing tests in `tests/test_update_ui.py`**

Add tests for:
1. `test_bundle_update_shows_lightweight_copy_and_hot_restart_state`: when `/api/update/check` returns `state: 'available', update_mode: 'bundle', can_install: true, hot_restart: true, size: 2450120`, modal shows lightweight update text (`约 2.3 MB` / `无需重新安装`), confirms hot restart, and when status returns `restarting`, notifies `anyDesktop.reportUpdateState('restarting')` and renders restarting message.
2. `test_portable_full_fallback_renders_portable_download_copy`: when `update_mode: 'full', portable_exe: true, can_install: true`, renders portable replacement copy rather than Setup installer copy.

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m unittest tests.test_update_ui`
Expected: FAIL on new assertions.

- [ ] **Step 3: Update `static/update.js`**

- Add `'restarting'` to `VISIBLE_STATES` and poll triggers.
- Branch modal labels, confirmation prompts, and progress/status messages cleanly by `data.update_mode === 'bundle'` vs `'full'` (`portable_exe`, `macos_dmg`, `macos`, `can_install`).
- Ensure `node --check static/update.js` stays clean.

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m unittest tests.test_update_ui` and `node --check static/update.js`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add static/update.js tests/test_update_ui.py
git commit -m "feat(ui): display incremental bundle update mode and hot-restart status"
```

---

### Task 6: Release Manifests, Bundle-Only CI & Cross-Platform Pipeline

**Files:**
- Modify: `packaging/make_update_manifest.py`
- Modify: `packaging/build_release.py`
- Modify: `packaging/build_report.py:30-36`
- Modify: `.github/workflows/pages.yml`
- Modify: `.github/workflows/publish-release.yml`
- Modify: `.github/workflows/release-windows.yml`
- Create: `.github/workflows/release-bundle.yml`
- Test: `tests/test_updater.py` (manifest generator tests)

**Interfaces:**
- Consumes: `packaging.build_app_bundle.build_bundle`, `bridge.version` (`VERSION`, `API_REVISION`, `RUNTIME_ABI`), `website/update.json`
- Produces:
  - `website/update.json` with top-level base installer fields + `runtime_abi` + `portable` + `bundle`
  - `_site/update.json`, `_site/macos-update-arm64.json`, `_site/macos-update-x86_64.json` with shared `bundle` metadata during `pages.yml` deployment
  - `dist/AnY-App-{ver}.zip` uploaded alongside full releases or via fast `release-bundle.yml`.

- [ ] **Step 1: Write failing manifest generation tests in `tests/test_updater.py`**

Add tests for:
1. `test_make_update_manifest_writes_bundle_and_portable_fields`: given built `AnY-Setup-{v}.exe`, `AnY-Portable-{v}.exe`, and `AnY-App-{v}.zip`, `make_update_manifest.main()` writes valid `runtime_abi`, `portable`, and `bundle` fields that pass `updater.parse_manifest()`.
2. `test_make_update_manifest_bundle_only_preserves_base_installer_fields`: with `--bundle-only`, `make_update_manifest.main()` preserves existing top-level `version`, `url`, `sha256`, `size`, `windows_release`, `macos_version`, `macos_release`, `portable`, and updates only `bundle` to the new `VERSION` (`AnY-App-{new_ver}.zip`), which `updater.parse_manifest()` accepts.

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m unittest tests.test_updater`
Expected: FAIL on new manifest generator tests.

- [ ] **Step 3: Update `packaging/make_update_manifest.py`, `packaging/build_release.py`, and GitHub workflows**

- Update `packaging/make_update_manifest.py` to support `--bundle-only` and automatically populate `runtime_abi`, `portable`, and `bundle` (calling `build_app_bundle` or reading built `dist/AnY-App-{v}.zip` + `dist/AnY-Portable-{v}.exe`).
- Update `packaging/build_release.py` to build `AnY-App-{ver}.zip` and verify it via `testzip()`.
- Update `packaging/build_report.py` to include `AnY-App-{ver}.zip` in `names` when present (mirroring `AnY-MCP-{ver}.zip`).
- Update `.github/workflows/pages.yml`:
  - Check `($manifest.version -eq $source) -or ($manifest.bundle.version -eq $source)` (and require `bundle.runtime_abi -eq $baseRuntimeAbi`).
  - Build/fetch `AnY-App-{bundleVersion}.zip` into `_site/downloads/` + `.sha256`, and merge `bundle` + `portable` + `runtime_abi` into `_site/update.json`, `_site/macos-update-arm64.json`, and `_site/macos-update-x86_64.json`.
- Update `release-windows.yml` and `publish-release.yml` to run `python packaging/check_runtime_abi.py` and include `AnY-App-{ver}.zip` in build reports/releases; add `release-bundle.yml` to run fast Python/JS/Electron tests + `build_app_bundle.py` and publish bundle-only releases (`v{ver}-bundle`).

- [ ] **Step 4: Run full Python & JS verification suite**

Run:
- `python tests/run_all.py`
- `python packaging/check_runtime_abi.py`
- `python -m mypy bridge bridge_boot.py`
- `python -m ruff check bridge bridge_boot.py tests/test_bundle_boot.py tests/test_app_bundle_build.py packaging/build_app_bundle.py packaging/make_update_manifest.py packaging/build_release.py`
- `node desktop_electron/tests/bundle-hot-restart.cjs`
- `npm.cmd --prefix desktop_electron run test:smoke`
Expected: All pass (noting any pre-existing `test_members` `test_connector_subprocess_executes_in_its_own_folder_and_keeps_session` failure per `AGENTS.md`).

- [ ] **Step 5: Commit**

```bash
git add packaging/make_update_manifest.py packaging/build_release.py .github/workflows/pages.yml .github/workflows/publish-release.yml .github/workflows/release-windows.yml .github/workflows/release-bundle.yml tests/test_updater.py
git commit -m "ci(release): publish incremental AnY-App bundles and support bundle-only releases"
```
