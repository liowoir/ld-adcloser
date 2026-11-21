@echo off
rem 停止雷電廣告自動關閉
if not exist "%~dp0ldadcloser.lock" (
  echo 沒有在執行。
  exit /b 0
)
for /f "usebackq delims=" %%p in ("%~dp0ldadcloser.lock") do taskkill /PID %%p /F
del "%~dp0ldadcloser.lock" 2>nul
