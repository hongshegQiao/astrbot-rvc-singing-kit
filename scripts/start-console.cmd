@echo off
REM RVC tuning console on 8770 (or RVC_CONSOLE_PORT). Launched hidden by run-hidden.vbs.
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
if "%LOG_DIR%"=="" set "LOG_DIR=%RVC_ROOT%\logs"
if "%CONSOLE_PYTHON%"=="" set "CONSOLE_PYTHON=python"
set "LOG=%LOG_DIR%\console.log"
if not exist "%LOG_DIR%" md "%LOG_DIR%"
cd /d "%REPO_ROOT%\rvc-console"
echo. >> "%LOG%"
echo ===== Console start %date% %time% ===== >> "%LOG%"
"%CONSOLE_PYTHON%" -u server.py >> "%LOG%" 2>&1
echo ===== Console exited code=%errorlevel% %date% %time% ===== >> "%LOG%"
