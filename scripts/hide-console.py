"""Hide the RVC console windows that are already running.

New launches (tools/rvc/start-*.cmd via run-hidden.vbs) never create a window,
so this script is only for windows started the old way - it hides them in place
instead of killing the service, so singing keeps working.

Usage:  python tools/rvc/hide-console.py
Pass --show to bring them back (useful while debugging).
"""
import ctypes
import sys

TITLES = {"RVC-WebUI 7897", "RVC-API 7860", "RVC-Console 8770"}
SHOW = "--show" in sys.argv

u = ctypes.windll.user32
EnumProc = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
found = []


def cb(hwnd, _):
    n = u.GetWindowTextLengthW(hwnd)
    if n == 0:
        return True
    buf = ctypes.create_unicode_buffer(n + 1)
    u.GetWindowTextW(hwnd, buf, n + 1)
    title = buf.value.strip()
    if title in TITLES:
        # 5 = SW_SHOW, 0 = SW_HIDE
        u.ShowWindow(hwnd, 5 if SHOW else 0)
        found.append(title)
    return True


u.EnumWindows(EnumProc(cb), 0)

if not found:
    print("no RVC console window found (already hidden, or not running)")
else:
    for t in found:
        print(("shown  " if SHOW else "hidden ") + t)
