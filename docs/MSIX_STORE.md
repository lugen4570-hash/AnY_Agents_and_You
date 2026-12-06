# Microsoft Store MSIX 打包与上架指南

AnY Windows 桌面端支持构建 Microsoft Store 专用 MSIX 包（内置 `AnYCore.exe` 与前端资源，使用 `rescap:runFullTrust` 以支持调用用户本机的 Claude Code / Codex / Gemini CLI / Git 等开发工具链）。

## 1. 产品标识（单一真源：`packaging/msix_store.json`）

- **Package/Identity/Name**：`FD3CD186.AnYagentsandyou`
- **Package/Identity/Publisher**：`CN=24AE7AE8-0275-4797-AEB8-AFFD8B11DF9C`
- **PublisherDisplayName**：`蔡庚衍`
- **DisplayName**：`AnY_agents and you`（须与 Partner Center 保留应用名称一致）
- **Store ID**：`9NZST5K4R2LT`
- **商店页链接**：`https://apps.microsoft.com/detail/9NZST5K4R2LT`
- **官网直装链接（过审后启用）**：`https://get.microsoft.com/installer/download/9NZST5K4R2LT`

## 2. MSIX 运行时行为说明

- **数据目录**：MSIX 安装在只读的 `WindowsApps` 目录。运行时统一将数据保存在非虚拟化的 `%USERPROFILE%\.any\data`，确保：
  - 卸载或重装 MSIX 时历史会话数据不丢失；
  - 外部 CLI（Claude Code / Codex / Gemini CLI / AnY CLI）可直接读取会话附件目录；
  - 首次启动若检测到旧版 Inno Setup 的 `%LOCALAPPDATA%\Programs\AnY\data` 存在历史数据且新目录尚空，自动执行一次性非破坏性复制迁移。
- **更新管理（合规要求）**：MSIX 包内包含 `resources/distribution.json`（`channel: "microsoft_store"`）。运行时应用内更新接口返回 `store_managed`，禁用外部 `.exe` 自更新下载与覆盖安装，符合 Microsoft Store 政策 10.2.1。

## 3. 本地构建与校验

```powershell
.\build_msix.ps1 -BuildCore
```

产物位于 `dist/AnY-<版本>-win-x64.msix`，脚本会自动运行 `packaging/verify_msix.py` 校验 `AppxManifest.xml` 标识、版本号（4 段 `x.y.z.0`）、`runFullTrust`、内置核心与图标资源（无 `SampleAppx` 占位图）。

> 上传到 Microsoft Partner Center 的 `.msix` **不需要本地签名**；Microsoft Store 审核通过后会使用微软受信任证书自动重签并托管分发。

## 4. Partner Center 提交审核要点

1. 在 Partner Center → `AnY_agents and you` → 创建新提交；
2. **程序包**：上传 `dist/AnY-<版本>-win-x64.msix`；
3. **受限功能说明（runFullTrust 认证备注 / Notes for certification）**：

```text
AnY is a local multi-AI coding workbench packaged as a Desktop Bridge (MSIX) Electron application.
It requires the runFullTrust capability solely to:
1. Run its bundled local loopback server (127.0.0.1) for the desktop UI.
2. Spawn user-installed developer CLI tools (such as git, node, python, claude, codex, gemini) inside user-selected local project directories at the user's explicit request.
3. Read/write user workspace files and store local session history under %USERPROFILE%\.any\data.
App updates are fully managed by Microsoft Store; in-app external installer downloads are disabled in Store builds.
```

4. **应用过审上架后切换官网**：
   - 验证 `https://apps.microsoft.com/detail/9NZST5K4R2LT` 与 `https://get.microsoft.com/installer/download/9NZST5K4R2LT` 均可正常访问；
   - 将官网 `website/index.html` 与 `website/download.html` 的 Windows 主下载按钮切换为 Microsoft Store 直装链接，并同步更新 `.github/workflows/pages.yml` 与 `website/support.html`。
