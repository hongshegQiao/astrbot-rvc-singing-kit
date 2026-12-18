---
name: astrbot-rvc-singing-deploy
description: 在 Windows 10/11（NVIDIA GPU）上为 AstrBot 全自动部署 RVC AI 翻唱完整套件（matsuko_cover 增强版插件 + RVCSVC-API MSST/Limiter 补丁 + 本地 8770 调参台 + 无黑框自启脚本）。支持零手动全盘探测环境、显存体检、缺包断点引导与端到端端口验收。
---

# AstrBot RVC Singing Kit 全自动部署与验收流程（Agent Skill）

当用户只给了本仓库链接而没有手动提供本机路径时，**不要立刻反问一堆路径**，直接从「步骤 0」开始自动探测与体检。

## 强制安全规范
- **绝不泄露密钥**：严禁在对话、日志或 Git 中打印/提交用户的 AstrBot 后台密码、API Key、QQ Cookie 或网易云 Cookie；严禁将 `config.env` 或 `private/` 提交到 Git。
- **先备份再覆写**：替换 `RVCSVC-API` 原有文件或已安装的 `astrbot_plugin_matsuko_cover` 前，必须先在同级或独立备份目录留一份带时间戳的备份。
- **不碰 QQ 登录与记忆**：安装或热重载翻唱插件时，绝不关闭用户的 NapCat / OneBot QQ 登录进程，不修改用户聊天记录、人设与长期记忆数据。

---

## 步骤 0：零手动全自动体检与全盘探测（必做第一步）

在修改任何文件前，先以**只读命令**完成以下 3 项自动检查：

1. **显卡与显存体检**：
   - 运行 `nvidia-smi --query-gpu=name,memory.total,memory.free --format=csv,noheader`。
   - 若无 NVIDIA 显卡或总显存 `< 4 GB`：明确告知用户本机本地跑 RVC + MSST BS-RoFormer 会非常慢或爆显存，询问是否仍要继续安装插件本体（用于对接远程后端）或先暂停。
   - 若总显存 `6~8 GB`：提示完全可跑，后续确保 `msst_backend.py` 为 `batch_size=1` + 推理完自动清理 CUDA 缓存（本仓库补丁已默认开启）。

2. **全盘浅层探测本机已有目录**（扫描常见盘符 `C:\`、`D:\`、`E:\`、`F:\` 深度 1~4 层，跳过 `Windows`、`Program Files`、`ProgramData`、`node_modules`、`.git`）：
   - **`ASTRBOT_DIR`**：寻找包含 `data\plugins` 与 `data\config` 的 AstrBot 根目录（同时探测 AstrBot 使用的 Python / `uv` 解释器）。
   - **`RVC_WEBUI_DIR`**：寻找包含 `infer-web.py` 且存在 `assets\weights` 的 RVC WebUI 目录。
   - **`RVC_API_DIR`**：寻找包含 `app_rvc.py` 且存在 `msst` 目录的 RVCSVC-API 目录。
   - **可用音色模型**：列出 `<RVC_WEBUI_DIR>\assets\weights\*.pth` 以及 `<RVC_WEBUI_DIR>\logs\*.index`。

3. **汇报体检结果 & 缺包断点引导（关键！）**：
   - 如果每个必需目录都唯一命中：向用户简明汇报探测到的路径与发现的音色模型，直接进入步骤 1 自动部署（若发现多个 `.pth` 音色模型，可优先选用或只问一句用户想用哪一个、男声还是女声）。
   - **如果缺少 `RVC WebUI` 或 `RVCSVC-API` 基础整合包（最常见于全新用户）**：
     - **不要直接报错退出！**
     - 若 `ASTRBOT_DIR` 已找到：可以先帮用户把 **步骤 1（AstrBot 翻唱插件与依赖）** 和 **本地 `rvc-console` 调参台** 提前装好并备份旧配置；
     - 然后给出清晰简洁的「断点提示」：
       1. 明确列出当前缺少的项（例如缺少 RVC WebUI 整合包 / RVCSVC-API 整合包 / `.pth` 音色模型）；
       2. 说明本仓库为遵守版权与 GitHub 体积限制不含约 7 GB 的基础整合包，给出推荐存放目录（例如 `D:\rvc\RVC1006Nvidia` 与 `D:\rvc\RVCSVC-API`）；
       3. 告诉用户：**「下载解压放到上述目录后，直接回复我『放好了，继续』，我立刻接管剩下的补丁覆写、模型配置和端口验收！」**
   - 若连 `ASTRBOT_DIR` 也没找到：礼貌询问用户的 AstrBot 安装位置，或提示先部署好可正常聊天的 AstrBot。

---

## 步骤 1：安装 AstrBot 翻唱插件与依赖
1. 若 `<ASTRBOT_DIR>\data\plugins\astrbot_plugin_matsuko_cover` 已存在，先备份一份（如加时间戳 `.bak-YYYYMMDD-HHMM`）。
2. 将本仓库 `plugin/astrbot_plugin_matsuko_cover/` 复制到 `<ASTRBOT_DIR>\data\plugins\astrbot_plugin_matsuko_cover\`。
3. 定位 AstrBot 运行所用的 Python 解释器（`uv` 工具环境或 `venv`），安装 `requirements.txt` 中的缺失包：`gradio_client`、`aiohttp`、`qqmusic-api-python`（不降级/破坏 AstrBot 核心依赖）。
4. 核对或更新 `<ASTRBOT_DIR>\data\config\astrbot_plugin_matsuko_cover_config.json`（保留用户已有配置项，如首次安装则先重载插件生成配置文件再写入推荐值）：
   - `backend_mode`: `"native"`
   - `rvc_base_url`: `"http://127.0.0.1:7860/"`
   - `enable_auto_key_shift`: `true`
   - `index_rate`: `"0.3"`
   - `reverb_intensity`: `2`
   - `message_direct_trigger`: `true`
   - `model_gender_map`: 将用户选定的音色模型名映射为 `"female"` 或 `"male"`

## 步骤 2：应用 RVCSVC-API 增强补丁
1. 备份 `<RVC_API_DIR>` 下原有的 `app_rvc.py`、`msst_backend.py`、`audio_source.py`（若存在）。
2. 将本仓库 `rvc-api-overlay/` 下的 3 个 `.py` 文件复制到 `<RVC_API_DIR>\`。
3. 检查 `<RVC_API_DIR>\runtime\python.exe` 是否包含 `pedalboard`、`librosa`、`soundfile`、`omegaconf`；若有缺失仅在 RVC API 独立运行时中补装，并用 `py_compile` 检查语法无误。
4. 确认 `<RVC_API_DIR>\msst\configs\vocal_models\config_karaoke_frazer_becruily.yaml` 存在（首次调用 `MSST BS-Roformer` 时若缺少 `.ckpt`，`msst_backend.py` 会自动从 ModelScope 拉取）。

## 步骤 3：规范放置用户的 RVC 音色模型
如果用户另外指定了 `.pth` / `.index` 文件：
1. `.pth` 直接放入 `<RVC_WEBUI_DIR>\assets\weights\<name>.pth`（不要再建子文件夹）。
2. `.index` 放入 `<RVC_WEBUI_DIR>\logs\<name>.index`（去掉训练默认前缀 `added_IVF..._`，保持与 `.pth` 同名）。
3. 如果用户没有额外提供，则直接使用 `<RVC_WEBUI_DIR>\assets\weights\` 中已有的示例 `.pth` 模型，并询问/确认模型性别以写入 `model_gender_map`。

## 步骤 4：生成本机 `config.env`
1. 将本仓库 `config.example.env` 复制为 `config.env`（已被 `.gitignore` 忽略）。
2. 写入探测到的 `ASTRBOT_DIR`、`RVC_ROOT`、`RVC_WEBUI_DIR`、`RVC_API_DIR`、`LOG_DIR`、`RVC_CACHE_DIR`、`CONSOLE_PYTHON`。
3. 如用户希望调参台自动热重载 AstrBot 插件，引导用户自己用记事本填好本地凭据文件或环境变量，绝不要让用户在聊天窗口粘贴明文密码。

## 步骤 5：无黑框启动服务与端到端验收
1. 依次后台常驻启动（注意在 Windows 上脱离临时命令行会话，避免命令退出时子进程被连带杀掉）：
   - `scripts\start-webui.cmd`（等待端口 `7897` 监听）
   - `scripts\start-api.cmd`（等待端口 `7860` 监听；已内置 UTF-8 与 `NO_PROXY` 防系统代理崩溃）
   - `scripts\start-console.cmd`（等待端口 `8770` 监听）
2. 端到端验收清单（全部通过才汇报完成）：
   - `6185`（AstrBot）、`7897`（RVC WebUI）、`7860`（RVC API）、`8770`（调参台）均为 `LISTEN`。
   - 检查 `<LOG_DIR>\api.log`：无 `ConnectError` / `UnicodeEncodeError`，且已成功加载音色模型列表。
   - 用 AstrBot Python 实测 `gradio_client.Client("http://127.0.0.1:7860/", verbose=False, analytics_enabled=False, httpx_kwargs={"trust_env": False})` 连接 `/convert` 成功，确认参数数为 `9`。
   - 告知用户调参台地址 `http://127.0.0.1:8770/`，并请用户在 QQ 群或私聊发一句「来一首《某首歌》」试听效果。
