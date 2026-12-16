@echo off
REM RVC WebUI on 7897. Launched hidden by run-hidden.vbs (no window, no taskbar button).
REM --noautoopen stops gradio from opening a browser tab on boot.
setlocal
set "REPO_ROOT=%~dp0.."
if exist "%REPO_ROOT%\config.env" (
  for /f "usebackq eol=# tokens=1,* delims==" %%A in ("%REPO_ROOT%\config.env") do (
    if not "%%~A"=="" set "%%~A=%%~B"
  )
)
if "%RVC_ROOT%"=="" set "RVC_ROOT=D:\rvc"
if "%RVC_WEBUI_DIR%"=="" set "RVC_WEBUI_DIR=%RVC_ROOT%\RVC1006Nvidia"
if "%LOG_DIR%"=="" set "LOG_DIR=%RVC_ROOT%\logs"
set "HTTP_PROXY="
set "HTTPS_PROXY="
set "ALL_PROXY="
set "http_proxy="
set "https_proxy="
set "all_proxy="
set "NO_PROXY=127.0.0.1,localhost,0.0.0.0,::1"
set "no_proxy=127.0.0.1,localhost,0.0.0.0,::1"
set "LOG=%LOG_DIR%\webui.log"
if not exist "%LOG_DIR%" md "%LOG_DIR%"
cd /d "%RVC_WEBUI_DIR%"
echo. >> "%LOG%"
echo ===== WebUI start %date% %time% ===== >> "%LOG%"
"%RVC_WEBUI_DIR%\runtime\python.exe" -u infer-web.py --pycmd runtime\python.exe --port 7897 --noautoopen >> "%LOG%" 2>&1
echo ===== WebUI exited code=%errorlevel% %date% %time% ===== >> "%LOG%"
