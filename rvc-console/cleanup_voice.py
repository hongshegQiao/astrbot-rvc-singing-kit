"""AstrBot RVC 语音缓存清理：删除 N 天前由对话/翻唱生成的临时音频。

只碰程序生成的缓存，绝不碰模型、源码、配置，也不碰用户人工保存的试听/试唱成品。
支持通过环境变量或仓库根目录下的 config.env 指定目录。
"""
from __future__ import annotations

import argparse
import io
import json
import os
import sys
import tempfile
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPO_ROOT = ROOT.parent


def load_env_file() -> None:
    """从仓库根目录 config.env（或 RVC_KIT_ENV）读取默认配置，不覆盖已有环境变量。"""
    env_path = Path(os.environ.get("RVC_KIT_ENV", "") or (REPO_ROOT / "config.env"))
    if not env_path.is_file():
        return
    for raw in env_path.read_text(encoding="utf-8-sig", errors="ignore").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        v = v.strip().strip('"').strip("'")
        if k and k not in os.environ:
            os.environ[k] = v


load_env_file()

ASTRBOT_DIR = Path(os.environ.get("ASTRBOT_DIR") or (REPO_ROOT.parent / "astrbot"))
RVC_ROOT = Path(os.environ.get("RVC_ROOT") or (REPO_ROOT.parent / "rvc"))
RVC_API_DIR = Path(os.environ.get("RVC_API_DIR") or (RVC_ROOT / "RVCSVC-API"))
LOG_DIR = Path(os.environ.get("LOG_DIR") or (RVC_ROOT / "logs"))

DAYS = int(os.environ.get("CLEANUP_DAYS") or 7)
LOG = LOG_DIR / "voice-cleanup.log"
AUDIO = ("*.mp3", "*.wav", "*.m4a", "*.flac", "*.ogg", "*.silk")

RULES = [
    {
        "name": "对话语音临时文件",
        "root": ASTRBOT_DIR / "data" / "temp",
        "patterns": ("elevenlabs_tts_api_*.mp3",),
        "recursive": False,
    },
    {
        "name": "RVC 翻唱成品临时文件",
        "root": RVC_API_DIR / "temp",
        "patterns": AUDIO,
        "recursive": False,
    },
    {
        "name": "RVC 人声分离缓存",
        "root": RVC_API_DIR / "output",
        "patterns": AUDIO,
        "recursive": True,
    },
    {
        "name": "Gradio 音频副本",
        "root": Path(tempfile.gettempdir()) / "gradio",
        "patterns": ("*-RVC-AI翻唱.mp3",),
        "recursive": True,
    },
]


def _iter_files(root: Path, patterns, recursive: bool):
    if not root.is_dir():
        return
    for pattern in patterns:
        try:
            iterator = root.rglob(pattern) if recursive else root.glob(pattern)
            for path in iterator:
                if path.is_file():
                    yield path
        except OSError:
            pass


def scan(days: int = DAYS):
    """返回 (分组名, 路径, 字节数) 列表，只含超过天数的文件。"""
    cutoff = time.time() - days * 86400
    found = []
    seen = set()
    for rule in RULES:
        for path in _iter_files(rule["root"], rule["patterns"], rule["recursive"]):
            try:
                key = str(path.resolve()).lower()
                if key in seen:
                    continue
                seen.add(key)
                stat = path.stat()
                if stat.st_mtime < cutoff:
                    found.append((rule["name"], path, stat.st_size, stat.st_mtime))
            except OSError:
                pass
    return found


def cache_usage():
    """当前缓存总量（不分新旧），给调参台显示。"""
    total, count = 0, 0
    for rule in RULES:
        for path in _iter_files(rule["root"], rule["patterns"], rule["recursive"]):
            try:
                total += path.stat().st_size
                count += 1
            except OSError:
                pass
    return {"files": count, "mb": round(total / 1048576, 1)}


def run_cleanup(days: int = DAYS, dry_run: bool = False, write_log: bool = True):
    files = scan(days)
    by_group = {}
    total = 0
    deleted = 0
    for group, path, size, _mtime in files:
        total += size
        by_group[group] = by_group.get(group, 0) + 1
        if not dry_run:
            try:
                path.unlink()
                deleted += 1
            except OSError:
                pass
    result = {
        "ts": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "days": days,
        "dry_run": dry_run,
        "matched": len(files),
        "deleted": deleted,
        "bytes": total,
        "mb": round(total / 1048576, 2),
        "by_group": by_group,
    }
    if write_log:
        try:
            LOG.parent.mkdir(parents=True, exist_ok=True)
            with io.open(LOG, "a", encoding="utf-8") as f:
                f.write(json.dumps(result, ensure_ascii=False) + "\n")
        except OSError:
            pass
    return result


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=DAYS)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--once", action="store_true")
    ap.add_argument("--quiet", action="store_true")
    args = ap.parse_args()
    if args.quiet:
        if sys.stdout is None:
            sys.stdout = open(os.devnull, "w")
        if sys.stderr is None:
            sys.stderr = open(os.devnull, "w")
    result = run_cleanup(args.days, args.dry_run)
    if not args.quiet:
        print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
