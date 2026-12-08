# AnY 桌面端 & CLI UI/UX 与跨端同步审计记录（2026-12-08）

- **审计基线**：源码 `b78df95`（桌面端 `v2.8.58` / CLI `v2.8.49`）
- **审计范围**：Electron 桌面壳（`desktop_electron/`）、前端工作台（`index.html`、`static/*`）、终端客户端与命令行（`bridge/cli*.py`、`bridge/terminal*.py`）
- **产品锚点**：Harness 时代的零配置图形化协同工作台与安全驾驶舱；遵循所有客户端（桌面端、CLI、便携版）与操作系统/架构（Windows、macOS Apple 芯片 & Intel、Linux）同步迭代约定。

---

## 一、桌面端现存 UI/UX 问题与毛刺（修 / 改）

- [x] **D1. 新建会话忽略 Agent 的 `default_join` 默认勾选配置**（2026-12-08 第一批已修：`openNew()` 仅预选显式 `default_join === true` 的联系人，保持推荐默认不强勾选）
  - 位置：`static/workspace.js`（`L308`）、`static/agent-settings.js`（`L63`）
  - 现象：Agent 高级设置提供「新建会话时默认邀请（默认勾选此 Agent）」，但 `openNew()` 传给 `memberPermissionRow` 的 `selected` 硬编码为 `false`。每次建房都要重新手动勾选常用 AI，新手也易建出 0 成员空房间。
- [x] **D2. 快捷键冲突、Tooltip 误导与 macOS 键标错配**（2026-12-08 第一批已修：统一 `Ctrl/⌘+B` 开关侧栏与提示文案、macOS 自动显示 `⌘ K`/`⌘B`、移除 Electron 重复 `Ctrl+K` 监听）
  - 位置：`index.html`（`L27, L30, L43`）、`static/workspace.js`（`L679-L680`）、`desktop_electron/renderer/workspace.js`（`L142-L154`）
  - 现象：`#navClose` / `#navToggle` 的 tooltip 写 `Ctrl+K`，但 `Ctrl+K` 实际只展开侧栏并聚焦搜索框、从不收起侧栏，缺少标准侧栏开关快捷键（如 `Ctrl/⌘+B`）；Electron 侧与 Web 侧重复监听 `Ctrl+K`，且 Electron 侧未判断 `#modal` 是否打开、未从联系人视图切回会话视图；macOS 下搜索框 `<kbd>` 仍写死 `Ctrl K` 未切为 `⌘ K`。
- [x] **D3. 右侧详情栏「固定」存在三套断点打架**（2026-12-08 第一批已修：统一 JS 与 CSS 固定/按钮断点至 `1100px`）
  - 位置：`static/app-meeting.js`（`L130`）、`static/harness-ui.css`（`L142-L143, L2402-L2408`）
  - 现象：JS 在 `1100px` 启用 `meeting-side-docked`，`#sidePin` 按钮在 `1200px` 才显示，网格规则在 `850px` 生效。窗口宽 `1100–1199px` 时面板已被固定但看不到「取消固定」按钮。
- [x] **D4. 深色模式启动闪白 + 启动页标题栏按钮配色不联动**（2026-12-08 第一批已修：`desktop-prefs.json` 记忆主题、`BrowserWindow` 按主题初始化、`titlebar-theme` 放行启动页、`startup.css`/`startup.js` 支持深色联动）
  - 位置：`desktop_electron/main.cjs`（`L275-L279, L334-L339`）、`desktop_electron/renderer/startup.html`、`desktop_electron/renderer/startup.js`
  - 现象：`BrowserWindow` 写死浅色 `backgroundColor: '#f4f3f0'` 与浅色 `titleBarOverlay`；`desktop:titlebar-theme` 白名单仅放行 `/` 不放行 `/renderer/startup.html`，导致深色模式用户启动闪白且启动页右上角窗口按钮配色冲突。
- [x] **D5. 干活模式顶部安全警示视觉被覆盖**（2026-12-08 第一批已修：恢复 `body.work` 顶栏警戒线与 `#modeTag` 胶囊高亮）
  - 位置：`static/app.css`（`L34`）、`static/harness-ui.css`（`L1427-L1430, L2473`）
  - 现象：`body.work header` 原本的警戒色线被 `box-shadow: none !important` 覆盖，切到干活模式后主画布视觉风险区分度偏弱。
- [x] **D6. 拖拽上传虚假成功 Toast & Electron 样式重复**（2026-12-08 第一批已修：通过 `any:upload-result` 按真实上传结果反馈并清理 `workspace.css` 重复块）
  - 位置：`desktop_electron/renderer/workspace.js`（`L116-L122`）、`desktop_electron/renderer/workspace.css`（`L40-L106, L266-L318`）
  - 现象：`window.drop` 立即弹绿色「已添加 N 个附件」，未等待 `upload()` 结果（无会话、超 25MB、上传失败均误报成功）；`workspace.css` 内存在滚动条、状态胶囊、Toast 多段重复定义。

---

## 二、桌面端原生质感与协作驾驶舱升级（优 / 增）

### Electron 壳层原生体验
- [x] **D7. 系统原生通知与任务栏提醒（防错过 90 秒审批）**（2026-12-08 第二批已完成：`desktop:notify`、`flashFrame`/Dock 弹跳、点击通知聚焦对应房间）
  - 窗口失焦/最小化时，对「待确认工具审批 / AI 回复完成 / 执行失败」触发 OS 通知（点击切回对应房间）+ 任务栏闪烁（`flashFrame`）或未读徽标。
- [x] **D8. 窗口位置、尺寸与最大化状态持久化**（2026-12-08 第二批已完成：`desktop-prefs.json` + `resolveWindowBounds` 多屏安全校验）
  - `desktop_electron/main.cjs`（`L335`）当前每次启动重置为 `1280×860`；需持久化 bounds 并做多显示器边界安全校验。
- [x] **D9. 最小化到系统托盘（后台常驻选项）**（2026-12-08 第二批已完成：设置-通用开关 + 系统托盘菜单与关闭隐藏）
  - 支持「关闭窗口时最小化到托盘」，托盘菜单显示运行中任务数、一键恢复主窗口与安全退出，适配长任务与手机远程控制主机场景。
- [x] **D10. 恢复视图缩放并补齐标准桌面快捷键**（2026-12-08 第二批已完成：视图缩放菜单 + `Ctrl/⌘+B`/`\`/`N`/`,`/`F` + 关于页快捷键速查表）
  - `desktop_electron/main.cjs`（`L348-L353`）自定义菜单屏蔽了缩放（`Ctrl/⌘ +` / `-` / `0`）；统一补齐 `Ctrl/⌘+B`（侧栏）、`Ctrl/⌘+\`（右侧面板）、`Ctrl/⌘+N`（新建会话）、`Ctrl/⌘+,`（设置）、`Ctrl/⌘+F`（会话搜索）并在帮助中展示快捷键表。
- [x] **D11. 顶栏「本机核心」胶囊改为轻量状态浮层**（2026-12-08 第二批已完成：点击弹出 `#anyDesktopCorePopover` 展示端口/版本/任务数与日志/数据目录/诊断按钮）
  - `desktop_electron/renderer/workspace.js`（`L69-L71`）当前点击直接打开原始日志文件；改为点击弹出状态卡（端口、版本、运行任务、局域网/手机接入状态，再提供「打开日志 / 复制诊断 / 打开数据目录」）。
- [x] **D12. 本地工作区快捷桌面动作**（2026-12-08 第二批已完成：`#envBox` 与 `#outBox` 支持复制路径、打开目录/定位文件与终端打开）
  - 右侧「环境」工作目录与「改动/产出」文件路径（`static/app-meeting.js` `L251-L256`）支持一键在资源管理器/访达打开、复制路径、在终端打开。

### 多 AI 协同驾驶舱与高频体验
- [x] **D13. 顶栏增加紧凑参会成员态势胶囊**（2026-12-08 第三批已完成：`#headerRosterPills` 展示成员状态与上下文水位，点击直达设置）
  - 关闭右侧栏时也能一眼看到房间成员、在线/待命/运行/交终端状态、当前模型及上下文占用（>80% 预警色），点击直达模型或压缩设置。
- [x] **D14. 输入区补齐 `@` 提及自动补全弹层**（2026-12-08 第三批已完成：`parseMentionQuery`/`buildMentionItems` 接入 `#slashMenu` 弹层）
  - 与 `/slashMenu` 同风格，支持 ID/中文名模糊匹配、上下键选中、展示在线状态与角色标签。
- [x] **D15. 流式回复节流 Markdown 渲染 + 代码块语言栏与语法高亮**（2026-12-08 第三批已完成：`renderLiveAnswer` 120ms 节流 Markdown + `highlightCode` 语言标签与高亮）
  - 流式预览（`static/app-meeting.js` `L57`）从纯 `textContent` 升级为节流 Markdown 渲染；代码块（`static/app-chat.js` `L4`）保留并展示语言标识、头部操作栏与轻量语法高亮。
- [x] **D16. 会话内全文搜索（`Ctrl+F`）+ 向上翻看时的「回到底部 / 新消息」浮条**（2026-12-08 第三批已完成：`#roomSearchBar` 全消息搜索 + `#scrollBottomPill`）
  - `#toc` 目前仅搜索「我的发言」（`static/app-chat.js` `L601-L684`），需补全全部消息搜索与高亮定位，并在用户上滑时于输入框上方提供「↓ 有新回复 / 回到底部」浮条。
- [x] **D17. 干活模式非 Git 目录前置提醒 + Diff 查看器增强**（2026-12-08 第三批已完成：`#nonGitBanner` 提醒 + Diff 行号、`+N -M` 统计与大窗放大）
  - 切入干活模式若非 Git 仓库，给出温和横幅提示与选目录/初始化指引；Diff 查看器补行号、增删统计（`+N -M`）与大窗查看。
- [x] **D18. 建房场景模板、会话置顶、Markdown 导出、命令面板与英文界面收口**（2026-12-08 第三批已完成：3 个快捷模板、右键置顶、`导出 MD`、`Ctrl/⌘+K` 命令面板、`English (Beta)` 标注）
  - 新建会话弹窗提供 2–3 个多 AI 快捷场景模板；侧栏支持置顶会话；支持导出会话为 Markdown；`Ctrl+K` 升级为轻量命令面板；英文模式补全翻译或明确标注 `English (Beta)`。

---

## 三、CLI 与桌面端功能不同步清单（Parity Gaps）

| 编号 | 功能项 | 桌面端现状 | CLI 现状 | 相关代码 |
| --- | --- | --- | --- | --- |
| **P1** ✅ | 端口占用自动回退与发现 | 扫描 `8765–8799` 自动避让并发现已有核心 | 2026-12-08 第一批已同步 `discover_port` 35 端口扫描与回退发现 | `desktop_electron/core.cjs#L169-L186` & `bridge/cli_autostart.py` |
| **P2** ✅ | 流式回复上屏 | 轮询 `messages?live=1` 渲染 `live[ai].answer` | 2026-12-08 第一批已同步 `messages?live=1` 与 `#live-preview` 实时流式预览 | `static/app-runtime.js#L27` & `bridge/terminal.py` |
| **P3** ✅ | 失败重试（含撤回后重试） | 失败卡片支持 `/turn/retry` 与 `/turn/retry/preview` | 2026-12-08 第二批已补 `/retry [成员]` | `static/harness-ui.js#L1446-L1453` & `bridge/terminal.py` |
| **P4** ✅ | 改动 Diff 审阅与撤回预览 | 「改动」Tab 看 `/step/diff`；撤回前调 `/undo/preview` 并确认 | 2026-12-08 已补 `/undo/preview` 确认弹窗与 `/diff [步骤] [路径]` 高亮审阅 | `static/app-meeting.js#L385-L394` & `bridge/terminal.py` |
| **P5** ✅ | 撤回消息确认与草稿回填 | 确认后撤回并自动回填原文/附件/引用到输入框 | 2026-12-08 第一批已补齐 `/recall` 确认弹窗与原文草稿自动回填 | `static/app-chat.js#L146-L199` & `bridge/terminal.py` |
| **P6** ✅ | 用户/人类消息 Markdown 渲染 | 自己、人类成员、AI 全员启用 Markdown | 2026-12-08 第一批已同步全员（除系统消息）启用 Markdown 渲染 | `static/app-chat.js#L89` & `bridge/terminal.py` |
| **P7** ✅ | 引用回复与附件上传 | 支持整条/片段引用、多文件上传与预览 | 2026-12-08 第三批已补 `/attach` 文件上传与 `/reply` 引用回复（含 `#quote-bar`） | `bridge/cli.py`、`bridge/terminal.py` |
| **P8** ✅ | 会话与项目完整生命周期 | 归档、删除进回收站、移动项目、回收站恢复/清空、编辑/删项目 | 2026-12-08 第二批已补 `/archive`、`/delete`、`/trash [restore]` 及首页 `a`/`x` 快捷键 | `bridge/terminal.py` |
| **P9** ✅ | 文件护栏操作（占锁/解锁） | 支持「我在改…」占锁与「放开」强制解锁 | 2026-12-08 第二批已补 `/claim` 与 `/unclaim` 命令 | `bridge/terminal.py` |
| **P10** ✅ | 看板完整操作 | 新增公告/待办、勾选/取消完成、删除条目 | 2026-12-08 第二批已补 `/note`、`/undone`、`/board-del` | `bridge/terminal.py` |
| **P11** ✅ | 成员权限管理与建房选成员 | 建房选成员与多目录分支、会话内调整 4 组权限、移出成员 | 2026-12-08 第二批已补 `/kick`、`/perm` 与 `CreateForm` 目标/选成员 | `bridge/terminal.py` |
| **P12** ✅ | 技能/MCP 配置与 `/` 技能补全 | `/skills` 可开关 MCP/插件/技能；`/` 菜单补全 Agent 技能 | 2026-12-08 第三批已补 `/tools` 技能拉取与 `/` 技能补全 | `bridge/terminal.py`、`bridge/terminal_input.py` |
| **P13** ✅ | 重开 Agent 会话与执行端切换 | 支持 `/session/reset` 与 CLI/桌面端执行切换 | 2026-12-08 第三批已补 `/session-reset`（含确认弹窗）与 `/endpoint` | `bridge/terminal.py` |
| **P14** | 外部协作交互 | 访客邀请、桌面 MCP、外部隔离干活审批、确认分享结果 | TUI 内均无对应入口（`/connect` 仅本机 `cli/acp`） | `bridge/terminal.py#L1360-L1366` |
| **P15**（部分） | 云账号身份、TUI 验证码明文与设备管理 | 显示真实邮箱/昵称；完整设备列表/配对/下线 | 2026-12-08 第一批已同步真实账号身份展示与 TUI/`cloud-recover` 明文验证码；TUI 内设备列表/配对留后续批次 | `bridge/cli_account.py`、`bridge/terminal_account.py`、`bridge/cli.py` |
| **P16** ✅ | 非交互命令输出格式 | `any account devices/pair` 已默认中文 + `--json` | 2026-12-08 第一批已改为 `json.dumps(..., ensure_ascii=False)` 正常输出 UTF-8 中文 | `bridge/cli.py` |

---

## 四、CLI 自身 UI/UX 问题与优化建议

### 需优先修复的毛刺
- [x] **C1. 多个命令未剥离参数前导 `@` & 别名不对齐**（2026-12-08 第一批已修：剥离成员参数前导 `@`，补 `/停`、`/exit` 别名，`/mode` 无参切换模式）
  - `bridge/terminal.py`（`L1450-L1508`）：`/stop`、`/compact`、`/handoff`、`/return`、`/model`、`/invite` 未对成员参数 `.lstrip("@")`，输入 `/compact @claude` 等会失败。
  - `bridge/terminal_input.py`（`L94-L129`）：缺 `/停`（目前仅 `/停止`）、缺 `/exit`，且 `/mode` 无参数时报错而非切换模式。
- [x] **C2. 破坏性操作缺少防误触确认**（2026-12-08 第一批已修：`Esc` 2.5s 双按确认停止；`/undo` 调 `undo/preview` 并弹窗确认；`/recall` 弹窗确认并回填草稿；`/wrapup` 弹窗确认）
  - `bridge/terminal.py`（`L817-L823, L1455-L1485`）：生成中按一次 `Esc` 立即全房 `/stop`；`/undo`、`/recall`、`/wrapup` 均无确认，极易误触中断长任务或改写文件。
- [x] **C3. 右侧详情面板换行宽度硬编码 35 列**（2026-12-08 第一批已修：`_details_wrap_width()` 按实际面板/视口宽度动态计算并在缩放/展开时重排）
  - `bridge/terminal.py`（`L193, L486`）：`_append_wrapped_row(..., total_width=35)` 在窄屏全宽展开时造成大面积右侧留白，极窄终端下折行错乱，应按实际面板宽度动态计算。
- [x] **C4. 审批倒计时非实时 & 易被 `#activity` 4 行高度截断**（2026-12-08 第二批已完成：独立 `#approval-bar` + 1 秒本地倒计时）
  - `bridge/terminal.py`（`L503, L1045-L1046`）：倒计时随 2s 状态轮询才变；多 AI 并发时 4 行状态区易截断审批提示；多条待审批时 `F7/F8` 只报 warning 需手输成员 ID。
- [x] **C5. 翻看历史体验受限**（2026-12-08 第三批已完成：`PageUp`/`PageDown` 滚消息流 + 超 1000 条折叠提示）
  - 聚焦输入框时无法 `PageUp`/`PageDown` 直接滚消息流；上滑阅读无「有新消息 / 回到底部」提示；超 1000 条直接截断无提示（`bridge/terminal.py` `L866-L868`）；输入框草稿仅存内存不落盘（`L544`）。

### 值得优化与新增的 CLI 能力
- [x] **C6. 右侧面板升级为可交互驾驶舱**：已补充 **Git 分支/改动数** 与 **各 AI 上下文水位条（tokens / %）**。
- [x] **C7. 独立置顶审批条 + 终端通知**：输入框上方独立高亮展示待审批操作、本地 1 秒倒计时及可点 `[F7 批准] [F8 拒绝]`；配合终端 Bell / OSC 9 通知防切窗错过审批。
- [x] **C8. 首页增强**：支持 `a` 归档、`x` 删除快捷键；`F1` 升级为独立 `HelpModal` 帮助弹窗。
- [x] **C9. 高频终端命令补齐**：已补齐 `/diff [步骤]`（Rich 高亮 diff）、`/retry [成员]`、`/copy [ID]`（OSC 52 + 系统剪贴板）、`/attach <路径>`、`/reply [ID]`、`/find <关键词>`（`Ctrl+F`）、`/claim` & `/unclaim`、`/kick` & `/perm` 与 `/skills` 技能补全。
- [x] **C10. 浅色终端主题适配 & `any doctor`**：`bridge/terminal_brand.py` 已新增 `any-light` / `any-ansi` 主题与 `/theme` 切换；`any doctor [--json]` 已上线。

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
