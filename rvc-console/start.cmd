@echo off
chcp 65001 >nul
setlocal
title AstrBot RVC Console (do not close)
set "REPO_ROOT=%~dp0.."
if exist "%REPO_ROOT%\config.env" (
  for /f "usebackq eol=# tokens=1,* delims==" %%A in ("%REPO_ROOT%\config.env") do (
    if not "%%~A"=="" set "%%~A=%%~B"
  )
)
if "%CONSOLE_PYTHON%"=="" set "CONSOLE_PYTHON=python"
cd /d "%~dp0"
"%CONSOLE_PYTHON%" server.py
if errorlevel 1 python server.py
pause
