"""AstrBot RVC 翻唱调参台 —— 本地单页面板的后端。

只监听 127.0.0.1（默认端口 8770），不对外暴露。读取 matsuko_cover 插件配置，
经 AstrBot 后台接口保存（内存 + 文件同步），并显示后端端口、显存与缓存占用。
所有路径均可通过环境变量或仓库根目录下的 config.env 配置。
"""
from __future__ import annotations

import hashlib
import io
import json
import os
import socket
import subprocess
import sys
import threading
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from cleanup_voice import (
    ASTRBOT_DIR,
    DAYS,
    RVC_ROOT,
    cache_usage,
    load_env_file,
    run_cleanup,
)

load_env_file()

PLUGIN_ID = "astrbot_plugin_matsuko_cover"
CFG_PATH = ASTRBOT_DIR / "data" / "config" / (PLUGIN_ID + "_config.json")
_BACKEND_TXT_ENV = (os.environ.get("ASTRBOT_BACKEND_TXT") or "").strip()
BACKEND_TXT = Path(_BACKEND_TXT_ENV) if _BACKEND_TXT_ENV else Path("")
ASTR_BASE = (os.environ.get("ASTRBOT_URL") or "http://127.0.0.1:6185").rstrip("/")
RVC_WEBUI_DIR = Path(os.environ.get("RVC_WEBUI_DIR") or (RVC_ROOT / "RVC1006Nvidia"))
RVC_CACHE_DIR = Path(os.environ.get("RVC_CACHE_DIR") or (RVC_ROOT / "cache"))
DL_FILE = RVC_ROOT / "downloads" / "RVCSVC-API.7z"
PORT = int(os.environ.get("RVC_CONSOLE_PORT") or 8770)

OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))

# 允许面板新增的配置键（插件兼容模式会用到）
EXTRA_KEYS = {"backend_mode", "manual_only", "native_vocal_vol", "native_inst_vol",
              "cleanup_days", "clip_seconds", "clip_start", "ffmpeg_path",
              "cache_covers", "cache_max", "cache_dir", "message_direct_trigger"}

# 7 天自动清理：启动 30 秒后先跑一次，之后每 6 小时巡检
CLEANUP_STATE = {"last": None, "running": False}
CLEANUP_INTERVAL = 6 * 3600


def cleanup_worker():
    time.sleep(30)
    while True:
        try:
            CLEANUP_STATE["running"] = True
            result = run_cleanup(DAYS, dry_run=False)
            CLEANUP_STATE["last"] = result
        except Exception as e:
            CLEANUP_STATE["last"] = {"error": str(e)}
        finally:
            CLEANUP_STATE["running"] = False
        time.sleep(CLEANUP_INTERVAL)


def read_kv(path: Path) -> dict:
    out = {}
    if not str(path) or not path.is_file():
        return out
    for line in io.open(path, encoding="utf-8-sig", errors="ignore"):
        if ":" in line:
            k, v = line.split(":", 1)
            out[k.strip()] = v.strip()
    return out


def astr_base() -> str:
    return read_kv(BACKEND_TXT).get("url", ASTR_BASE).rstrip("/")


def astr_token():
    """用环境变量或后台凭据文件换 token；明文或 md5 两种都试。"""
    kv = read_kv(BACKEND_TXT)
    pw = (os.environ.get("ASTRBOT_PASS") or kv.get("password", "")).strip()
    user = (os.environ.get("ASTRBOT_USER") or kv.get("username", "astrbot")).strip()
    if not pw:
        return None
    for candidate in (pw, hashlib.md5(pw.encode()).hexdigest()):
        try:
            req = urllib.request.Request(
                astr_base() + "/api/v1/auth/login",
                data=json.dumps({"username": user, "password": candidate}).encode(),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with OPENER.open(req, timeout=10) as r:
                out = json.loads(r.read().decode("utf-8", "replace") or "{}")
            d = out.get("data") or out
            if isinstance(d, dict) and d.get("token"):
                return d["token"]
        except Exception:
            pass
    return None


def astr_call(method: str, path: str, body=None, timeout=20):
    tok = astr_token()
    data = None if body is None else json.dumps(body, ensure_ascii=False).encode()
    req = urllib.request.Request(astr_base() + "/api/v1" + path, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    if tok:
        req.add_header("Authorization", "Bearer " + tok)
    with OPENER.open(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8", "replace") or "{}")


def read_config() -> dict:
    if not CFG_PATH.is_file():
        return {}
    return json.load(io.open(CFG_PATH, encoding="utf-8-sig"))


def save_config(patch: dict):
    cfg = read_config()
    for k, v in patch.items():
        if k in cfg or k in EXTRA_KEYS:
            cfg[k] = v
    via = "astrbot"
    try:
        out = astr_call("PUT", f"/plugins/{PLUGIN_ID}/config", {"config": cfg}, timeout=30)
        if out.get("status") == "error":
            raise RuntimeError(str(out.get("message")))
    except Exception:
        # 后台没开时才直接落盘，避免写坏 BOM
        io.open(CFG_PATH, "w", encoding="utf-8-sig", newline="").write(
            json.dumps(cfg, ensure_ascii=False, indent=4)
        )
        via = "file"
    return cfg, via


def port_open(port: int) -> bool:
    s = socket.socket()
    s.settimeout(0.25)
    try:
        return s.connect_ex(("127.0.0.1", port)) == 0
    finally:
        s.close()


def gpu_info():
    try:
        p = subprocess.run(
            ["nvidia-smi", "--query-gpu=name,memory.total,memory.used",
             "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=5,
        )
        line = (p.stdout or "").strip().splitlines()[0]
        name, total, used = [x.strip() for x in line.split(",")]
        return {"name": name, "total": int(total), "used": int(used)}
    except Exception:
        return None


def cover_cache_info():
    """同歌复用成品缓存的条目数与占用。"""
    try:
        cfg_cache = str(read_config().get("cache_dir") or "").strip()
        cache_dir = Path(cfg_cache) if cfg_cache else RVC_CACHE_DIR
        f = cache_dir / "index.json"
        if not f.is_file():
            return {"count": 0, "mb": 0}
        idx = json.loads(f.read_text(encoding="utf-8"))
        total = 0
        for ent in idx.values():
            try:
                total += Path(ent.get("path", "")).stat().st_size
            except (OSError, TypeError):
                pass
        return {"count": len(idx), "mb": round(total / 1048576, 1)}
    except Exception:
        return {"count": 0, "mb": 0}


def models_on_disk():
    """只列真正的音色模型（RVC WebUI 的 assets/weights），别把底模/UVR5 权重混进来。"""
    out = []
    weights = RVC_WEBUI_DIR / "assets" / "weights"
    if weights.is_dir():
        for p in sorted(weights.glob("*.pth")):
            try:
                out.append({"name": p.name, "mb": round(p.stat().st_size / 1048576)})
            except OSError:
                pass
    return out[:30]


def state():
    return {
        "config": read_config(),
        "ports": {str(p): port_open(p) for p in (6185, 7860, 7866, 7897, 3333, 9999)},
        "gpu": gpu_info(),
        "download": {
            "exists": DL_FILE.is_file(),
            "mb": round(DL_FILE.stat().st_size / 1048576, 1) if DL_FILE.is_file() else 0,
        },
        "models": models_on_disk(),
        "astrbot_login": bool(astr_token()),
        "cache": cache_usage(),
        "cover_cache": cover_cache_info(),
        "cleanup": {
            "days": DAYS,
            "interval_hours": CLEANUP_INTERVAL // 3600,
            "last": CLEANUP_STATE["last"],
            "running": CLEANUP_STATE["running"],
        },
    }


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def _send(self, code, obj, ctype="application/json; charset=utf-8"):
        body = obj if isinstance(obj, bytes) else json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = self.path.split("?")[0]
        if path in ("/", "/index.html"):
            f = ROOT / "index.html"
            self._send(200, f.read_bytes(), "text/html; charset=utf-8")
        elif path == "/api/state":
            try:
                self._send(200, {"ok": True, **state()})
            except Exception as e:
                self._send(500, {"ok": False, "error": str(e)})
        else:
            self._send(404, {"ok": False, "error": "not found"})

    def do_POST(self):
        path = self.path.split("?")[0]
        try:
            n = int(self.headers.get("Content-Length") or 0)
            body = json.loads(self.rfile.read(n) or b"{}")
        except Exception:
            return self._send(400, {"ok": False, "error": "bad json"})
        if path == "/api/save":
            patch = body.get("config") if isinstance(body.get("config"), dict) else body
            try:
                cfg, via = save_config(patch)
                self._send(200, {"ok": True, "config": cfg, "via": via})
            except Exception as e:
                self._send(500, {"ok": False, "error": str(e)})
        elif path == "/api/reload":
            try:
                out = astr_call("POST", f"/plugins/{PLUGIN_ID}/reload", timeout=60)
                self._send(200, {"ok": out.get("status") == "ok", "raw": out})
            except Exception as e:
                self._send(500, {"ok": False, "error": str(e)})
        elif path == "/api/cleanup":
            days = body.get("days", DAYS)
            try:
                days = max(1, min(365, int(days)))
            except (TypeError, ValueError):
                days = DAYS
            try:
                result = run_cleanup(days, dry_run=bool(body.get("dry_run")))
                CLEANUP_STATE["last"] = result
                self._send(200, {"ok": True, "result": result, "cache": cache_usage()})
            except Exception as e:
                self._send(500, {"ok": False, "error": str(e)})
        else:
            self._send(404, {"ok": False, "error": "not found"})


def main():
    threading.Thread(target=cleanup_worker, daemon=True).start()
    srv = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    print(f"AstrBot RVC console -> http://127.0.0.1:{PORT}/")
    print(f"Voice cache auto-cleanup: files older than {DAYS} days, every 6h")
    srv.serve_forever()


if __name__ == "__main__":
    main()
