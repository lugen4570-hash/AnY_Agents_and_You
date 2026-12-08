# AnY 桌面端 & CLI UI/UX 与跨端同步审计记录（2026-12-08）

- **审计基线**：源码 `b78df95`（桌面端 `v2.8.58` / CLI `v2.8.49`）
- **审计范围**：Electron 桌面壳（`desktop_electron/`）、前端工作台（`index.html`、`static/*`）、终端客户端与命令行（`bridge/cli*.py`、`bridge/terminal*.py`）
- **产品锚点**：Harness 时代的零配置图形化协同工作台与安全驾驶舱；遵循所有客户端（桌面端、CLI、便携版）与操作系统/架构（Windows、macOS Apple 芯片 & Intel、Linux）同步迭代约定。

---

## 一、桌面端现存 UI/UX 问题与毛刺（修 / 改）

- [ ] **D1. 新建会话忽略 Agent 的 `default_join` 默认勾选配置**
  - 位置：`static/workspace.js`（`L308`）、`static/agent-settings.js`（`L63`）
  - 现象：Agent 高级设置提供「新建会话时默认邀请（默认勾选此 Agent）」，但 `openNew()` 传给 `memberPermissionRow` 的 `selected` 硬编码为 `false`。每次建房都要重新手动勾选常用 AI，新手也易建出 0 成员空房间。
- [ ] **D2. 快捷键冲突、Tooltip 误导与 macOS 键标错配**
  - 位置：`index.html`（`L27, L30, L43`）、`static/workspace.js`（`L679-L680`）、`desktop_electron/renderer/workspace.js`（`L142-L154`）
  - 现象：`#navClose` / `#navToggle` 的 tooltip 写 `Ctrl+K`，但 `Ctrl+K` 实际只展开侧栏并聚焦搜索框、从不收起侧栏，缺少标准侧栏开关快捷键（如 `Ctrl/⌘+B`）；Electron 侧与 Web 侧重复监听 `Ctrl+K`，且 Electron 侧未判断 `#modal` 是否打开、未从联系人视图切回会话视图；macOS 下搜索框 `<kbd>` 仍写死 `Ctrl K` 未切为 `⌘ K`。
- [ ] **D3. 右侧详情栏「固定」存在三套断点打架**
  - 位置：`static/app-meeting.js`（`L130`）、`static/harness-ui.css`（`L142-L143, L2402-L2408`）
  - 现象：JS 在 `1100px` 启用 `meeting-side-docked`，`#sidePin` 按钮在 `1200px` 才显示，网格规则在 `850px` 生效。窗口宽 `1100–1199px` 时面板已被固定但看不到「取消固定」按钮。
- [ ] **D4. 深色模式启动闪白 + 启动页标题栏按钮配色不联动**
  - 位置：`desktop_electron/main.cjs`（`L275-L279, L334-L339`）、`desktop_electron/renderer/startup.html`、`desktop_electron/renderer/startup.js`
  - 现象：`BrowserWindow` 写死浅色 `backgroundColor: '#f4f3f0'` 与浅色 `titleBarOverlay`；`desktop:titlebar-theme` 白名单仅放行 `/` 不放行 `/renderer/startup.html`，导致深色模式用户启动闪白且启动页右上角窗口按钮配色冲突。
- [ ] **D5. 干活模式顶部安全警示视觉被覆盖**
  - 位置：`static/app.css`（`L34`）、`static/harness-ui.css`（`L1427-L1430, L2473`）
  - 现象：`body.work header` 原本的警戒色线被 `box-shadow: none !important` 覆盖，切到干活模式后主画布视觉风险区分度偏弱。
- [ ] **D6. 拖拽上传虚假成功 Toast & Electron 样式重复**
  - 位置：`desktop_electron/renderer/workspace.js`（`L116-L122`）、`desktop_electron/renderer/workspace.css`（`L40-L106, L266-L318`）
  - 现象：`window.drop` 立即弹绿色「已添加 N 个附件」，未等待 `upload()` 结果（无会话、超 25MB、上传失败均误报成功）；`workspace.css` 内存在滚动条、状态胶囊、Toast 多段重复定义。

---

## 二、桌面端原生质感与协作驾驶舱升级（优 / 增）

### Electron 壳层原生体验
- [ ] **D7. 系统原生通知与任务栏提醒（防错过 90 秒审批）**
  - 窗口失焦/最小化时，对「待确认工具审批 / AI 回复完成 / 执行失败」触发 OS 通知（点击切回对应房间）+ 任务栏闪烁（`flashFrame`）或未读徽标。
- [ ] **D8. 窗口位置、尺寸与最大化状态持久化**
  - `desktop_electron/main.cjs`（`L335`）当前每次启动重置为 `1280×860`；需持久化 bounds 并做多显示器边界安全校验。
- [ ] **D9. 最小化到系统托盘（后台常驻选项）**
  - 支持「关闭窗口时最小化到托盘」，托盘菜单显示运行中任务数、一键恢复主窗口与安全退出，适配长任务与手机远程控制主机场景。
- [ ] **D10. 恢复视图缩放并补齐标准桌面快捷键**
  - `desktop_electron/main.cjs`（`L348-L353`）自定义菜单屏蔽了缩放（`Ctrl/⌘ +` / `-` / `0`）；统一补齐 `Ctrl/⌘+B`（侧栏）、`Ctrl/⌘+\`（右侧面板）、`Ctrl/⌘+N`（新建会话）、`Ctrl/⌘+,`（设置）、`Ctrl/⌘+F`（会话搜索）并在帮助中展示快捷键表。
- [ ] **D11. 顶栏「本机核心」胶囊改为轻量状态浮层**
  - `desktop_electron/renderer/workspace.js`（`L69-L71`）当前点击直接打开原始日志文件；改为点击弹出状态卡（端口、版本、运行任务、局域网/手机接入状态，再提供「打开日志 / 复制诊断 / 打开数据目录」）。
- [ ] **D12. 本地工作区快捷桌面动作**
  - 右侧「环境」工作目录与「改动/产出」文件路径（`static/app-meeting.js` `L251-L256`）支持一键在资源管理器/访达打开、复制路径、在终端打开。

### 多 AI 协同驾驶舱与高频体验
- [ ] **D13. 顶栏增加紧凑参会成员态势胶囊**
  - 关闭右侧栏时也能一眼看到房间成员、在线/待命/运行/交终端状态、当前模型及上下文占用（>80% 预警色），点击直达模型或压缩设置。
- [ ] **D14. 输入区补齐 `@` 提及自动补全弹层**
  - 与 `/slashMenu` 同风格，支持 ID/中文名模糊匹配、上下键选中、展示在线状态与角色标签。
- [ ] **D15. 流式回复节流 Markdown 渲染 + 代码块语言栏与语法高亮**
  - 流式预览（`static/app-meeting.js` `L57`）从纯 `textContent` 升级为节流 Markdown 渲染；代码块（`static/app-chat.js` `L4`）保留并展示语言标识、头部操作栏与轻量语法高亮。
- [ ] **D16. 会话内全文搜索（`Ctrl+F`）+ 向上翻看时的「回到底部 / 新消息」浮条**
  - `#toc` 目前仅搜索「我的发言」（`static/app-chat.js` `L601-L684`），需补全全部消息搜索与高亮定位，并在用户上滑时于输入框上方提供「↓ 有新回复 / 回到底部」浮条。
- [ ] **D17. 干活模式非 Git 目录前置提醒 + Diff 查看器增强**
  - 切入干活模式若非 Git 仓库，给出温和横幅提示与选目录/初始化指引；Diff 查看器补行号、增删统计（`+N -M`）与大窗查看。
- [ ] **D18. 建房场景模板、会话置顶、Markdown 导出、命令面板与英文界面收口**
  - 新建会话弹窗提供 2–3 个多 AI 快捷场景模板；侧栏支持置顶会话；支持导出会话为 Markdown；`Ctrl+K` 升级为轻量命令面板；英文模式补全翻译或明确标注 `English (Beta)`。

---

## 三、CLI 与桌面端功能不同步清单（Parity Gaps）

| 编号 | 功能项 | 桌面端现状 | CLI 现状 | 相关代码 |
| --- | --- | --- | --- | --- |
| **P1** | 端口占用自动回退与发现 | 扫描 `8765–8799` 自动避让并发现已有核心 | 写死单端口 `8765`，冲突即报错且连不上桌面端回退端口 | `desktop_electron/core.cjs#L169-L186` vs `bridge/cli_autostart.py#L63-L75` |
| **P2** | 流式回复上屏 | 轮询 `messages?live=1` 渲染 `live[ai].answer` | 未带 `live=1`，不显示流式正文 | `static/app-runtime.js#L27` vs `bridge/terminal.py#L1254` |
| **P3** | 失败重试（含撤回后重试） | 失败卡片支持 `/turn/retry` 与 `/turn/retry/preview` | 成员栏标「执行失败」，无 `/retry` 命令 | `static/harness-ui.js#L1446-L1453` vs `bridge/terminal.py#L1010-L1011` |
| **P4** | 改动 Diff 审阅与撤回预览 | 「改动」Tab 看 `/step/diff`；撤回前调 `/undo/preview` 并确认 | 无 diff 查看；`/undo` 无预览无确认直接改磁盘 | `static/app-meeting.js#L385-L394` vs `bridge/terminal.py#L1462-L1473` |
| **P5** | 撤回消息确认与草稿回填 | 确认后撤回并自动回填原文/附件/引用到输入框 | `/recall` 无确认且不回填原文 | `static/app-chat.js#L146-L199` vs `bridge/terminal.py#L1474-L1485` |
| **P6** | 用户/人类消息 Markdown 渲染 | 自己、人类成员、AI 全员启用 Markdown | 仅 AI 启用，用户与人类成员仍纯文本 | `static/app-chat.js#L89` vs `bridge/terminal.py#L136` |
| **P7** | 引用回复与附件上传 | 支持整条/片段引用、多文件上传与预览 | 仅静态显示 `📎 文件名`，无引用与上传入口 | `bridge/terminal.py#L78-L79` |
| **P8** | 会话与项目完整生命周期 | 归档、删除进回收站、移动项目、回收站恢复/清空、编辑/删项目 | 仅支持新建项目/会话与改名 | `bridge/terminal.py` |
| **P9** | 文件护栏操作（占锁/解锁） | 支持「我在改…」占锁与「放开」强制解锁 | 右侧栏仅只读展示锁列表，无占锁/解锁命令 | `bridge/terminal.py#L1103-L1112` |
| **P10** | 看板完整操作 | 新增公告/待办、勾选/取消完成、删除条目 | 仅有 `/todo` 与 `/done` | `bridge/terminal.py#L1511-L1518` |
| **P11** | 成员权限管理与建房选成员 | 建房选成员与多目录分支、会话内调整 4 组权限、移出成员 | `CreateForm` 不能选成员/目标/多目录；`/invite` 仅按默认权限拉人且不可改权限或移出 | `bridge/terminal.py#L313-L368, L1501-L1508` |
| **P12** | 技能/MCP 配置与 `/` 技能补全 | `/skills` 可开关 MCP/插件/技能；`/` 菜单补全 Agent 技能 | `/skills` 只打印数量；`/` 仅补全内置命令 | `bridge/terminal.py#L1405-L1420`、`bridge/terminal_input.py#L288-L308` |
| **P13** | 重开 Agent 会话与执行端切换 | 支持 `/session/reset` 与 CLI/桌面端执行切换 | 无对应命令 | `static/app-meeting.js#L548-L563` |
| **P14** | 外部协作交互 | 访客邀请、桌面 MCP、外部隔离干活审批、确认分享结果 | TUI 内均无对应入口（`/connect` 仅本机 `cli/acp`） | `bridge/terminal.py#L1360-L1366` |
| **P15** | 云账号身份、TUI 验证码明文与设备管理 | 显示真实邮箱/昵称；完整设备列表/配对/下线 | `any account status` 与 TUI 仅写「已登录」；TUI 验证码框仍 `password=True`、`cloud-recover --email` 仍 `getpass` 盲打；TUI 账号弹窗仅登录/退出 | `bridge/cli_account.py#L159-L160`、`bridge/terminal_account.py#L32, L69`、`bridge/cli.py#L221` |
| **P16** | 非交互命令输出格式 | `any account devices/pair` 已默认中文 + `--json` | `any device *`、`any rooms` 等直接输出 `ensure_ascii=True` 原始 JSON（中文转义为 `\uXXXX`） | `bridge/cli.py#L317` |

---

## 四、CLI 自身 UI/UX 问题与优化建议

### 需优先修复的毛刺
- [ ] **C1. 多个命令未剥离参数前导 `@` & 别名不对齐**
  - `bridge/terminal.py`（`L1450-L1508`）：`/stop`、`/compact`、`/handoff`、`/return`、`/model`、`/invite` 未对成员参数 `.lstrip("@")`，输入 `/compact @claude` 等会失败。
  - `bridge/terminal_input.py`（`L94-L129`）：缺 `/停`（目前仅 `/停止`）、缺 `/exit`，且 `/mode` 无参数时报错而非切换模式。
- [ ] **C2. 破坏性操作缺少防误触确认**
  - `bridge/terminal.py`（`L817-L823, L1455-L1485`）：生成中按一次 `Esc` 立即全房 `/stop`；`/undo`、`/recall`、`/wrapup` 均无确认，极易误触中断长任务或改写文件。
- [ ] **C3. 右侧详情面板换行宽度硬编码 35 列**
  - `bridge/terminal.py`（`L193, L486`）：`_append_wrapped_row(..., total_width=35)` 在窄屏全宽展开时造成大面积右侧留白，极窄终端下折行错乱，应按实际面板宽度动态计算。
- [ ] **C4. 审批倒计时非实时 & 易被 `#activity` 4 行高度截断**
  - `bridge/terminal.py`（`L503, L1045-L1046`）：倒计时随 2s 状态轮询才变；多 AI 并发时 4 行状态区易截断审批提示；多条待审批时 `F7/F8` 只报 warning 需手输成员 ID。
- [ ] **C5. 翻看历史体验受限**
  - 聚焦输入框时无法 `PageUp`/`PageDown` 直接滚消息流；上滑阅读无「有新消息 / 回到底部」提示；超 1000 条直接截断无提示（`bridge/terminal.py` `L866-L868`）；输入框草稿仅存内存不落盘（`L544`）。

### 值得优化与新增的 CLI 能力
- [ ] **C6. 右侧面板升级为可交互驾驶舱**：拆分子 Tab 或默认折叠已完成待办，补充 **Git 分支/改动数** 与 **各 AI 上下文水位条（tokens / %）**，支持键盘直接勾选待办、切模型、放开文件锁。
- [ ] **C7. 独立置顶审批条 + 终端通知**：输入框上方独立高亮展示待审批操作、本地 1 秒倒计时及可点 `[F7 批准] [F8 拒绝]`；配合终端 Bell / OSC 9/777 通知防切窗错过审批。
- [ ] **C8. 首页增强**：显示「等你（AI @用户 未读）」与未读计数；支持 `a` 归档、`r` 改名、`x/Del` 删除快捷键；`F1` 改为独立帮助弹窗而非 6 秒 Toast；`Ctrl+R` 支持切换已归档会话。
- [ ] **C9. 高频终端命令补齐**：`/diff [步骤]`（Rich 高亮 diff）、`/retry [成员]`、`/copy [ID]`（支持 OSC 52 剪贴板）、`/attach <路径>`（带路径 Tab 补全）、`/reply [ID]`、`/find <关键词>`（`Ctrl+F`）、`/claim` & `/unclaim`、交互式 `/members` 与 `/skills`。
- [ ] **C10. 浅色终端主题适配 & `any doctor`**：`bridge/terminal_brand.py` 支持浅/深/ANSI 主题切换；统一 `any rooms` / `any device` 人类可读输出 + `--json`（`ensure_ascii=False`）；提供 `any doctor` 一键环境诊断入口。

---

## 五、建议同步迭代批次

1. **第一批（低成本高收益 · 跨端基础修复与防踩坑）**
   - 桌面端：`D1`（建房读 `default_join`）、`D2`（统一 `Ctrl+K`/`Ctrl+B` 与 macOS 键标）、`D3`（右侧固定断点统一）、`D4`（深色启动闪白与标题栏配色）、`D5`（恢复干活模式视觉警示）、`D6`（拖拽 Toast 时机与 CSS 去重）。
   - CLI：`P1`（端口 `8765–8799` 自动发现与回退）、`P2`（`messages?live=1` 流式预览）、`P6`（用户/人类消息 Markdown）、`P15`（真实账号名 + 验证码明文）、`P16`（`ensure_ascii=False`）、`C1`（剥离 `@` 与别名对齐）、`C2`（`Esc`/`/undo`/`/recall`/`/wrapup` 防误触确认 + `/undo/preview` + 撤回草稿回填）、`C3`（动态换行宽度）。
2. **第二批（原生桌面体验 & CLI 核心能力追平）**
   - 桌面端：`D7`（OS 通知与任务栏提醒）、`D8`（窗口状态记忆）、`D9`（系统托盘）、`D10`（视图缩放与快捷键表）、`D11`（核心状态浮层）、`D12`（路径快捷打开）。
   - CLI：`P3`/`P4`（`/retry`、`/diff`）、`P8`/`P9`/`P10`（会话归档/删除/回收站、文件锁、完整看板）、`P11`（权限编辑与建房选成员）、`C4`/`C6`/`C7`（独立审批条 + 终端通知 + 右侧栏 Git/上下文水位）。
3. **第三批（协作驾驶舱与效率进阶）**
   - 桌面端：`D13`（顶栏成员态势胶囊）、`D14`（`@` 补全）、`D15`（流式 Markdown + 代码块高亮）、`D16`（`Ctrl+F` 全文搜索 + 回到底部浮条）、`D17`（非 Git 提醒 + Diff 增强）、`D18`（场景模板、置顶、Markdown 导出、命令面板、英文收口）。
   - CLI：`P7`/`P12`/`P13`（`/attach`、`/reply`、交互式 `/skills` 与 `/` 技能补全、`/session/reset`）、`C5`/`C8`/`C9`/`C10`（`PageUp/Down` 滚消息流、`/copy` OSC 52、`/find`、首页快捷键、浅色主题、`any doctor`）。
