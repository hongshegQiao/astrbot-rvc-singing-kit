# Windows 后台无黑框启动脚本说明

本目录用于让 RVC WebUI（`7897`）、RVC API（`7860`）与本地 RVC 调参台（`8770`）在 Windows 上**无黑框、无任务栏占位**地后台运行，并自动写入日志。

## 文件说明

| 脚本 | 作用 |
| --- | --- |
| `start-webui.cmd` | 启动 RVC WebUI（`7897`，加 `--noautoopen` 不自动弹浏览器，自动绕过本地系统代理） |
| `start-api.cmd` | 启动 RVCSVC-API（`7860`，启用 UTF-8 编码并绕过本地系统代理，防开机报 `WinError 10061`） |
| `start-console.cmd` | 启动本地 RVC 调参台（`8770`） |
| `run-hidden.vbs` | 隐藏窗口包装器，避免启动 `.cmd` 时在桌面弹出黑色命令行窗口 |
| `hide-console.py` | 如果之前用普通命令行打开了这 3 个窗口，运行本脚本可原地隐藏而不杀进程（`--show` 可恢复显示） |

## 快速用法

1. 先在仓库根目录将 `config.example.env` 复制为 `config.env`，填好你的实际目录。
2. 隐藏启动三个服务（建议先起 `7897`，等约 20 秒后再起 `7860`）：
   ```bat
   wscript //B "scripts\run-hidden.vbs" "%CD%\scripts\start-webui.cmd"
   timeout /t 20 /nobreak >nul
   wscript //B "scripts\run-hidden.vbs" "%CD%\scripts\start-api.cmd"
   wscript //B "scripts\run-hidden.vbs" "%CD%\scripts\start-console.cmd"
   ```
3. 日志默认输出到 `config.env` 中配置的 `LOG_DIR`（`webui.log`、`api.log`、`console.log`）。
