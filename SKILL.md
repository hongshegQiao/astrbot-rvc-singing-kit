---
name: astrbot-rvc-singing-deploy
description: 在 Windows 10/11（NVIDIA GPU）上为 AstrBot 部署 RVC AI 翻唱完整套件（matsuko_cover 增强版插件 + RVCSVC-API MSST/Limiter 补丁 + 本地 8770 调参台 + 无黑框自启脚本）。当用户要求部署、迁移、升级或排查本仓库的 AstrBot AI 翻唱插件时使用。
---

# AstrBot RVC Singing Kit 部署与验收流程（Agent Skill）

## 适用环境与前提检查
在改动任何文件前，先向用户确认或探测以下目录与硬件：
1. `ASTRBOT_DIR`：AstrBot 根目录（其下应存在 `data/plugins` 与 `data/config`）。
2. `RVC_WEBUI_DIR`：RVC WebUI 整合包目录（其下应存在 `infer-web.py`、`runtime/python.exe`、`assets/weights`）。
3. `RVC_API_DIR`：RVCSVC-API 目录（其下应存在 `app_rvc.py`、`runtime/python.exe`、`msst/`）。
4. `nvidia-smi`：确认 NVIDIA GPU 与可用显存（建议总显存 ≥ 6~8 GB）。

## 强制安全规范
- **绝不泄露密钥**：严禁在对话或日志中打印用户的 AstrBot 密码、API Key、QQ Cookie 或网易云 Cookie；严禁将 `config.env` 或 `private/` 提交到 Git。
- **先备份再覆写**：替换 `RVCSVC-API` 原有文件或已安装插件前，先在同级创建带时间戳的备份副本。
- **不碰 QQ 登录**：升级或重载翻唱插件时，不要关闭用户的 NapCat / OneBot QQ 登录进程。

## 标准部署步骤

### 步骤 1：安装 AstrBot 插件与依赖
1. 将本仓库 `plugin/astrbot_plugin_matsuko_cover/` 复制到 `<ASTRBOT_DIR>/data/plugins/astrbot_plugin_matsuko_cover/`。
2. 定位 AstrBot 所用的 Python 解释器（例如 `uv` 工具环境或 `venv`），安装 `requirements.txt`：
   - `gradio_client`、`aiohttp`、`qqmusic-api-python`
3. 核对插件配置文件 `<ASTRBOT_DIR>/data/config/astrbot_plugin_matsuko_cover_config.json`（若为首次安装，先重载/重启 AstrBot 生成默认配置，再更新）：
   - `backend_mode`: `"native"`
   - `rvc_base_url`: `"http://127.0.0.1:7860/"`
   - `enable_auto_key_shift`: `true`
   - `index_rate`: `"0.3"`
   - `reverb_intensity`: `2`
   - `message_direct_trigger`: `true`
   - `model_gender_map`: 按用户音色模型名称映射 `"female"` 或 `"male"`

### 步骤 2：应用 RVCSVC-API 增强补丁
1. 备份 `<RVC_API_DIR>` 下原有的 `app_rvc.py`、`msst_backend.py`、`audio_source.py`（若存在）。
2. 将本仓库 `rvc-api-overlay/` 下的 3 个文件复制到 `<RVC_API_DIR>/`。
3. 检查 `<RVC_API_DIR>/runtime/python.exe` 是否包含 `pedalboard`、`librosa`、`soundfile`、`omegaconf`；缺失则仅在 RVC API 独立运行时中安装，并运行 `py_compile` 验证语法。
4. 确认 `<RVC_API_DIR>/msst/configs/vocal_models/config_karaoke_frazer_becruily.yaml` 存在（首次调用 `MSST BS-Roformer` 时若缺少 `.ckpt` 会自动从 ModelScope 下载）。

### 步骤 3：规范放置用户的 RVC 音色模型
如果用户提供了 `.pth` 和 `.index` 文件：
1. `.pth` 直接放入 `<RVC_WEBUI_DIR>/assets/weights/<name>.pth`（不要再建子目录）。
2. `.index` 放入 `<RVC_WEBUI_DIR>/logs/<name>.index`（去掉训练生成的 `added_IVF..._` 前缀，保持与 `.pth` 同名）。

### 步骤 4：生成本机 `config.env`
1. 将本仓库 `config.example.env` 复制为 `config.env`（已加入 `.gitignore`）。
2. 填入本机实际的 `ASTRBOT_DIR`、`RVC_ROOT`、`RVC_WEBUI_DIR`、`RVC_API_DIR`、`LOG_DIR`、`RVC_CACHE_DIR`、`CONSOLE_PYTHON`。
3. 如用户希望调参台自动热重载 AstrBot 插件，引导用户自己用记事本在本地填入后台凭据路径，不要让用户在聊天中发送明文密码。

### 步骤 5：启动服务与端到端验收
1. 依次后台拉起：
   - `scripts/start-webui.cmd`（等待端口 `7897` LISTEN）
   - `scripts/start-api.cmd`（等待端口 `7860` LISTEN；已内置 UTF-8 与 `NO_PROXY` 防 Windows 系统代理冲突）
   - `scripts/start-console.cmd`（等待端口 `8770` LISTEN）
2. 验收清单（全部通过才算完成）：
   - `6185`（AstrBot）、`7897`（RVC WebUI）、`7860`（RVC API）、`8770`（调参台）均为 `LISTEN`。
   - 检查 `<LOG_DIR>/api.log`：无 `ConnectError` / `UnicodeEncodeError`，且已列出用户的 `.pth` 模型。
   - 使用 AstrBot Python 的 `gradio_client.Client("http://127.0.0.1:7860/", httpx_kwargs={"trust_env": False})` 连接 `/convert` 成功且参数数为 `9`。
   - 提醒用户在 QQ 群或私聊发一句「来一首《某首歌》」做真实听感测试。
