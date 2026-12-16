# RVCSVC-API 后端增强补丁说明

本目录包含对上游 **RVCSVC-API**（NVIDIA 本地 RVC 翻唱网关）的 3 个增强/修复模块，**不包含**几 GB 的 `runtime/`、`msst/pretrain/*.ckpt`、`uvr5/` 等大体积二进制与权重文件。

## 包含文件与改动摘要

1. **`app_rvc.py`**
   - 启动时强制 UTF-8 标准流（修复 Windows 无头控制台打印 Emoji 报 GBK `UnicodeEncodeError`）并清空/绕过本地代理（修复开机系统代理未启动时 Gradio 自检报 `WinError 10061`）。
   - 默认人声分离从 `VR-HP5` 切换为 **`MSST BS-Roformer`**（主唱优先分离，适合 RVC 单音 F0 推理）。
   - `/convert` 接口新增第 9 个参数 `index_rate`（默认 `0.30`），默认 `reverb_intensity` 降至 `2.0`（`<= 0` 时真正跳过混响）。
   - 重写混音导出：浮点域有效人声 RMS 响度对齐 + 先对齐后应用 `vocal_vol`/`inst_vol` + 立体声伴奏升降调 + `pedalboard.Limiter(-1.0 dBFS)` 防削波限幅导出。
2. **`msst_backend.py`**
   - 将 `MSSeparator` 的 `batch_size` 设为 `1`，并在每次分离完成后调用 `torch.cuda.empty_cache()`，适配 6~8 GB 显存显卡。
   - 缺失 `bs_roformer_karaoke_frazer_becruily.ckpt` 时支持自动从 ModelScope 拉取（需保证对应 `.yaml` 配置已存在）。
3. **`audio_source.py`**
   - 网易云多源降级下载 + B 站 BV/av 音频提取，带文件头魔数与体积校验，挡掉错误页与试听片段。
   - 可选通过环境变量 `NETEASE_MUSIC_COOKIE` 或 `NETEASE_COOKIE_FILE` 读取个人会员 Cookie（不写死、不打印、不入库）。

## 使用方法

1. 先备份你本机 `<RVC_API_DIR>` 下原有的同名文件。
2. 将本目录的 3 个 `.py` 文件复制到 `<RVC_API_DIR>` 根目录覆盖。
3. 确认 `<RVC_API_DIR>\runtime\python.exe` 已安装 `pedalboard`、`librosa`、`soundfile`、`omegaconf`：
   ```powershell
   & "<RVC_API_DIR>\runtime\python.exe" -c "import pedalboard, librosa, soundfile, omegaconf; print('OK')"
   ```
4. 使用仓库 `scripts/start-api.cmd` 启动网关（端口 `7860`）。
