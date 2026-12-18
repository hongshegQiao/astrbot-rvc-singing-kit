# AstrBot RVC Singing Kit（QQ 机器人 AI 翻唱完整整合套件）

> 基于开源插件 [Matsuko / matsuko_cover](https://github.com/sdfsfsk/matsuko_cover)（**GNU AGPL-3.0**）二次优化，并配套 **RVC 后端音质/稳定补丁**、**本地 Web 调参台**、**Windows 无黑框自启脚本** 与 **AI Agent 自动部署手册**。
>
> **🤖 作者特别说明**：在原版开源插件之上，本整合包中的**所有二次修改、后端补丁、调参台、启动脚本与文档均完全由 AI 生成编写，本人完全不会写代码**。如果你在部署或使用中遇到不会操作的问题，或者觉得哪里用起来不顺手，非常推荐直接把本仓库交给你的 AI 助手（Antigravity / Claude Code / Cursor / Codex / Trae 等）帮你排查、部署或按你的习惯直接修改！

---

## ✨ 相比原版的增强与修复

1. **人声分离升级（减少漏原唱 / 吞人声）**
   - `RVCSVC-API` 默认分离模型从旧版 `VR-HP5` 切为 **`MSST BS-RoFormer Karaoke`**（主唱优先分离，自动把和声留在伴奏里，更适合 RVC 单音 F0 提取）。
   - 为 6~8 GB 显存显卡（如 RTX 4060 Laptop）优化 `batch_size=1` 并自动 `torch.cuda.empty_cache()`，降低显存溢出风险。
2. **混音链路重写（消除削波爆音与单声道塌陷）**
   - 用浮点域有效响度对齐（Active RMS）+ `-1.0 dBFS` `pedalboard.Limiter` 限幅替换原有容易硬削波的混音逻辑，支持人声/伴奏独立音量微调，升降调伴奏保持立体声。
   - 开放 `index_rate`（推荐 `0.25~0.35`）与 `reverb_intensity`（推荐 `1.5~2.5`）参数直传，大幅减轻小素材模型的金属音与怪腔。
3. **群聊点歌体验优化**
   - 改进网易云选歌打分：保留热度权重、归一化歌名，大幅降权纯音乐/钢琴/伴奏/DJ/Live/翻唱/超短片段。
   - 支持**消息级直接点歌**（绕开群聊概率过滤）、**同歌结果缓存秒发**、**自定义发送片段长度**（如 120 秒）与**男女声自动升降调**（如男声原曲转女声模型自动 `+12` 半音，伴奏保持原调）。
4. **Windows 稳定性修复**
   - 修复 Windows 开启系统代理（如 `127.0.0.1:7890`）但开机启动顺序晚于 RVC API 时，Gradio 启动自检触发 `WinError 10061` 直接退出的问题；插件连本机 `127.0.0.1` 同样强制直连不走代理。
   - 修复无头控制台 GBK 编码打印 Emoji 导致 `UnicodeEncodeError` 崩溃的问题。
5. **配套原创工具**
   - **`rvc-console/`**：本地网页调参台（`http://127.0.0.1:8770/`），可视化查看端口、GPU 显存、缓存占用并一键保存重载插件，带 7 天过期临时语音自动清理。
   - **`scripts/`**：Windows 无黑框后台自启脚本（读取 `config.env`，不再弹出黑框窗口）。

---

## 🧭 整体架构

```mermaid
flowchart LR
    QQ["QQ / OneBot (NapCat)"] --> AstrBot["AstrBot (:6185)"]
    AstrBot --> Plugin["matsuko_cover 插件"]
    Plugin -->|"HTTP 直连 (trust_env=False)"| API["RVCSVC-API 网关 (:7860)"]
    API -->|"MSST BS-RoFormer 分离"| API
    API -->|"RVC 变声推理"| WebUI["RVC WebUI (:7897)"]
    Console["本地 RVC 调参台 (:8770)"] -.->|"读写配置 & 热重载"| AstrBot
```

---

## 📦 目录结构

| 目录 / 文件 | 说明 |
| --- | --- |
| `plugin/astrbot_plugin_matsuko_cover/` | 增强版 AstrBot 翻唱插件本体（含原版 AGPL-3.0 `LICENSE` 与测试） |
| `rvc-api-overlay/` | `RVCSVC-API` 后端增强补丁（`app_rvc.py`、`msst_backend.py`、`audio_source.py`） |
| `rvc-console/` | 本地 RVC 调参台 Web UI（`server.py`、`index.html`、`cleanup_voice.py`） |
| `scripts/` | Windows 隐藏窗口后台启动脚本（读取 `config.env`） |
| `config.example.env` | 本机目录与端口配置模板（复制为 `config.env` 使用，**切勿提交密码**） |
| `AI_DEPLOY_GUIDE.md` | ⭐ **给新手看的「用 AI 自动部署」保姆级指南与一键提示词** |
| `SKILL.md` | ⭐ **AI Agent 标准 Skill 文件**（支持 Skill 的 AI 工具可直接读取执行） |

> **说明**：出于体积限制（GitHub 单文件 100 MB 上限）与开源/版权合规要求，本仓库**不包含**数 GB 的 Python 整合包运行时、RVC 预训练底模、个人音色模型（`.pth` / `.index`）或任何音频/Cookie/密钥。

---

## 🤖 方式一：用 AI 自动部署（强烈推荐新手，免填路径）

如果你正在使用支持读写本地文件和运行终端的 AI 编程助手（例如 **Antigravity、Claude Code、Cursor、Codex CLI、Trae** 等），**直接整段复制下面这段话发给 AI 即可**（不用自己改路径）：

```text
请帮我在当前 Windows 电脑上自动部署这个 AstrBot AI 翻唱完整整合包：
https://github.com/hongshegQiao/astrbot-rvc-singing-kit

请先克隆或读取仓库里的 README.md 和 SKILL.md，严格按 SKILL.md 执行：先做显卡显存体检并自动全盘探测我的 AstrBot、RVC WebUI、RVCSVC-API 目录与已有音色模型；修改前先备份，不动 QQ 登录与聊天记忆，不暴露任何密钥 Cookie；环境齐全则自动装完并验收 6185 / 7897 / 7860 / 8770 端口，若缺基础整合包请明确告诉我缺什么、放哪里，等我放好你再继续。
```

更多进阶提示词（更换音色、调优音质、一键排错）见 [AI_DEPLOY_GUIDE.md](./AI_DEPLOY_GUIDE.md)，完整自动化步骤见 [SKILL.md](./SKILL.md)。

---

## 🛠️ 方式二：手动部署简明步骤（Windows + NVIDIA GPU）

### 1. 环境准备
- Windows 10 / 11 + NVIDIA 显卡（推荐 8 GB 显存及以上）
- 已部署可正常使用的 [AstrBot](https://github.com/AstrBotDevs/AstrBot)（如搭配 NapCatQQ）
- 已下载解压的 **RVC WebUI**（监听 `7897`）与 **RVCSVC-API**（监听 `7860`）
- 准备好至少 1 个自己的 RVC 音色模型：
  - `.pth` 放入 `<RVC_WEBUI_DIR>\assets\weights\`
  - 同名 `.index` 放入 `<RVC_WEBUI_DIR>\logs\`（去掉前缀如 `added_IVF..._`，保持与 `.pth` 同名）

### 2. 安装 AstrBot 插件
将 `plugin/astrbot_plugin_matsuko_cover` 复制到你的 `<ASTRBOT_DIR>\data\plugins\astrbot_plugin_matsuko_cover`，在 AstrBot 的 Python 环境中安装依赖：
```powershell
pip install -r plugin/astrbot_plugin_matsuko_cover/requirements.txt
```
重启 AstrBot 后，在 WebUI 插件配置中设置：
- `backend_mode`: `native`
- `rvc_base_url`: `http://127.0.0.1:7860/`
- `enable_auto_key_shift`: `true`（并在 `model_gender_map` 中标明你的音色模型性别，例如 `female` / `male`）
- `index_rate`: `"0.3"`（素材较少时推荐 `0.2~0.35`）
- `reverb_intensity`: `2`

### 3. 覆盖 RVC API 增强补丁
详见 [rvc-api-overlay/README.md](./rvc-api-overlay/README.md)：
1. 先备份原 `<RVC_API_DIR>` 下的 `app_rvc.py`、`msst_backend.py`、`audio_source.py`。
2. 将 `rvc-api-overlay/` 里的 3 个文件覆盖进去。
3. 确保 `<RVC_API_DIR>\runtime\python.exe` 已安装 `pedalboard`、`librosa`、`soundfile`、`omegaconf`。

### 4. 配置 `config.env` 并启动服务
1. 复制 `config.example.env` 为 `config.env`，按你的本机目录修改 `ASTRBOT_DIR`、`RVC_ROOT`、`RVC_WEBUI_DIR`、`RVC_API_DIR` 等路径。
2. 依次启动（详见 [scripts/README.md](./scripts/README.md)）：
   - RVC WebUI（`7897`）：`scripts\start-webui.cmd`（等待约 20 秒加载完成）
   - RVC API（`7860`）：`scripts\start-api.cmd`
   - 本地调参台（`8770`，可选）：`scripts\start-console.cmd` → 浏览器打开 `http://127.0.0.1:8770/`

---

## 💬 常用群聊 / 私聊点歌方式

- 直接在群里或私聊说：`来一首《春日影》`、`翻唱《孤勇者》`
- 指令模式：`/rvc 歌名`、`/刷新rvc模型`、`/查看翻唱缓存`

---

## 📜 开源协议、上游致谢与免责声明

### 开源协议
- 本仓库整体采用 **GNU Affero General Public License v3.0（AGPL-3.0）** 发布，详见根目录 [LICENSE](./LICENSE) 与插件目录 [plugin/astrbot_plugin_matsuko_cover/LICENSE](./plugin/astrbot_plugin_matsuko_cover/LICENSE)。
- 依据 AGPL-3.0 协议要求，如果你继续修改或基于本仓库提供网络服务，请同样保留原协议文件并注明原作者与改动内容。

### 上游项目致谢
- **AstrBot 翻唱插件原版**：[sdfsfsk/matsuko_cover](https://github.com/sdfsfsk/matsuko_cover)（作者 Matsuko，AGPL-3.0），其上游为 [CCYellowStar2/astrbot_plugin_rvc_svc](https://github.com/CCYellowStar2/astrbot_plugin_rvc_svc)
- **聊天机器人框架**：[AstrBotDevs/AstrBot](https://github.com/AstrBotDevs/AstrBot)
- **语音转换与分离生态**：[RVC-Project / Retrieval-based-Voice-Conversion-WebUI](https://github.com/RVC-Project/Retrieval-based-Voice-Conversion-WebUI)、RVCSVC-API、MSST / BS-RoFormer Karaoke 模型社区

### 免责声明与特别说明
- **AI 生成声明**：除上游开源项目原版代码外，本整合包中的所有二次开发、补丁、调参台、启动脚本与教程均**完全由 AI 生成**；仓库发布者本人**完全不会写代码**，仅做个人实测与整理分享，因此无法提供传统意义上的人工代码维护。如果使用过程中遇到不会操作的地方、报错，或觉得某些交互/参数用起来不顺手，欢迎直接把本仓库和报错日志丢给 AI 让它帮你修改适配。
- 本项目仅供**个人学习、技术研究与非商业娱乐**使用。
- 使用者应自行确保所训练/使用的音色素材、待翻唱音频及第三方接口符合当地法律法规与版权要求，**严禁**用于声音冒充、侵权分发或侵害他人合法权益的场景。
- 请妥善保管个人账号密码、API Key 与音乐平台 Cookie，切勿上传至公开仓库。
