@echo off
rem 背景啟動雷電廣告自動關閉（單一實例，重複執行不會開第二個）
setlocal
set PYW=
for /f "delims=" %%i in ('where pythonw 2^>nul') do if not defined PYW set PYW=%%i
if not defined PYW if exist "%LOCALAPPDATA%\Programs\Python\Python312\pythonw.exe" set PYW=%LOCALAPPDATA%\Programs\Python\Python312\pythonw.exe
if not defined PYW (
  echo 找不到 pythonw.exe，請確認 Python 已安裝。
  pause
  exit /b 1
)
start "" "%PYW%" "%~dp0ldadcloser.py"
