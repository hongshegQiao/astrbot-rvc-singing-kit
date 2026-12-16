@echo off
REM RVC API gateway on 7860. Launched hidden by run-hidden.vbs.
setlocal
chcp 65001 >nul
set PYTHONUTF8=1
set PYTHONIOENCODING=utf-8
set "REPO_ROOT=%~dp0.."
if exist "%REPO_ROOT%\config.env" (
  for /f "usebackq eol=# tokens=1,* delims==" %%A in ("%REPO_ROOT%\config.env") do (
    if not "%%~A"=="" set "%%~A=%%~B"
  )
)
if "%RVC_ROOT%"=="" set "RVC_ROOT=D:\rvc"
if "%RVC_API_DIR%"=="" set "RVC_API_DIR=%RVC_ROOT%\RVCSVC-API"
if "%LOG_DIR%"=="" set "LOG_DIR=%RVC_ROOT%\logs"
REM Bypass Windows system proxy so Gradio localhost startup check and RVC 7897 never fail at boot
set "HTTP_PROXY="
set "HTTPS_PROXY="
set "ALL_PROXY="
set "http_proxy="
set "https_proxy="
set "all_proxy="
set "NO_PROXY=127.0.0.1,localhost,0.0.0.0,::1"
set "no_proxy=127.0.0.1,localhost,0.0.0.0,::1"
set "LOG=%LOG_DIR%\api.log"
if not exist "%LOG_DIR%" md "%LOG_DIR%"
cd /d "%RVC_API_DIR%"
echo. >> "%LOG%"
echo ===== API start %date% %time% ===== >> "%LOG%"
"%RVC_API_DIR%\runtime\python.exe" -u app_rvc.py >> "%LOG%" 2>&1
echo ===== API exited code=%errorlevel% %date% %time% ===== >> "%LOG%"
