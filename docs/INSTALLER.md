# AnY Windows 安装程序

当前 Windows 桌面版使用 Electron，Inno Setup 6 生成 `AnY-Setup-<版本>.exe`。安装目录内的 `AnY.exe` 启动 `resources\core\AnYCore.exe`，界面资源位于 `resources\ui`。官网提供的便携版是独立核心程序，可在浏览器中使用。商业分发前需满足所用 Inno Setup 版本的商业许可。

安装程序默认安装到当前用户的 `%LOCALAPPDATA%\Programs\AnY`，无需管理员权限；创建开始菜单快捷方式，并默认提供桌面快捷方式。运行中的应用需要先退出。应用首次启动时在安装目录旁创建 `data` 文件夹。

卸载器删除安装时登记的程序和快捷方式，不删除运行时生成的 `data`。因此卸载后安装目录可能保留会话数据。旧的便携 ZIP 或源码版若在其他目录保存数据，安装程序不会自动搬迁：需要用户确认原数据目录后再另行迁移，不应覆盖新安装中已有的数据。

正式发布要求安装程序、便携版、Electron 桌面入口和核心具备受信任的 Authenticode 签名与时间戳。既有的未签名版本和本地测试构建仍可能触发 Windows 安全提示。详见 [Windows 签名流程](SIGNING.md)。

## 构建与验证

运行 `build_exe.ps1` 生成单文件核心 `dist/AnY.exe`、目录核心 `dist/AnYCore/` 和成员连接端源码 ZIP。再运行 `build_electron.ps1` 组装 `desktop_electron/dist/win-unpacked/`，并用 `packaging/any-desktop.iss` 编译安装程序。`build_electron.ps1 -TestBuild` 生成使用独立 AppId 的 `AnY-Setup-<版本>-test.exe`。运行 `python packaging/build_release.py --electron` 生成便携版、桌面 ZIP、浏览器 ZIP 和成员 ZIP，最后用 `python packaging/build_report.py --electron --validation <验证记录.json>` 记录各产物的大小、SHA-256 和签名状态。正式 CI 会对签名后的最终安装包实际安装、启动、覆盖安装和卸载。

安装器用独占写句柄探测 Electron、`resources\core\AnYCore.exe` 和旧版本的核心文件。检测到程序占用时，安装或卸载会中止。覆盖安装可以清理旧核心和运行库，运行时生成的 `data` 保留。Windows Electron 版目前通过应用下载并校验更新，安装步骤由用户启动。

## 2.8.7 Tauri 壳验收（2026-11-19）

正式 Release 构建、Rust 8 项单测及全量回归 481 项通过。使用独立 TEST_BUILD 安装从 2.8.5、2.8.6 升级，验证旧会话/消息保留、原生窗口启动和 WM_CLOSE、重装清理残留、运行中安装/卸载中止、正常卸载保留 data；生产更新辅助脚本的关窗、安装、重启和旧消息恢复也已实测通过。详见 [TAURI_MIGRATION.md](TAURI_MIGRATION.md)。

2.8.6 历史构建曾在临时目录验证升级与数据保留；2.8.7 的实际重验进一步修正了重命名锁检测，以下以新版本结果为准。官网部署由 `.github/workflows/pages.yml` 从 `website/` 发布到 GitHub Pages（构建时从对应 Release 下载附件）。

## 2.8.6 桌面核心目录化构建（2026-11-18）

- 安装版与桌面 ZIP 中的后台核心改为 PyInstaller `--onedir` 平铺布局（安装目录内为 `Cojam.exe` + `CojamCore.exe` + `_internal\` + `data\`）；便携单文件版 `Cojam-Portable-2.8.6.exe`、浏览器 ZIP `Cojam-2.8.6-win64.zip` 与成员连接端 `Cojam-Member-2.8.6.zip` 保持原有形态。
- 内嵌 39 项前端及预设资源逐字节校验一致、不含已删 `sw.js`；桌面 ZIP 含 1031 项 `_internal\` 文件且与 `dist/CojamCore/_internal` 逐项一致；成员包 56 项源码及预设通过校验且 ZIP 均不含个人会议或设备数据。
- 从真实 `2.8.5` 桌面包写入会话（`2026-11-18_2133_Pre-Upgrade_Meeting`、5 条消息）及 `sentinel.txt` / `devices.json` 后升级到 `2.8.6`：原有数据 SHA-256 保持一致，桌面窗口启动后可读取旧会话且 `WM_CLOSE` 正常退出；覆盖重装清除旧 `_internal` 残留文件；运行中 `CojamCore.exe` 触发安装中止且不破坏 `_internal` 或 `data`；静默卸载移除程序与 `_internal` 并保留全部 `data`。


## 2.8.0 本地构建（2026-11-13）

- 后台、桌面壳、安装包和便携 ZIP 均从最新源码重建，包含消息选择 / 复制 / 引用、联系人折叠入口、右上角会议工具和可用的详情 / 看板抽屉。
- EXE 内嵌 HTML、CSS、Agent 管理脚本与源码逐字节一致；桌面壳内包含 `text_select=True` 参数。隔离端口下的打包后台 API、界面和正常停止验证通过；ZIP 校验通过且未包含账户、设备、会议或密钥数据。
- 独立 AppId 的测试安装包在项目临时目录验证安装，安装后的两个 EXE 哈希与构建产物一致；隐藏启动的桌面窗口创建成功并响应正常。关闭测试窗口后桌面 / 后台正常退出；卸载后测试数据保留，独立卸载登记已移除。测试不覆盖当前用户正在使用的安装或数据目录。
- 产物位于 `dist/`，本轮仍为未签名构建；打包本身不会发布到官网或 GitHub Releases。
