@echo off
setlocal
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0install-streamline.ps1"
if errorlevel 1 (
  echo.
  echo StreamMedia setup did not complete. Read the error above and try again.
  pause
)
