param([switch]$BuildCore, [ValidateSet('x64', 'arm64')][string]$Arch = 'x64')
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot

$version = (python -c 'from bridge.version import VERSION; print(VERSION)').Trim()
if ($LASTEXITCODE -ne 0 -or $version -notmatch '^\d+\.\d+\.\d+$') { throw '无法读取 AnY 版本。' }

if ($BuildCore -or -not (Test-Path -LiteralPath 'dist/AnYCore/AnYCore.exe')) {
    & .\build_exe.ps1
    if ($LASTEXITCODE -ne 0) { throw 'Windows 核心构建失败。' }
}

python packaging/make_msix_assets.py
if ($LASTEXITCODE -ne 0) { throw 'MSIX 图标资源生成失败。' }

if (-not (Test-Path -LiteralPath 'desktop_electron/node_modules')) {
    npm.cmd --prefix desktop_electron ci
    if ($LASTEXITCODE -ne 0) { throw 'Electron 依赖安装失败。' }
}

# Build unsigned Microsoft Store MSIX package (Microsoft Store signs upon certification).
$env:CSC_IDENTITY_AUTO_DISCOVERY = 'false'
npm.cmd --prefix desktop_electron run dist:win -- $Arch --release-layout --msix
if ($LASTEXITCODE -ne 0) { throw 'MSIX 构建失败。' }

$built = "desktop_electron/dist/AnY-$version-win-$Arch.msix"
if (-not (Test-Path -LiteralPath $built)) { throw "未找到 MSIX 产物：$built" }

New-Item -ItemType Directory -Force -Path 'dist' | Out-Null
$dest = "dist/AnY-$version-win-$Arch.msix"
Copy-Item -LiteralPath $built -Destination $dest -Force

python packaging/verify_msix.py $dest $Arch
if ($LASTEXITCODE -ne 0) { throw 'MSIX 清单与内容校验失败。' }

Write-Host "Microsoft Store MSIX 已生成并校验通过：$dest" -ForegroundColor Green
