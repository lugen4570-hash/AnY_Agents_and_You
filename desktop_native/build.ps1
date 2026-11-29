[CmdletBinding()]
param()

$ErrorActionPreference = 'Stop'
$framework = Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319'
$compiler = Join-Path $framework 'csc.exe'
if (-not (Test-Path -LiteralPath $compiler -PathType Leaf)) {
    throw 'Windows 原生样机需要 64 位 .NET Framework 4.8 及其 C# 编译器。'
}

$outputDir = Join-Path (Split-Path $PSScriptRoot -Parent) 'dist\native-preview'
New-Item -ItemType Directory -Force -Path $outputDir | Out-Null
$output = Join-Path $outputDir 'AnY-Native-Preview.exe'
$references = @(
    'System.Net.Http.dll'
    'System.Web.Extensions.dll'
    'System.Xaml.dll'
    'WPF\WindowsBase.dll'
    'WPF\PresentationCore.dll'
    'WPF\PresentationFramework.dll'
) | ForEach-Object { "/reference:$(Join-Path $framework $_)" }

$sources = 'LocalCore.cs', 'CoreLaunch.cs', 'NativeStyle.cs', 'WorkspaceView.cs', 'PreviewWindow.cs' |
    ForEach-Object { Join-Path $PSScriptRoot $_ }
$projectDir = Split-Path $PSScriptRoot -Parent
$logo = Join-Path $projectDir 'static\icon-192.png'
$icon = Join-Path $projectDir 'roundtable.ico'
& $compiler /nologo /target:winexe /platform:x64 /optimize+ /codepage:65001 `
    "/out:$output" "/resource:$logo,AnY.Logo" "/win32icon:$icon" @references @sources
if ($LASTEXITCODE -ne 0) { throw "原生样机构建失败（$LASTEXITCODE）。" }
Get-Item -LiteralPath $output
