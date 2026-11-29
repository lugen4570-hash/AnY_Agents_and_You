@echo off
if exist "%~dp0AnYCore.exe" (
  "%~dp0AnYCore.exe" member-ui
) else if exist "%~dp0resources\core\AnYCore.exe" (
  setlocal
  if not defined ROUNDTABLE_LOG_DIR set "ROUNDTABLE_LOG_DIR=%~dp0data"
  "%~dp0resources\core\AnYCore.exe" member-ui
) else (
  "%~dp0AnY.exe" member-ui
)
if errorlevel 1 pause
