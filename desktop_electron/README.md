# AnY Electron 桌面预览版

AnY 桌面入口和工作区资源随安装包交付。Electron 主进程启动或连接本机 Python 核心，并校验版本、核心路径和数据目录。主窗口通过应用内协议调用核心，凭证留在主进程。便携浏览器与 CLI 继续使用同一套核心协议及数据目录。

## Windows 开发与构建

```powershell
npm.cmd --prefix desktop_electron ci
npm.cmd --prefix desktop_electron start
npm.cmd --prefix desktop_electron run test:smoke
.\build_exe.ps1 -Mode onedir
npm.cmd --prefix desktop_electron run dist:win
```

启动源码版需要能从 PATH 调用 Python，也可通过 `ROUNDTABLE_PYTHON` 指定。安装包输出到 `desktop_electron/dist/`。预览版使用独立应用标识。需要使用已有数据时，可通过 `ROUNDTABLE_LOG_DIR` 指定目录。同一个数据目录由一个核心进程持有。遇到其他安装实例占用默认端口时，先退出该实例再打开预览版。

正式 Windows 安装程序沿用现有 Inno Setup 应用标识与安装位置，桌面程序使用安装目录的 `data/`。先运行 `build_exe.ps1` 构建核心，再运行 `build_electron.ps1 -RequireSignature` 生成安装程序。使用 `-TestBuild` 可以生成隔离的安装验证版本，用 `node desktop_electron/tests/install-windows.cjs dist/AnY-Setup-<版本>-test.exe` 验证安装、运行中保护、覆盖安装和卸载数据保留。

## macOS 构建

在 macOS 上运行 `bash packaging/build_electron_macos.sh arm64` 或 `bash packaging/build_electron_macos.sh x86_64`。当前 Electron 版本对应 macOS 13 及以上。Intel 和 Apple Silicon 的安装、签名、公证和旧数据读取仍需在各自机器上验证。

## 界面接入

桌面设计文件放在 `renderer/`。启动页入口为 `startup.html`，调用 `window.anyDesktop.getStatus()` 和 `onStatus(callback)` 接收状态，通过 `retry()` 和 `openLogs()` 提供恢复操作。主窗口加载该目录的 `workspace.css` 和 `workspace.js`，聊天、附件和设置继续复用共有的业务界面。

Windows x64 `2.8.39-preview.2` 随包包含独立启动页和桌面工作区。冒烟测试覆盖端口冲突、界面重试、认证 API、附件沙箱、核心重连和会话历史读取。已从打包后的应用启动随包交付的核心。当前安装包未签名，干净机器离线安装、覆盖升级和回滚仍需验收。完成这些验证后再切换正式更新入口。

## 2.8.45 Windows 候选交付

Windows x64 安装包、桌面 ZIP、便携浏览器版、成员连接包和 MCP 包已构建。测试安装使用独立目录，确认运行中的覆盖安装和卸载会被拦截，退出后可以覆盖安装，卸载会保留原数据。完整 Python 回归跑过 588 项，初跑的五个失败模块在修正测试夹具或隔离复跑后均通过。构建报告和 SHA-256 清单在 `dist/`。

Electron 版通过官网清单检查版本并校验下载值。下载完成后可在文件管理器中定位安装包，退出 AnY 后运行安装。旧版更新器只接受 100 MiB 以下的安装包，从 2.8.44 迁移需要直接下载并覆盖安装。

安装程序当前未签名。本机没有可用的受信任代码签名私钥，仓库也尚无签名配置。干净机器离线验收、macOS Intel 与 Apple Silicon 验收、正式 Release 和官网切换仍待完成。

最新 Windows 自用候选包已合入首次接入、发送、上传、撤回、退出、联系人与更新确认的应用内提示，以及消息右键菜单。包内桌面前端和便携浏览器前端均已核对。Electron 冒烟覆盖首次接入版本校验、右键打开撤回操作、默认聚焦取消以及 Esc 取消保留消息。
