param([switch]$RequireSignature, [switch]$TestBuild)
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot

if ($RequireSignature) { $env:ANY_REQUIRE_SIGNATURE = '1' }
$version = (python -c 'from bridge.version import VERSION; print(VERSION)').Trim()
if ($LASTEXITCODE -ne 0 -or $version -notmatch '^\d+\.\d+\.\d+$') { throw '无法读取 AnY 版本。' }

npm.cmd --prefix desktop_electron ci
if ($LASTEXITCODE -ne 0) { throw 'Electron 依赖安装失败。' }
npm.cmd --prefix desktop_electron run dist:win -- x64 --dir --release-layout
if ($LASTEXITCODE -ne 0) { throw 'Electron 打包失败。' }

$packed = 'desktop_electron/dist/win-unpacked'
& .\sign_exe.ps1 -ExePath "$packed/resources/core/AnYCore.exe"
if ($LASTEXITCODE -ne 0) { throw 'AnYCore 签名失败。' }
& .\sign_exe.ps1 -ExePath "$packed/AnY.exe"
if ($LASTEXITCODE -ne 0) { throw 'AnY 签名失败。' }

$iscc = (Get-Command ISCC.exe -ErrorAction SilentlyContinue).Source
if (!$iscc) {
    $iscc = @("$env:LOCALAPPDATA/Programs/Inno/ISCC.exe", "${env:ProgramFiles(x86)}/Inno Setup 6/ISCC.exe") |
        Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
}
if (!$iscc) { throw '没有找到 Inno Setup 6。' }
$defines = @('/DELECTRON_DESKTOP', "/DMyAppVersion=$version")
if ($TestBuild) { $defines += '/DTEST_BUILD' }
& $iscc /Q @defines packaging/any-desktop.iss
if ($LASTEXITCODE -ne 0) { throw 'Inno Setup 安装包构建失败。' }
$suffix = if ($TestBuild) { '-test' } else { '' }
& .\sign_exe.ps1 -ExePath "dist/AnY-Setup-$version$suffix.exe"
if ($LASTEXITCODE -ne 0) { throw '安装包签名失败。' }
