# AnY 客户端拆分与 Windows 原生预览

Windows 原生预览用 WPF 打开会话、发消息和显示回复。它与浏览器、CLI 一起连接本机 AnY 核心。WPF 仅保留为本地参考，不再是发布路线。正式桌面客户端采用 Flutter，共享 Windows 和 macOS 的界面与客户端逻辑。现有 Windows 和 macOS 安装包继续服务用户，直至各平台的 Flutter 安装和升级路径就绪。

窗口沿用网页版的浅色配色和工作区结构。左侧按项目浏览会话，也能切换到联系人。中间显示历史和实时回复，右上角打开会话成员面板。侧栏可拖动和收起。使用 Ctrl+K 聚焦会话搜索，Ctrl+Enter 从输入框发送消息。

布局与消息样式集中在 `WorkspaceView.cs` 和 `NativeStyle.cs`。修改原生端的配色、间距和布局时，通常只涉及这两个文件。网页的 CSS 和 WPF 样式各自维护，统一改版时需要同步更新。

## 构建和试用

在 Windows PowerShell 中运行 `./desktop_native/build.ps1`。脚本使用 Windows 64 位 .NET Framework 4.8 的编译工具，生成 `dist/native-preview/AnY-Native-Preview.exe`。

- 已打开 AnY 时，运行预览即可连接默认端口 `8765`。窗口底部显示实际数据目录。
- 未打开 AnY 时，预览会查找自己旁边或默认安装目录下的 `AnYCore.exe`。从源码试用可以显式指定启动文件、Python 和测试数据目录。

```powershell
$env:ROUNDTABLE_CORE = (Resolve-Path .\roundtable.py).Path
$env:ROUNDTABLE_PYTHON = (Get-Command python).Source
$env:ROUNDTABLE_LOG_DIR = Join-Path $PWD '.test-tmp\native-data'
$env:ROUNDTABLE_PORT = '18765'
.\dist\native-preview\AnY-Native-Preview.exe
```

要用现有数据冷启动，把 `ROUNDTABLE_LOG_DIR` 指到原核心的数据目录，先退出原核心。两者同时使用时，让它们接入同一个端口。原生预览的「在浏览器打开」会打开当前核心与会话。CLI 可用 `any --port 18765 rooms` 查看同一份会话。

## 目前各入口怎么工作

| 入口 | 启动、通信和数据 |
| --- | --- |
| Windows 正式桌面 | [Tauri 启动器](../desktop_tauri/src-tauri/src/backend.rs)找同目录的 `AnYCore.exe`，校验后台版本、安装位置和数据路径。窗口用 WebView2 访问本机 HTTP。默认读写核心旁边的 `data`，安装器将核心及其 `_internal` 资源装到同目录。 |
| Windows 便携版 | [PyInstaller](../build_exe.ps1)用 `roundtable.py` 打单文件包。双击先启动核心，再打开系统浏览器。默认数据在 EXE 旁的 `data`。WebView2 由正式 Windows 桌面壳使用，便携版使用系统浏览器。 |
| 浏览器 | 核心提供 [页面和静态资源](../bridge/web.py)。页面从本机入口取得管理员令牌，通过本机 HTTP 读写会话。浏览器保存部分界面状态和草稿，正式会话和联系人由核心落盘。 |
| CLI | [命令行](../bridge/cli.py)通过同一回环 HTTP 接口发送请求。交互模式先查正在运行的核心，必要时[自行启动](../bridge/cli_autostart.py)。Windows 自启默认用 `%LOCALAPPDATA%\AnYCLI\data`，兼容旧的 `CojamCLI` 目录。只执行 `rooms`、`send` 等子命令时需要已有核心。 |
| macOS 正式桌面 | [pywebview 启动器](../desktop_shell/main.py)调用 `AnY.app` 里的核心。默认目录是 `~/Library/Application Support/AnY`，已有 Cojam 目录时可沿用旧路径。页面仍由本机核心提供。 |
| Python 核心 | [入口](../roundtable.py)启动 `bridge.web`。默认监听 `127.0.0.1:8765`，并按现有逻辑尝试提供局域网和 Tailscale 接入。会话元数据和逐行消息在 `data/meetings`，联系人、权限、连接和发现缓存由对应模块管理。路径可由 `ROUNDTABLE_LOG_DIR` 覆盖。 |

Windows 先构建 PyInstaller 单文件便携版和目录式核心，再用 Rust、MSVC 构建 Tauri，最后由 Inno Setup 生成安装器。发布脚本核验签名并组装安装、便携和成员附件。桌面更新由核心读取官网清单并检查版本和 SHA-256，CLI 有自己的更新清单。macOS 脚本建立 Python 虚拟环境，按 arm64 或 x86_64 构建 `AnY.app`，做 ad hoc 签名并生成 ZIP、DMG 和哈希。安装时把应用拖到 Applications。打包脚本里的 ad hoc 签名与 Apple Developer ID 签名、公证是不同的交付方式。见 [Windows 发布组包](../packaging/build_release.py)、[macOS 构建脚本](../packaging/build_macos.sh)和[应用内更新](../docs/UPDATES.md)。

官网负责分发可执行文件。用户下载便携程序，在自己的电脑上运行，浏览器访问 `127.0.0.1`，会话数据仍在电脑上。打开官网直接在云端运行会话需要另外提供身份、执行服务、存储和授权，这条交付路径单独评估。

## 正式桌面走 Flutter，WPF 保留为本地参考

拆分前的 WPF 样机已经能在已有核心上显示会话、历史和撤回状态，并能切换和手动刷新。它采用列表虚拟化，缺少自启、会话创建、发消息、实时回复和退出协调。继续用 WPF 能直接验证这些路径，并使用 Windows 的布局、输入和辅助功能。WPF 只支持 Windows。正式切换时还需要验收 DPI、输入法、文件选择、签名更新和不同屏幕上的窗口布局。[Microsoft WPF 文档](https://learn.microsoft.com/en-us/dotnet/desktop/wpf/overview)

Flutter 桌面的会话、项目与联系人、Harness 和 MCP 配置、附件、权限与设置以现有 AnY 界面为基准，复用本机核心、HTTP 接口和已有数据。Windows 和 macOS 各自接入现有的核心打包方式，并完成安装、卸载、签名和更新。发布验收包含旧数据升级、多客户端共用核心、后台任务在关窗后收尾、中文输入、键盘操作和窗口缩放。Intel Mac 保留现有入口，面向它的 Flutter 支持范围随官方支持周期确定。[Flutter 桌面文档](https://docs.flutter.dev/platform-integration/desktop)

## 三个客户端只让一个核心写数据

房间、联系人、Harness 调度、MCP、附件存储、设备身份和权限判断都留在 Python 核心。WPF 复用目前的本机管理员认证、会话和联系人 API。浏览器实现的界面状态、编辑器、附件预览、授权确认、设置面板和更新提示需要各自的桌面交互。外部联系人和 MCP 仍沿用各自的认证，和本机所有者会话分别管理。

WPF 用 `/api/server/info` 检查接口版本 3，读取 `/api/server/runtime` 显示数据路径。明确指定数据路径时，它会检查该路径与正在监听的核心是否一致。它不会用安装器版本号拒绝接口兼容的核心。新核心给旧包增加了可选的 `messages?since=…&live=1` 响应字段，旧核心仍可通过已有的 `state` 返回运行进度。Codex app-server 的文本增量由核心积累为临时片段，最终消息仍从历史读取。其他 Harness 显示各自现有的进度和最终回复。[Codex app-server 协议](https://developers.openai.com/siwc/token-sharing-open-source/codex-app-server)

现有数据目录可直接读取。新核心在数据目录持有操作系统文件锁，第二个新核心即使使用不同端口，也不能同时写该目录。进程异常退出后系统释放锁，文件可留在目录内。旧核心不认识这把锁。新旧并行验证时，继续用同一个端口共享核心，或为不同端口使用不同数据目录。已有数据目录也不需要复制到预览文件夹。

WPF、浏览器和交互 CLI 各自向核心登记活动会话。关闭 WPF 只注销自己的活动记录。由 WPF 拉起的新核心会等其他客户端退出并且已开始或排队的任务收尾，再关后台。窗口异常退出时，核心在活动记录过期后执行同样处理。预览接入已运行的老核心时，关停沿用该核心原来的策略。独立的 `any serve` 可按命令行入口常驻。

## 迁移进度

| 功能 | Windows 原生预览 | 后续交付 |
| --- | --- | --- |
| 会话和文本 | 接入或启动核心、按项目浏览会话、按项目名或会话名搜索、历史、切换、新建、发送、撤回状态、跟随回复 | 历史正文搜索、分页、项目和归档管理、富文本、引用及撤回操作 |
| 联系人 | 浏览和搜索联系人、在会话详情里查看或修改成员。核心保留现有成员的权限，并拒绝覆盖其他客户端刚保存的成员名单 | 编辑联系人、接入向导、外部或停用成员的管理 |
| Harness 和 MCP | 沿用运行时、文本发言和 `@` 调度，可查看运行进度和停止当前会话任务 | Harness 安装与配置、模型切换、MCP 配置、任务重试 |
| 附件和文件 | 选择并发送本地附件，从历史保存到指定文件夹 | 图片和文档预览、工作目录选择 |
| 设置和权限 | 请求仍由核心按既有权限处理 | 原生编辑权限、确认高权限操作、设备配对、文件锁和快照界面 |
| 安装和更新 | 独立构建并探索与旧核心兼容的行为 | 原生安装、签名、自动更新、macOS 免安装入口及实机验收 |

表格记录的是 WPF 已有能力，可供 Flutter 正式桌面实现时比对。WPF 预览的「在浏览器打开」可继续处理同一会话。

## 点击延迟排查

在 Windows 实机上对已安装的 AnY 2.8.31 测量了三次本机 API 请求。下表为最短和最长完整响应耗时，包括本机传输。

| 接口 | 实测 |
| --- | ---: |
| 房间列表 | 9–27 毫秒 |
| 回收站 | 7–25 毫秒 |
| 会话状态 | 46–50 毫秒 |
| 当前会话首次历史 | 2–28 毫秒 |
| 连接设置 | 3–7 毫秒 |
| 联系人列表 | 1.8–3.1 秒 |
| 联系人列表，强制重读 | 2.8–5.1 秒 |
| 发现入口 | 首次 4.3 秒，随后 4–12 毫秒 |

在同一版本上另外用独立 Chromium 会话测了点击到弹窗主体出现的时间。常规设置为 20–154 毫秒，新建会话为 2.2–3.8 秒，会话成员与权限为 2.7–6.9 秒。「Agent 与连接」一次在 4.2 秒时完成，另一次在 8 秒观察窗口内仍未完成。测试禁用了请求写入，计时包含浏览器刷新和当时后台的并发负载。

- 上表是拆分前样机针对 2.8.31 的记录。当前源码的浏览器和 WPF 新建窗口已可走 `/api/agents?summary=1`，主动扫描仍可能查 PATH 和已安装应用。注册表首次加载、发现缓存未命中时的同步查询、核心启动时的 LAN 和 Tailscale 探测都要单测。Tailscale 命令的超时上限是 2 秒。
- 浏览器会话每 1.5 秒轮询消息和完整状态，完整状态包含 Git、模型、权限与工具信息。WPF 每 650 毫秒读一次当前会话的消息增量和实时回复。此路径跳过完整状态，旧核心仍会在运行任务期间读取完整状态。
- WPF 不用初始化 WebView2，长列表只创建可见区域附近的控件，分隔条可调整会话列表宽度。首次仍要下载和反序列化全段历史，便携单文件的解包也发生在核心侧。启动收益、长历史滚动表现和缩放交互需要在同一设备、同一份数据上对比，旧表不能当作本次 WPF 的实测结果。

## 回归命令

在 Windows 运行 `python tests/test_native_runtime.py`，覆盖旧格式的会话和联系人、浏览器入口与 CLI 共用核心、成员并发修改、权限保留、附件读写、实时片段到最终落盘、忙碌退出、不同端口的数据锁和强制退出后重启。`python tests/test_live_gen.py` 还会验证 Codex 增量拼接以及保密论道内容的过滤。

Windows 上已用隔离数据操作真实 WPF 窗口，验证启动核心、新建会话、切换联系人与会话视图、搜索会话、打开详情、保存成员、发送消息、在窗口中看到流式文本、保存最终回复及退出。同一次测试通过 WPF 的 HTTP 客户端上传和保存附件，对比了本机文件内容。文件选择器和保存对话框还需要手动验收。

原有生命周期套件有一项因 detached worker 未启动而失败。用本轮改动前的 `62a3482` 单独运行同一测试，复现了相同错误。
