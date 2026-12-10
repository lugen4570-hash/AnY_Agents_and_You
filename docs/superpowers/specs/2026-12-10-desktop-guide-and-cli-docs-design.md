# 桌面端应用内动态引导教程与官网 CLI 文档设计文档

**日期**：2026-12-10  
**状态**：待评审  
**覆盖渠道**：桌面端（Windows 安装版/便携版、macOS Apple Silicon/Intel Electron 版、本地浏览器端共用的 Web 前端）、CLI 终端端（`bridge/cli.py` + `bridge/terminal.py`）、官网（`website/`）与仓库文档（`docs/CLI.md`）

---

## 1. 背景与目标（Intent & Why）

AnY 的核心定位是 **Harness 时代的零配置图形化协同工作台与安全驾驶舱**，服务对象包含大量不想折腾命令行、初次接触多 AI 协作的普通开发者与中小团队，同时也为重度终端用户提供全屏 TUI 与子命令 CLI。

当前现状存在两个明显断层：
1. **桌面端学习门槛高、功能发现难**：目前应用内只有藏在「设置 → 关于与更新」底部的简陋「新手 3 步引导」，没有可视化动态演示，也没有系统化的功能教程。用户在尚未装好多个 Harness 时，无法直观理解「多 AI 论道」「讨论/干活模式」「文件锁与按步撤回」「跨设备/个人设备配对」等核心价值。
2. **CLI 文档严重滞后于真实能力**：CLI 已具备丰富的 TUI 斜杠命令、快捷键以及 `device`、`network`、`connect/hosts/use`、`join/guest`、`member`、`doctor`、`agents`、`update` 等子命令，但官网 `support.html` 仅用十余行摘要一笔带过，`docs/CLI.md` 也落后于代码。

### 目标（Goals）
- **桌面端应用内教学与教程一体化**：在「设置」中新增独立常驻的「使用教学」标签页（不向主界面顶栏或侧栏增加任何新按钮），以成熟商业产品的教程中心标准组织内容，做到**每个核心功能同时配备交互式动态演示 + 结构化图文教程 + 真实界面分步聚光灯导览**。
- **可控、无压的动态导览体验**：无论是内置动画演示还是真实界面聚光灯导览，均支持**切分步骤（任意跳转、上一步/下一步）、播放/暂停、跳过单步、随时 `Esc`/按钮退出**，并持久化学习进度，绝不强行弹窗阻断工作流。
- **官网独立 CLI 使用文档**：参考 Claude Code / GitHub CLI / Stripe Docs 的文档体验，在官网上线独立的 `website/cli.html` 参考文档页，完整、准确覆盖安装、TUI 界面与快捷键、全部斜杠命令、全部子命令、脚本 JSON 自动化与排障，并与官网其他页面、CLI 终端内帮助及 `docs/CLI.md` 同步打通。

### 非目标（Non-Goals）
- **不**在桌面端主界面顶栏、聊天区或侧栏新增任何常驻帮助按钮（严格遵守“只放到设置内”的用户要求）。
- **不**引入重型第三方前端框架、外部视频/GIF 大文件或外网 CDN 资源（桌面端与便携版必须完全离线可用）。
- **不**在未获得用户明确发起前，于首次启动时强制弹出全屏遮罩阻断用户使用。
- **不**编造尚未上线的功能（如云账号跨网穿透中继等仍需如实标注现状或按已实现功能说明）。

### 反目标（Anti-Goals：出现即视为失败）
- 聚光灯导览在空房间、侧栏收起或窄窗口下卡死、遮挡不可点、或报错无法退出。
- 动态演示只是纯静态文字卡片或无法切分步骤的不可控循环动图。
- 官网 CLI 文档中出现代码里不存在的命令/参数，或遗漏核心子命令与 TUI 命令。
- 破坏桌面端既有浅色/深色主题、中英双语切换、键盘无障碍与现有单测。

---

## 2. 约束条件（Constraints）

1. **入口位置硬约束**：桌面端使用指南入口**只放在「设置」内**（作为设置左侧导航中的独立常驻标签页 `tutorial`）。现有空会话欢迎页里的「新手引导」快捷入口与 `/guide`、`/tutorial`、`/help` 命令可直达该设置标签页，但不在主界面新增任何常驻新按钮。
2. **全平台同步与离线自包含**：新增桌面前端资源（如 `static/guide-center.js`、`static/guide-center.css`）必须位于 `static/` 下并被 `index.html` 加载，确保 Windows 安装版/便携版、macOS Electron 版、本地浏览器端与增量热更新包（`AnY-App` bundle）天然同步，零外网依赖。
3. **主题、语言与动效无障碍**：
   - 严格复用现有 CSS 变量（`--bg-app`、`--bg-elevated`、`--fg`、`--mut`、`--line`、`--btn` 等），浅色与深色模式均可清晰阅读。
   - 支持简体中文（主）与 English（同步双语字典），跟随设置中的界面语言偏好。
   - 遵循 `prefers-reduced-motion: reduce`：检测到减弱动效偏好时，演示舞台默认停在步骤 1 并关闭自动轮播，仍允许用户手动逐步切换。
4. **代码与文档 100% 一致**：官网 `cli.html` 与 `docs/CLI.md` 必须以 `bridge/cli.py` 和 `bridge/terminal_input.py` / `bridge/terminal.py` 为唯一事实源。

---

## 3. 备选方案对比（Approaches）

| 方案 | 形态 | 权衡 | 结论 |
| --- | --- | --- | --- |
| **方案 A（已选，限定设置内常驻）** | 设置内独立常驻「使用教学」双栏指南中心（左侧功能目录+搜索+进度，右侧交互式分步动态演示+图文教程）+ 可随时启动的真实界面聚光灯导览；官网新增独立 `website/cli.html` | 居中大模态给复杂动画演示（论道、文件锁、撤回）充足空间，不侵占主界面任何空间；数据与渲染解耦，易维护；CLI 文档独立成站，搜索与分享体验好 | **采用**（用户选择 A，且明确限定只放到设置内） |
| **方案 B** | 主界面右侧停靠伴随式教学抽屉 + CLI 文档并入 `support.html` | 与现有右侧「会议详情与看板 (`#side`)」冲突，窄窗下过挤，且违背主界面零新增入口的清爽诉求；`support.html` 塞入全部 CLI 文档后过长 | 放弃 |
| **方案 C** | 切换到隔离的「演示沙盒会话」在真实聊天气泡中脚本回放 + 独立 `cli.html` | 与 `app-core.js`/`app-meeting.js` 房间轮询、草稿和状态机强耦合，串扰与维护风险高，单功能速查成本大 | 放弃 |

---

## 4. 桌面端设计：设置内「使用教学」中心 + 真实界面聚光灯导览

### 4.1 入口与设置窗口布局
- **设置侧栏常驻标签**：在 `static/harness-ui.js` 的 `renderSettingsShell()` 中，将 `tutorial`（「使用教学」/「Guide & Demos」）恢复为独立一级导航项（位于「扩展」与「关于与更新」之间），移除 `if (tab === 'tutorial') tab = 'about';` 的重定向，并从「关于与更新」底部移除旧版 `aboutTutorialMount` 避免重复。
- **已有快捷触发联动**（不新增主界面按钮）：
  - 空会话欢迎区的既有「新手引导」按钮继续调用 `openAppSettings('tutorial')`，进入设置内的使用教学页（文案统一为「使用教学与演示」/「Guide & Demos」）。
  - 斜杠命令新增 `/guide`（别名 `/tutorial`、`/教学`、`/指南`），输入后直接调用 `openAppSettings('tutorial')`；`/help` 弹窗顶部增加「打开完整使用教学与动态演示」按钮。
- **窗口尺寸自适应**：当 `#appSettingsModal` 处于 `tutorial` 标签页时（通过 `data-active-tab="tutorial"` 标识），`#mbox` 平滑扩展为 `width: min(1040px, calc(100vw - 32px))`、`height: min(760px, calc(100vh - 36px))`；切回其他设置标签页时恢复原 `780px` 宽度；窄屏（`< 860px`）自动折叠为单栏纵向排布。

### 4.2 指南中心双栏结构（设置在左，指南主区双栏）
在 `.settings-body` 内渲染指南中心工作台：
1. **顶部快捷条**：
   - 标题与一句话说明 + **搜索框**（按功能名、关键词、斜杠命令、快捷键实时过滤模块）+ **「从头带我逛一遍界面」**（一键启动全流程聚光灯导览）+ 进度胶囊（如「已了解 3 / 7」与重置按钮）。
2. **左侧功能目录（约 220px）**：
   - 展示 7 大功能模块，每项显示序号/图标、标题、副标签（如「入门必看」「协作」「安全护栏」）、已读/已练勾选状态。
   - 支持键盘 `↑`/`↓` 切换。
3. **右侧功能详情区**：
   - **头部**：模块标题、核心价值一句话、以及两个行动按钮：
     - **「在界面上带我走一遍」**（启动该模块的真实界面聚光灯分步导览）
     - **「前往对应功能」**（直接跳转到对应的真实界面操作，如打开连接向导、成员权限、新建项目等，并保留设置返回栈 `pushModalBack`）
   - **上半区 — 分步交互式动态演示舞台（Interactive Demo Stage）**：
     - 独立微界面画布（基于语义化 HTML/CSS/SVG 构建，模拟 AnY 真实界面元素与动效，支持浅/深主题）。
     - **完整分步控制栏**：
       - 可点击的**步骤分段条**（如 `1. 扫描本机` → `2. 验证接入` → `3. 创建会话` → `4. 收到回复`），点击任意步骤立刻切换该步动画与画面。
       - **上一步 / 播放·暂停 / 下一步 / 重播** 按钮。
       - 实时步骤说明条（当前步骤序号 `2 / 4` + 发生了什么 + 为什么这样设计）。
     - 自动播放每步停留约 3.2 秒，用户手动点击步骤/悬停舞台时自动暂停，避免画面在阅读时跳走。
   - **下半区 — 配套使用说明教程**：
     - **实操步骤**（有序 1–4 步，清晰对应界面按钮名称与路径）
     - **关键要点与边界提示**（如讨论模式与干活模式边界、文件锁范围、密钥安全边界）
     - **关联快捷键与 `/` 命令芯片**（清晰展示该功能对应的快捷键和斜杠命令）
   - **模块 1 专属附带 — 本机就绪状态自检卡片**：
     - 保留并升级原 3 步引导的实用价值：实时读取当前会话 `S` 与 `CONTACTS`，展示「已接入 AI 状态」与「一键发送实测回复消息」按钮（兼容并保留从教学页打开 `openAgents` 后返回教学页的导航体验）。

### 4.3 七大核心功能模块清单（每项均有 4 步动态演示 + 配套教程 + 聚光灯导览）

| 序号 | 模块主题 | 动态演示 4 步脚本（示例画面） | 教程与要点覆盖 | 专项聚光灯导览目标 |
| --- | --- | --- | --- | --- |
| 01 | **快速上手与接入 Harness** | ① 打开联系人「＋ 接入」→ ② 自动扫描本机 CLI/ACP 或配置桌面 MCP → ③ 勾选验证并加入联系人 → ④ 建项目选目录，发测试消息收首条回复 | 本机 CLI/ACP vs 桌面 MCP 区别；复用本机账号与额度；零 CLI 时的 2 分钟安装引导；内置实时自检卡片 | `#navContactsButton` → `#contactsAdd` → `#projectAdd` → `#rNew` |
| 02 | **项目、会话与 `@` 多 AI 协作** | ① 按工作文件夹/Git 分支建项目与会话 → ② 不写 `@` 发给全员 / `@codex` 定向提问 → ③ 多 AI 并行回复、共享上下文但记忆独立 → ④ 引用消息定点追问、撤回重编与重试 | 项目与独立会话区别；`@` 定向路由规则；引用回复、消息撤回退回输入框、上下文压缩 `/compact` | `#roomList` → `#ta` → `#composerTargetHint` → `#send` |
| 03 | **多 AI 论道（交叉评审）** | ① 点「多AI论道」选议题、参辩成员、轮数与总结人 → ② 第 1 轮并行盲答，互不抄袭 → ③ 第 2 轮起依次反驳/补充（无新意见自动跳过）→ ④ 总结人收束结论，支持提前结束与续论 | 适用场景（架构评审/方案比选/排障）；`/debate`、`/debate-finish`、`/debate-continue`；最少/最多轮数含义 | `#debateBtn` → `#ta` → `#feed` |
| 04 | **讨论/干活模式、文件锁与按步撤回** | ① 默认「讨论模式」只分析不改文件 → ② 切到「干活模式」并开启成员「允许干活」权限 → ③ 并发编辑触发文件锁阻断冲突 + 「我在改…」手动占锁 → ④ 右侧「改动」看 Diff 并按步撤回 | 讨论模式只读边界；成员级权限隔离；私有 Git 索引不污染 `git status`；命令行副作用边界提示 | `#composerModeBtn` → `#sideToggleBtn` → `[data-side-tab="changes"]` → `#cMine` |
| 05 | **模型切换、扩展技能与 `/` 命令** | ① 点击底部「模型」给空闲成员切换模型与思考强度（不阻塞忙成员）→ ② 打开「扩展」查看/导入技能、插件与 MCP → ③ 输入 `/` 唤出命令与技能补全菜单 → ④ 用 `/handoff` 交接原生终端与 `/return` 收回 | 独立调度不阻塞；桌面端 MCP 成员技能由原软件管理；常用 `/` 命令与 `//` 转义 | `#composerModelBtn` → `#composerExtBtn` → `#ta` |
| 06 | **邀请协作者、跨设备与我的设备** | ① 检查主机网络模式（仅本机 / 局域网与 Tailscale / 自定义域名）→ ② 邀请访客（只读/发言/唤起 AI 权限 + 链接/二维码）→ ③ 跨设备接入远端 Harness（成员连接端 / MCP）→ ④ 手机/远程电脑配对「我的设备」（6 位验证码/二维码） | 局域网与跨网可达地址要求；访客单会话隔离与随时撤销；设备凭据有效期与泄露撤销 | `#navContactsButton` → `#contactsAdd` → `#accountBtn` |
| 07 | **看板、产出落盘与效率快捷键** | ① 右侧「看板」设定会话目标（AI 每次被叫均可见）→ ② 添加待办与公告跟踪进度 → ③ 点击「整理并落盘」沉淀纪要并在「产出」查看 → ④ `Ctrl+K` 搜索、`Ctrl+B` / `Ctrl+\` 切栏、右下角我的发言目录 | 目标持续注入上下文机制；右侧固定模式；全套常用快捷键速查表 | `#sideToggleBtn` → `[data-side-tab="board"]` → `#bWrap` → `#navSearch` |

### 4.4 真实界面聚光灯分步导览引擎（Spotlight Walkthrough）
- **核心能力**：
  - 入口：可从指南中心顶部启动「新手全景导览（约 6 步核心链路）」，或从任一功能模块点击「在界面上带我走一遍」启动该模块专项导览（2–4 步）。
  - **视觉呈现**：半透明暗色背景挖空聚焦（`box-shadow` 聚光灯环 + 柔和脉冲高光框），智能定位的气泡卡片（自动避开屏幕边缘，支持 top/bottom/left/right 自动翻转）。
  - **可控交互（满足“切分步骤、可跳过/退出”）**：
    - 顶部展示所属主题、进度（`步骤 2 / 4`）与可点击的**步骤圆点/胶囊条**（允许用户自由切到任意一步）。
    - 底部控制按钮：**「上一步」**、**「跳过此步」**（跳过并跳至下一步）、**「下一步 / 完成」**，右上角 **「× 退出」**（同步绑定 `Esc` 键随时退出）。
    - 顶部或底部提供 **「返回使用教学」** 小链接，点击后结束导览并重新打开设置内当前功能模块。
  - **界面自动准备与状态还原**：
    - 每一步支持可选 `prepare()` 钩子（例如：目标在左侧栏时自动确保侧栏展开并切到「会话」或「联系人」；目标在右侧栏时自动展开 `#side` 并切到对应 `agents`/`board`/`changes`/`output` 标签页）。
    - 导览结束或退出时，自动清理遮罩、高亮类与键盘监听；若之前为了演示临时展开了未固定的右侧抽屉，可按原状态还原，不留脏 UI 状态。
  - **容错降级**：若某步的目标 DOM 在当前房间状态不存在或不可见（例如尚未创建任何会话导致 `#sideToggleBtn` 或 `#composerModeBtn` 隐藏），导览不卡死、不报错，自动切换为屏幕居中说明卡片并提示「创建或打开一场会话后可在界面上看到该控件」，用户仍可继续下一步、跳过或退出。

### 4.5 进度持久化
- 使用 `localStorage` 键 `any_guide_progress_v1` 存储 JSON：`{ visitedModules: string[], completedTours: string[], lastModuleId: string }`。
- 仅存轻量状态，容错 `try/catch` 防止无痕模式或存储受限报错。

---

## 5. 官网与 CLI 文档设计

### 5.1 官网新增独立 CLI 文档页：`website/cli.html`
沿用官网统一的视觉体系（`website/style.css` + `website/site.js` 的深色美学、`topbar`、`docs-shell` 双栏布局与实时搜索），并补充 CLI 参考文档专用样式（命令代码块 + 一键复制按钮、快捷键 `kbd` 徽章、命令参数表格、模拟终端预览框、示例输出折叠/展示区）。

#### 页面结构与目录（8 大章节）
1. **01 快速开始与安装**：
   - 操作系统切换（macOS / Linux / Windows PowerShell / Windows CMD / Python 源码安装），一键复制安装命令。
   - 解释「自动复用桌面端后台 vs 独立启动后台」的共享数据机制，以及 `--port` / `ROUNDTABLE_PORT` 指定端口规则。
2. **02 全屏终端界面（TUI）总览与快捷键**：
   - 结构化终端视图示意（项目首页、会话消息区、顶部成员状态条、右侧看板抽屉、输入框 `@`/`/` 补全弹窗与底部状态栏）。
   - 完整快捷键速查表（核对 `bridge/terminal.py`：`F1`、`F2`、`F3`/`Tab`、`F4`、`F7`/`F8`、`Ctrl+R`、`Ctrl+N`、`Ctrl+F`、`Ctrl+L`、`Ctrl+Q`、双击 `Esc`、`PageUp`/`PageDown`、`Shift+Enter`/`Alt+Enter`、`↑` 历史发言、首页 `Enter`/`→`/`a`/`x`）。
3. **03 会话内 `/` 斜杠命令大全**：
   - 完整覆盖 `bridge/terminal_input.py` 中全部 **57 个真实命令**及其中文别名，按场景分组（可按关键词实时检索）：
     - 会话与项目：`/new` `/resume` `/project` `/rename` `/archive` `/delete` `/trash` `/status` `/find` `/quit`
     - 成员与 Harness 接入：`/scan` `/connect` `/agents` `/contact-add` `/invite` `/share` `/kick` `/perm` `/endpoint` `/skills`
     - 对话、论道与控制：`/model` `/debate` `/debate-continue` `/debate-finish` `/stop` `/retry` `/recall` `/reply` `/copy` `/attach` `/compact` `/session-reset`
     - 干活模式、审批与安全撤回：`/mode` `/approve` `/reject` `/claim` `/unclaim` `/diff` `/undo` `/wrapup`
     - 原生终端交接：`/handoff` `/return`
     - 目标与看板：`/announce` `/note` `/todo` `/done` `/undone` `/board-del`
     - 账号、设备、网络、主题与更新：`/account` `/login` `/logout` `/device` `/network` `/theme` `/update` `/help`
   - 注明 `//` 转义普通以 `/` 开头消息的规则，以及 `@` 多成员补全规则。
4. **04 命令行子命令参考（CLI Subcommands）**：
   - 完整覆盖 `bridge/cli.py` 全部顶层子命令与参数：
     - 启动与后台：`any`、`any open [ROOM_ID]`、`any serve`
     - 联系人与房间：`any contact add/key`、`any room new/share`
     - 本机 Harness 管理与体检：`any agents`、`any doctor [--json]`
     - 主机设备与远程权限：`any device list/pending/add/pair/pair-status/approve/reject/revoke/config/pause/resume/management-keys/workspace/worker-create/worker-revoke/guest-runner/agent-transfer/agent-accept/cloud-bind/cloud-recover`
     - 主机网络模式：`any network status/mode/set-url`
     - 远程主机连接：`any connect`、`any hosts list/use/remove`、`any use`
     - 游客参会：`any join`、`any leave`、`any guest rooms/messages/send`
     - 跨设备成员端：`any member`（含 `--mount`）
     - 云账号：`any login`、`any logout`、`any account status/devices/rename/revoke/pair`
     - CLI 独立更新：`any update [--check] [--json]`
5. **05 典型场景工作流（Recipes）**：
   - 场景 1：终端 30 秒接入本机 Claude Code / Codex 并开会
   - 场景 2：终端发起多 AI 论道、提前总结与续论
   - 场景 3：干活模式审批（`F7`/`F8`）、文件占锁（`/claim`）与查看 Diff / 撤回（`/diff`、`/undo`）
   - 场景 4：无头/远程电脑配对与切换主机（`any network` + `any device add/approve` + `any connect` + `any use`）
   - 场景 5：把会话交接给原生 CLI（`/handoff`）并在完成后收回（`/return`）
6. **06 脚本与自动化接口（JSON 输出）**：
   - `any rooms`、`any send`（含 `-` 从 stdin 读多行）、`any messages --since` 游标增量拉取、`any doctor --json`、`any update --check --json` 及实用 Shell 管道示例。
7. **07 环境变量与数据目录**：
   - `ROUNDTABLE_PORT`、`TEXTUAL_ANIMATIONS=none`、`NO_COLOR`、`ANY_NO_SPLASH=1`；与桌面端共用后台 vs CLI 独立数据目录行为说明。
8. **08 排查与升级**：
   - `any doctor` 自检、`$HOME/.local/bin` PATH 提示、CLI 与桌面端更新解耦机制、`data/bridge.log` 排查位置。

### 5.2 官网导航、跨页互链与 CLI 终端内入口
- **官网互链**：
  - `website/support.html`：侧栏与「安装 → CLI 终端」卡片加入醒目入口链接 `cli.html`（「查看完整 CLI 使用文档 →」），保留简明安装与速览。
  - `website/download.html`：在 CLI 终端下载面板下方增加「CLI 使用文档 ↗」链接指向 `cli.html`。
  - 官网所有页面（`index.html`、`capabilities.html`、`support.html`、`download.html`、`mcp.html`、`macos.html`、`cli.html`）页脚「文档」列统一将「终端 CLI」指向 `cli.html`（或新增「CLI 使用文档」入口），并在 `cli.html` 顶栏高亮「支持」或保持导航一致。
- **CLI 终端内入口同步**：
  - `bridge/terminal.py` 的 `HelpModal`（`F1` 弹窗）顶部/底部显示完整 CLI 官网文档地址 `https://lugen4570-hash.github.io/AnY_Agents_and_You/cli.html`。
  - `bridge/cli.py` 主 `ArgumentParser` 的 `epilog` 增加官网文档提示行。
- **仓库文档同步**：
  - 同步更新 `docs/CLI.md`，补齐此前缺失的子命令与最新斜杠命令，并在文首链接官网完整 CLI 文档页。

---

## 6. 测试与验证策略

1. **桌面端前端单测（Node + Python `unittest`）**：
   - 更新并扩展 `tests/test_harness_ui.py` 与 `tests/test_simplified_frontend.py`：
     - 验证 `tutorial` 为设置内独立常驻标签页，不再映射到 `about`；主界面 `index.html` 不新增额外常驻指南按钮。
     - 验证 7 大模块元数据完整（中英文标题、每模块 >=3 步演示脚本、教程内容、聚光灯步骤定义）。
     - 验证演示状态机（播放/暂停、上一步/下一步、步骤跳转、重播、`prefers-reduced-motion` 行为）与聚光灯导览状态机（步骤切换、跳过、退出、缺失 DOM 降级、进度持久化）。
     - 验证模块 1 实时自检卡片及从教学页打开「管理本会话成员 (`openAgents`)」后返回设置教学页的返回栈链路。
     - 验证 `/guide`、`/tutorial` 斜杠命令正确打开 `openAppSettings('tutorial')`。
2. **官网与 CLI 验证**：
   - 扩展 `tests/test_cli_installer_and_website.py` 与 `tests/test_cli.py`：
     - 校验 `website/cli.html` 存在、关键 HTML 结构完整、所有 `bridge/terminal_input.py` 中的斜杠命令与 `bridge/cli.py` 的核心子命令在 `cli.html` 中均有覆盖（防止文档与代码脱节）。
     - 校验 `support.html`、`download.html` 及页脚均正确链接到 `cli.html` 且无死链。
     - 校验 CLI `HelpModal` 与 `any --help` 包含官网 CLI 文档链接。
3. **浏览器真实视觉与交互验收**：
   - 本地启动 AnY 服务，在真实浏览器中验收桌面端浅色/深色模式、中文/英文切换、设置内指南中心各模块动画步进、真实界面聚光灯高亮定位与 `Esc`/跳过/切步、以及窄窗口响应式布局。
   - 本地预览 `website/cli.html` 与 `website/support.html`，验收搜索过滤、一键复制、锚点跳转与移动端折叠布局。

---

## 7. 交由实现者决定的细节（Left to the Builder）

- `static/guide-center.js` 与 `static/guide-center.css` 的内部函数拆分、DOM 类名与微动效缓动曲线。
- 7 个模块演示舞台内部的具体 SVG/HTML 图形绘制与示意文案润色（需严格对齐本设计定义的 4 步核心流程与真实产品语义）。
- `website/cli.html` 中具体 CSS class 命名与 `website/site.js` 中一键复制按钮的复用方式。
- `tests/` 中具体测试用例拆分与运行组织方式（须遵守 `AGENTS.md` 中 Python 单测按文件单独执行的约定）。
