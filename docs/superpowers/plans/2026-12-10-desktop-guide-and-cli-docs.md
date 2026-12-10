# Desktop In-App Guide & Dynamic Demos + Website CLI Docs Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a persistent, step-controllable, skippable Guide & Interactive Demo Center + Live UI Spotlight Tour strictly inside Desktop Settings, and publish comprehensive, code-verified CLI documentation on the website (`website/cli.html`) linked across the site, CLI help, and `docs/CLI.md`.

**Architecture:** Desktop guidance is encapsulated in two offline, zero-dependency static assets (`static/guide-center.js` and `static/guide-center.css`) mounted inside a dedicated `tutorial` tab in Settings (`static/harness-ui.js`), keeping main workspace chrome untouched. Website CLI documentation lives in a new standalone `website/cli.html` sharing `website/style.css` and `website/site.js`, verified programmatically against `bridge/cli.py` and `bridge/terminal_input.py`.

**Tech Stack:** Vanilla ES2020 JavaScript + CSS custom properties (desktop Web UI shared by Windows Setup/Portable, macOS Electron, browser, and incremental bundles), Static HTML/CSS/JS (`website/`), Python 3.11+ (`bridge/cli.py`, `bridge/terminal.py`, `unittest` + Node `vm` frontend tests).

**Spec:** [2026-12-10-desktop-guide-and-cli-docs-design.md](file:///d:/AnY-source/docs/superpowers/specs/2026-12-10-desktop-guide-and-cli-docs-design.md)

## Global Constraints

- Desktop Guide & Demos entry point lives **only inside Settings** as a dedicated persistent `tutorial` tab; do NOT add any new persistent button to the top toolbar, sidebar, or chat area in `index.html`.
- Existing empty-room greet button (`data-greet-action="tutorial"`), new `/guide` (aliases `tutorial`, `教学`, `指南`) slash command, and `/help` modal CTA all open `openAppSettings('tutorial')`.
- Every one of the 7 desktop modules MUST provide: a 4-step interactive animated demo (play/pause, prev/next, direct step-pill jump, replay), structured tutorial steps + tips + shortcuts/commands, a "在界面上带我走一遍" live spotlight tour trigger, and a "前往对应功能" action.
- Live UI Spotlight Walkthrough MUST support arbitrary step switching (step pills/dots), prev/next, skip step, instant exit (`×` and `Esc`), return-to-guide link, and clean UI restoration; NEVER auto-launch blocking overlays on first run.
- Zero external frameworks, video/GIF bloat, or CDN links; must support light + dark themes, `zh-CN` + `en` i18n, and `prefers-reduced-motion: reduce`.
- `website/cli.html` and `docs/CLI.md` MUST match actual `bridge/cli.py` subcommands and `bridge/terminal_input.py` `COMMANDS` 100% — no fabricated commands or unshipped capabilities.
- Python tests MUST be run one file at a time (e.g. `python -m unittest test_guide_center`) from `tests/` per `AGENTS.md`.

## Review Focus

- **Hidden/missing spotlight target in empty room or collapsed layout**: Launching a spotlight tour when no room is active (or target element is `hidden`/zero-rect) must fall back to a centered step card with intact step-jump, skip, and `Esc` exit — never throw or leave a stuck backdrop. (Pinned in Task 1)
- **Reduced motion & user-interaction pause**: Demo controller must start paused when `prefers-reduced-motion: reduce` is true, and pause auto-advance on manual step click/prev/next so users can read without jumping. (Pinned in Task 1)
- **Corrupt or throwing `localStorage` (`any_guide_progress_v1`)**: Invalid JSON or throwing `getItem`/`setItem` must degrade silently to empty default progress without breaking Settings → 使用教学. (Pinned in Task 1)
- **Timer cleanup, drawer restore & Settings return stack**: Switching off `tutorial` tab or exiting a spotlight tour must clear timers, remove overlay nodes, restore any temporarily opened unpinned `#side` drawer, and preserve `pushModalBack` when opening `openAgents` / `startConnectionWizard` from Module 1. (Pinned in Task 1 & Task 2)
- **Code-to-docs drift on CLI commands**: Automated test extracts every command from `bridge/terminal_input.py` (`COMMANDS`) and top-level subcommands from `bridge/cli.py` and verifies all appear in `website/cli.html`. (Pinned in Task 3)

---

### Task 1: Desktop Guide Center Engine, 7 Animated Feature Demos & Spotlight Walkthrough

**Files:**
- Create: `static/guide-center.js`
- Create: `static/guide-center.css`
- Test: `tests/test_guide_center.py`

**Interfaces:**
- Consumes: Global desktop helpers when present (`openAppSettings`, `hideModal`, `pushModalBack`, `startConnectionWizard`, `openAgents`, `openNewProject`, `openDebate`, `openSlashSkillsModal`, `openRoomMembers`, `setSideTab`, `toggleSide`, `switchNavPane`, `renderOnboarding`, `buildOnboardingState`, `S`, `CONTACTS`, `esc`).
- Produces:
  - CommonJS / `window.anyGuideCenter` API:
    - `GUIDE_MODULES`: array of 7 module objects `{ id, badge, badgeEn, title, titleEn, summary, summaryEn, keywords, demoSteps[4], tutorial: { steps, tips, shortcuts, commands }, tourSteps, deepAction }`
    - `QUICK_TOUR_STEPS`: array of 6 core end-to-end spotlight steps
    - `filterGuideModules(query, lang)` → filtered `GUIDE_MODULES`
    - `createDemoController({ stepCount, reducedMotion, intervalMs, onChange })` → `{ getState(), play(), pause(), toggle(), next(), prev(), goTo(idx), replay(), destroy() }`
    - `createSpotlightController({ steps, resolveTarget, onRender, onExit, onComplete })` → `{ getState(), start(idx?), next(), prev(), skip(), goTo(idx), exit(reason?), destroy() }`
    - `loadGuideProgress(storage?)`, `saveGuideProgress(progress, storage?)`, `markModuleVisited(id, storage?)`, `markTourCompleted(id, storage?)`, `resetGuideProgress(storage?)`
    - `renderDemoStageHtml(moduleId, stepIndex, lang)` → semantic HTML/SVG string for the given module & step
    - `renderInSettings(container, options)` → `{ destroy() }`
    - `startTour(tourId, options)` → boolean
    - `stopTour()` → void

- [ ] **Step 1: Write the failing unit tests in `tests/test_guide_center.py`**

Create `tests/test_guide_center.py` using Node to verify:
1. `GUIDE_MODULES` has exact 7 IDs (`quickstart`, `collab`, `debate`, `safety`, `models-skills`, `remote-invite`, `board-shortcuts`), each with bilingual titles/summaries, 4 `demoSteps`, non-empty `tutorial.steps`, `tips`, `tourSteps`, and valid `renderDemoStageHtml(id, i, 'zh-CN'|'en')` output for every step `0..3`.
2. `filterGuideModules('论道', 'zh-CN')` matches `debate`; `filterGuideModules('/undo', 'zh-CN')` matches `safety`; empty query returns all 7.
3. `createDemoController`: respects `reducedMotion: true` (starts paused at step 0), supports `goTo(2)`, `next()`, `prev()`, `replay()`, and pauses auto-play when `goTo`/`next`/`prev` is invoked manually.
4. `createSpotlightController`: supports `start()`, `goTo(idx)`, `skip()` (advances without blocking, completes on last step), `prev()`, `exit('esc')`, and sets `fallbackCentered: true` whenever `resolveTarget(step)` returns `null` or hidden rect — never throws.
5. `loadGuideProgress` / `saveGuideProgress` / `resetGuideProgress`: handles corrupt JSON (`"{bad"`) and throwing `Storage` stubs gracefully without throwing, persists `visitedModules`, `completedTours`, and `lastModuleId`.
6. `renderInSettings` cleans up its auto-play timer on `destroy()`.

- [ ] **Step 2: Run test to verify it fails**

Run: `Set-Location d:\AnY-source\tests; python -m unittest test_guide_center -v`
Expected: FAIL (`Cannot find module './static/guide-center.js'`).

- [ ] **Step 3: Implement `static/guide-center.js`**

Implement an IIFE exporting to both `window.anyGuideCenter` and `module.exports` (matching `static/harness-ui.js` pattern):
- Data catalog for all 7 modules (bilingual `zh-CN` & `en`), each with 4 distinct visual demo steps (`renderDemoStageHtml` produces crisp, theme-variable-driven mini-UI mockups: contacts scan & badge verify, `@` mention routing & parallel replies, R1 blind debate → R2 critique → summary, discuss/work mode switch + file lock badge + git diff undo, model/effort popover + `/skills` autocomplete + `/handoff`, network mode + QR invite + 6-digit device approval, goal pin + board checklist + wrap-up output + shortcut grid).
- `QUICK_TOUR_STEPS` (6 steps across `#navContactsButton`, `#projectAdd`, `#ta`, `#composerModeBtn`, `#debateBtn`, `#sideToggleBtn`).
- Pure controllers `createDemoController` and `createSpotlightController` with `reducedMotion`, hover/manual pause, `skip()`, `goTo()`, `exit()`, `fallbackCentered`, and `prepare()`/`restore()` hooks (tracking whether `#side` or sidebar was temporarily opened and restoring on exit).
- Settings workbench renderer `renderInSettings(container, options)`:
  - Top bar: search input (`#guideSearchInput`), progress pill (`已了解 X / 7`), Reset progress button, and「新手全景导览」button.
  - Left column: 7 clickable module items with visited checkmarks + keyboard `ArrowUp`/`ArrowDown`.
  - Right column: header with「在界面上带我走一遍」and「前往对应功能」; interactive Demo Stage with clickable step pills (`1..4`), Prev / Play·Pause / Next / Replay controls, progress bar, and live step caption; Tutorial section (ordered steps, callout tips, shortcut/command chips); plus Module 1 (`quickstart`) live room readiness card mount (`#guideLiveOnboardMount`) calling `options.renderLiveOnboarding` when provided.
- Live Spotlight DOM overlay (`.guide-spotlight-root`, `.guide-spotlight-ring`, `.guide-spotlight-card`) with smart viewport placement, `ResizeObserver`/scroll tracking, clickable step dots, Prev / Skip / Next·Done / `×` Exit (`Esc`), and「返回使用教学」link.

- [ ] **Step 4: Implement `static/guide-center.css`**

Style the Guide Center workbench, all 7 animated demo scenes (subtle CSS keyframe transitions on `[data-demo-step]`, disabled cleanly under `@media (prefers-reduced-motion: reduce)`), narrow-screen single-column fallback (`< 860px`), and the Spotlight overlay + floating card using existing CSS custom properties (`--bg-app`, `--bg-elevated`, `--fg`, `--mut`, `--line`, `--soft`, `--btn`, `--btn-fg`, `--hover`) so both light and dark themes look native.

- [ ] **Step 5: Run tests to verify they pass**

Run: `Set-Location d:\AnY-source\tests; python -m unittest test_guide_center -v`
Expected: PASS (all tests green).

- [ ] **Step 6: Commit**

```powershell
Set-Location d:\AnY-source
git add static/guide-center.js static/guide-center.css tests/test_guide_center.py
git commit -m "feat(guide): add in-app interactive guide center and spotlight tour engine"
```

---

### Task 2: Integrate Persistent Guide Tab into Desktop Settings, Slash Commands & Existing Tests

**Files:**
- Modify: `index.html:16-21,126-133`
- Modify: `static/harness-ui.js` (`I18N`, `SLASH_COMMANDS`, `renderSettingsShell`, `renderAboutTab`, `bindSettingsTab`, `openAppSettings`, `showSlashHelpModal`, `executeSlashCommand`, `syncEmptyGreetGuide`, `renderOnboarding` back-stack target)
- Modify: `static/harness-ui.css` (`#mbox:has(#appSettingsModal[data-active-tab="tutorial"])` width/height expansion)
- Test: `tests/test_harness_ui.py`, `tests/test_simplified_frontend.py`

**Interfaces:**
- Consumes: `window.anyGuideCenter.renderInSettings(container, opts)` from Task 1.
- Produces:
  - Persistent `tutorial` tab in `openAppSettings('tutorial')` (`data-settings-tab="tutorial"`, `#appSettingsModal[data-active-tab="tutorial"]`, `#guideCenterMount`).
  - Slash command `/guide` (aliases `['tutorial', '教学', '指南']`) executing `openAppSettings('tutorial')`.
  - Clean modal-close lifecycle: closing Settings or switching away from `tutorial` destroys any active `guideCenter` demo timer.

- [ ] **Step 1: Update assertions in `tests/test_harness_ui.py` and `tests/test_simplified_frontend.py` (TDD red)**

1. In `tests/test_harness_ui.py`:
   - Check `index.html` loads `href="/static/guide-center.css"` and `src="/static/guide-center.js"`, and assert NO new persistent guide/tutorial button was added to `<header class="chat-toolbar">` or `<nav id="rooms">` (`assertNotIn('openGuideBtn', html)` / toolbar unchanged).
   - Update section 6 (`test_harness_ui.py:424`): replace `aboutTutorialMount` assertion with assertions that `tutorial` is a first-class tab in `renderSettingsShell`, `openAppSettings('tutorial')` does NOT redirect to `about`, `/guide` slash command exists, and `aboutTutorialMount` is removed from `renderAboutTab`.
   - Update section 8 (`test_harness_ui.py:482`): verify `#mbox:has(#appSettingsModal[data-active-tab="tutorial"])` rule exists in `static/harness-ui.css` instead of removed `.about-tutorial`.
2. In `tests/test_simplified_frontend.py`:
   - Load `static/guide-center.js` into the VM sandbox alongside `static/harness-ui.js`.
   - Update section 6 (`test_simplified_frontend.py:307-321`): verify `ctx.openAppSettings('tutorial')` opens the dedicated `tutorial` tab (`#guideCenterMount`), renders Module 1's live onboarding actions (`data-onboard-action="manage"`), and clicking `manage` → `openContactPolicy` → Back → Back returns cleanly to Settings `tutorial` tab (`#appSettingsModal`).

- [ ] **Step 2: Run affected tests to verify they fail**

Run:
```powershell
Set-Location d:\AnY-source\tests
python -m unittest test_harness_ui -v
python -m unittest test_simplified_frontend -v
```
Expected: FAIL on the newly updated assertions.

- [ ] **Step 3: Wire `index.html`, `static/harness-ui.js`, and `static/harness-ui.css`**

1. `index.html`: add `<link rel="stylesheet" href="/static/guide-center.css">` after `harness-ui.css` and `<script data-workspace-script src="/static/guide-center.js"></script>` before `harness-ui.js`. Make zero changes to main toolbar/sidebar buttons.
2. `static/harness-ui.js`:
   - Add `['tutorial', t('settings.tutorial')]` to `tabs` in `renderSettingsShell()` (between `extensions` and `about`), and add `data-active-tab="' + esc(activeTab) + '"` on `#appSettingsModal`.
   - Remove `if (tab === 'tutorial') tab = 'about';` from `openAppSettings()`.
   - Remove `aboutTutorialMount` block from `renderAboutTab()` and `bindSettingsTab('about')`.
   - Add `tutorial` branch in `openAppSettings()` rendering `<div id="guideCenterMount" class="guide-center-mount"></div>` and in `bindSettingsTab('tutorial')` mounting `root.anyGuideCenter.renderInSettings(mount, { lang, renderLiveOnboarding: renderOnboarding, openTab: openAppSettings, onCloseModal: hideModal })`.
   - Destroy previous `activeGuideInstance` whenever `openAppSettings()` switches tabs or `hideModal` runs (wrap/hook cleanup safely).
   - Update `renderOnboarding` back-stack pushes from `openAppSettings('about')` → `openAppSettings('tutorial')`.
   - Add `/guide` command (`aliases: ['tutorial', '教学', '指南']`) to `SLASH_COMMANDS` and `executeSlashCommand`, and add a「打开使用教学与动态演示」button inside `showSlashHelpModal()`.
   - Update empty-room `#greetGuide` button label from `新手 3 步引导` to `使用教学与演示` (still opening `openAppSettings('tutorial')`).
3. `static/harness-ui.css`:
   - Add `#mbox:has(#appSettingsModal[data-active-tab="tutorial"])` expanding width to `min(1040px, calc(100vw - 32px))` and height to `min(760px, calc(100vh - 36px))`, while keeping responsive narrow layout clean.

- [ ] **Step 4: Run tests to verify they pass**

Run (one file per process per `AGENTS.md`):
```powershell
Set-Location d:\AnY-source\tests
python -m unittest test_guide_center -v
python -m unittest test_harness_ui -v
python -m unittest test_simplified_frontend -v
python -m unittest test_ui_ux_batch1 -v
python -m unittest test_ui_ux_batch2 -v
python -m unittest test_ui_ux_batch3 -v
```
Expected: All PASS.

- [ ] **Step 5: Commit**

```powershell
Set-Location d:\AnY-source
git add index.html static/harness-ui.js static/harness-ui.css tests/test_harness_ui.py tests/test_simplified_frontend.py
git commit -m "feat(desktop): mount persistent interactive guide center inside Settings"
```

---

### Task 3: Website Standalone CLI Documentation Page (`website/cli.html`) & Interactive Search/Copy

**Files:**
- Create: `website/cli.html`
- Modify: `website/style.css` (CLI docs styles: command reference blocks, copy buttons, TUI mockup frame, kbd pills, command tables)
- Modify: `website/site.js` (per-code-block `[data-copy-code]` handler + enhanced `[data-doc-search]` block-level filtering)
- Test: `tests/test_cli_installer_and_website.py`

**Interfaces:**
- Consumes: `bridge/terminal_input.py` (`COMMANDS`, `COMMAND_ALIASES`) and `bridge/cli.py` subcommand definitions as the ground-truth catalog; `website/style.css` `.docs-shell`, `.doc-nav`, `.doc-card`, `.doc-callout`, `.nested-shell`; `website/site.js` `copyTextWithFeedback`.
- Produces: Standalone documentation page `website/cli.html` with 8 navigable anchors (`#quickstart`, `#tui`, `#slash-commands`, `#subcommands`, `#workflows`, `#scripting`, `#env`, `#troubleshooting`), live search, and copyable code snippets.

- [ ] **Step 1: Write failing tests in `tests/test_cli_installer_and_website.py`**

Add tests verifying:
1. `website/cli.html` exists and contains all 8 section IDs (`quickstart`, `tui`, `slash-commands`, `subcommands`, `workflows`, `scripting`, `env`, `troubleshooting`), `data-doc-search`, `data-doc-nav`, and `[data-copy-code]` buttons.
2. **Code-to-docs completeness gate**: import `bridge.terminal_input.COMMANDS` and verify every single slash command (`/{name}`) appears in `website/cli.html`; verify every top-level CLI subcommand from `bridge/cli.py` (`open`, `serve`, `rooms`, `send`, `messages`, `contact`, `room`, `device`, `network`, `connect`, `hosts`, `use`, `join`, `leave`, `guest`, `member`, `login`, `logout`, `account`, `agents`, `doctor`, `update`) appears in `website/cli.html`.
3. `website/site.js` handles `[data-copy-code]` copy clicks and block-level filtering in `[data-doc-search]`.

- [ ] **Step 2: Run test to verify it fails**

Run: `Set-Location d:\AnY-source\tests; python -m unittest test_cli_installer_and_website -v`
Expected: FAIL (`website/cli.html` does not exist).

- [ ] **Step 3: Implement `website/cli.html`, CLI doc CSS in `website/style.css`, and copy/search enhancements in `website/site.js`**

1. `website/cli.html`:
   - Consistent `topbar` + `sub-hero` + `docs-shell` sticky sidebar (`docSearchInput` + 8-section `doc-nav` with sub-links).
   - **01 快速开始与安装**: OS tabs (macOS/Linux, Windows PowerShell, Windows CMD, Python 源码), copyable install commands (matching `download.html`), desktop backend auto-reuse & `--port`/`ROUNDTABLE_PORT` explanation.
   - **02 全屏终端界面（TUI）总览与快捷键**: Clean styled TUI layout preview (`[项目首页 | 会话消息 | 右侧看板 | / 与 @ 补全]`) + full verified shortcut table (`F1`, `F2`, `F3`/`Tab`, `F4`, `F7`/`F8`, `Ctrl+R`, `Ctrl+N`, `Ctrl+F`, `Ctrl+L`, `Ctrl+Q`, 双击 `Esc`, `PageUp`/`PageDown`, `Shift+Enter`/`Alt+Enter`, `↑`, 首页 `Enter`/`→`/`a`/`x`).
   - **03 会话内 `/` 斜杠命令大全**: Grouped searchable tables covering all 57 `COMMANDS` from `bridge/terminal_input.py` with arguments, Chinese aliases, and concise descriptions + `//` escape and `@` mention rules.
   - **04 命令行子命令参考**: Categorized reference covering every subcommand and key flag from `bridge/cli.py` (startup, rooms/contacts, Harness `agents`/`doctor`, host `device` & `network`, remote `connect`/`hosts`/`use`, guest `join`/`leave`/`guest`, `member --mount`, cloud `login`/`logout`/`account`, `update`).
   - **05 典型工作流示例**: 5 practical copy-paste recipes (本机接入开会、多 AI 论道、干活审批/占锁/Diff 撤回、远程主机配对与切换、原生终端 `/handoff` & `/return`).
   - **06 脚本与自动化接口（JSON）**: `any rooms`, `any send -` stdin pipe, `any messages --since`, `any doctor --json`, `any update --check --json`.
   - **07 环境变量与数据目录**: `ROUNDTABLE_PORT`, `TEXTUAL_ANIMATIONS=none`, `NO_COLOR`, `ANY_NO_SPLASH=1`, shared vs standalone data directory.
   - **08 诊断、更新与排查**: `any doctor`, `any update`, PATH fix (`$HOME/.local/bin`), `data/bridge.log`.
2. `website/style.css`: add compact, dark-theme-native styles for `.cli-code-block`, `.cli-code-head`, `.cli-table`, `.cli-tui-preview`, `.cli-kbd`, `.cli-badge`, and responsive wrapping on narrow screens.
3. `website/site.js`:
   - Wire all `[data-copy-code]` buttons using `copyTextWithFeedback`, temporarily updating button label to `已复制` for 1.8s.
   - Enhance `[data-doc-search]` so when searching inside pages with `.doc-card[data-doc-block]` / `tr[data-doc-row]`, individual matching rows/cards filter cleanly within matching sections (preserving existing `support.html` behavior).

- [ ] **Step 4: Run test to verify it passes**

Run: `Set-Location d:\AnY-source\tests; python -m unittest test_cli_installer_and_website -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```powershell
Set-Location d:\AnY-source
git add website/cli.html website/style.css website/site.js tests/test_cli_installer_and_website.py
git commit -m "docs(website): add standalone comprehensive CLI documentation page"
```

---

### Task 4: Cross-Link Website Pages, CLI In-App Help & Sync `docs/CLI.md`

**Files:**
- Modify: `website/support.html`, `website/download.html`, `website/index.html`, `website/capabilities.html`, `website/mcp.html`, `website/macos.html`
- Modify: `bridge/terminal.py` (`HelpModal`)
- Modify: `bridge/cli.py` (`ArgumentParser` epilog)
- Modify: `docs/CLI.md`
- Test: `tests/test_cli.py`, `tests/test_cli_installer_and_website.py`

**Interfaces:**
- Consumes: `website/cli.html` (Task 3) published at `https://lugen4570-hash.github.io/AnY_Agents_and_You/cli.html`.
- Produces: Discoverable links across website pages, CLI `F1` help modal, `any --help`, and synchronized `docs/CLI.md`.

- [ ] **Step 1: Write failing tests in `tests/test_cli_installer_and_website.py` and `tests/test_cli.py`**

1. In `tests/test_cli_installer_and_website.py`: assert `support.html`, `download.html`, `index.html`, `capabilities.html`, `mcp.html`, and `macos.html` all contain `cli.html` links (zero broken links).
2. In `tests/test_cli.py`: assert `any --help` output includes `https://lugen4570-hash.github.io/AnY_Agents_and_You/cli.html`, and `bridge/terminal.py` `HelpModal` text includes `cli.html`.

- [ ] **Step 2: Run tests to verify they fail**

Run:
```powershell
Set-Location d:\AnY-source\tests
python -m unittest test_cli_installer_and_website -v
python -m unittest test_cli -v
```
Expected: FAIL on the new link assertions.

- [ ] **Step 3: Update website cross-links, CLI help strings, and `docs/CLI.md`**

1. `website/support.html`: add prominent CTA link to `cli.html` inside `#install-cli` and sidebar nav (`CLI 完整文档 ↗`), and point footer「终端 CLI」to `cli.html`.
2. `website/download.html`: add「CLI 使用文档 ↗」link to `cli.html` under `#cli` panel, and update footer link.
3. `website/index.html`, `website/capabilities.html`, `website/mcp.html`, `website/macos.html`: update footer Docs column link to `cli.html`.
4. `bridge/terminal.py`: add official CLI docs URL line (`完整 CLI 使用文档：https://lugen4570-hash.github.io/AnY_Agents_and_You/cli.html`) inside `HelpModal.compose()`.
5. `bridge/cli.py`: set `epilog="完整 CLI 使用文档：https://lugen4570-hash.github.io/AnY_Agents_and_You/cli.html"` on main `ArgumentParser`.
6. `docs/CLI.md`: update to link `cli.html` at the top and include the newly documented subcommands (`device`, `network`, `connect`/`hosts`/`use`, `join`/`leave`/`guest`, `member`, `agents`, `doctor`, `update`) and updated slash commands.

- [ ] **Step 4: Run tests to verify they pass**

Run:
```powershell
Set-Location d:\AnY-source\tests
python -m unittest test_cli_installer_and_website -v
python -m unittest test_cli -v
```
Expected: All PASS.

- [ ] **Step 5: Commit**

```powershell
Set-Location d:\AnY-source
git add website/support.html website/download.html website/index.html website/capabilities.html website/mcp.html website/macos.html bridge/terminal.py bridge/cli.py docs/CLI.md tests/test_cli.py tests/test_cli_installer_and_website.py
git commit -m "docs(cli): cross-link CLI docs across website, TUI help, and docs/CLI.md"
```

---

### Task 5: End-to-End Verification & Real-Browser Visual/Interactive Acceptance

**Files:**
- Verify only (fix any visual/layout/runtime defects found)

- [ ] **Step 1: Run all relevant Python test suites individually (per `AGENTS.md`)**

Run each in its own command/process:
```powershell
Set-Location d:\AnY-source\tests
python -m unittest test_guide_center -v
python -m unittest test_harness_ui -v
python -m unittest test_simplified_frontend -v
python -m unittest test_cli_installer_and_website -v
python -m unittest test_cli -v
python -m unittest test_app_bundle_build -v
python -m unittest test_ui_ux_batch1 -v
python -m unittest test_ui_ux_batch2 -v
python -m unittest test_ui_ux_batch3 -v
```
Expected: All PASS (0 failures).

- [ ] **Step 2: Real-browser visual & interactive acceptance of Desktop Guide Center & Spotlight Tour**

Start local AnY server on a test port (`ROUNDTABLE_NO_BROWSER=1`), open in browser (or browser subagent), and verify:
1. Main interface has NO added persistent help/guide buttons in topbar or sidebar.
2. Opening Settings (`⚙️`) shows persistent「使用教学」tab; switching to it smoothly expands modal and displays 7 modules, search, progress pill, and animated demo stage.
3. Step switching (clicking step pills 1→2→3→4, Prev/Next, Pause/Play, Replay) updates visuals and captions accurately across light & dark themes and zh-CN & en.
4. Clicking「在界面上带我走一遍」closes Settings, opens the spotlight ring + floating card on live UI controls, allows clicking step dots, skipping a step, pressing `Esc` to exit cleanly, and clicking「返回使用教学」to return to Settings.
5. Verify narrow viewport (`760px`) renders cleanly without horizontal overflow.

- [ ] **Step 3: Real-browser visual & interactive acceptance of `website/cli.html` & cross-links**

Serve `website/` locally and verify:
1. `website/cli.html` layout, sidebar TOC active highlight, real-time search filtering (e.g. searching `/handoff`, `device`, `doctor`), and `[data-copy-code]` button feedback.
2. Cross-links from `support.html`, `download.html`, and footer navigate cleanly to `cli.html`.

- [ ] **Step 4: Commit any polish fixes discovered during visual verification**

If any polish edits were made, re-run affected tests and commit cleanly.
