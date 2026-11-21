# -*- coding: utf-8 -*-
"""雷電視窗列舉與操作。只用 ctypes，不需要 pywin32。"""
import ctypes
from ctypes import wintypes

user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

WM_CLOSE = 0x0010
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000

EnumWindowsProc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

user32.EnumWindows.argtypes = [EnumWindowsProc, wintypes.LPARAM]
user32.EnumChildWindows.argtypes = [wintypes.HWND, EnumWindowsProc, wintypes.LPARAM]
user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
user32.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
user32.IsWindowVisible.argtypes = [wintypes.HWND]
user32.IsWindow.argtypes = [wintypes.HWND]
user32.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
user32.GetForegroundWindow.restype = wintypes.HWND
user32.GetParent.argtypes = [wintypes.HWND]
user32.GetParent.restype = wintypes.HWND
user32.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]

_exe_cache = {}


def pid_of(hwnd):
    pid = wintypes.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    return pid.value


def exe_of(pid):
    if pid in _exe_cache:
        return _exe_cache[pid]
    name = ""
    h = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if h:
        try:
            buf = ctypes.create_unicode_buffer(32768)
            size = wintypes.DWORD(32768)
            if kernel32.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(size)):
                name = buf.value.rsplit("\\", 1)[-1].lower()
        finally:
            kernel32.CloseHandle(h)
    _exe_cache[pid] = name
    return name


def title_of(hwnd):
    buf = ctypes.create_unicode_buffer(1024)
    user32.GetWindowTextW(hwnd, buf, 1024)
    return buf.value


def class_of(hwnd):
    buf = ctypes.create_unicode_buffer(512)
    user32.GetClassNameW(hwnd, buf, 512)
    return buf.value


def rect_of(hwnd):
    r = wintypes.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(r))
    return (r.left, r.top, r.right - r.left, r.bottom - r.top)


def visible(hwnd):
    return bool(user32.IsWindowVisible(hwnd))


def alive(hwnd):
    return bool(user32.IsWindow(hwnd))


def close(hwnd):
    return bool(user32.PostMessageW(hwnd, WM_CLOSE, 0, 0))


def top_windows():
    """列出所有可見的最上層視窗。"""
    out = []

    def cb(hwnd, _):
        if user32.IsWindowVisible(hwnd):
            out.append(hwnd)
        return True

    user32.EnumWindows(EnumWindowsProc(cb), 0)
    return out


def child_windows(hwnd, depth=3):
    """遞迴列出子視窗。"""
    out = []
    if depth <= 0:
        return out
    kids = []

    def cb(h, _):
        kids.append(h)
        return True

    user32.EnumChildWindows(hwnd, EnumWindowsProc(cb), 0)
    for k in kids:
        out.append(k)
        out.extend(child_windows(k, depth - 1))
    return out


def describe(hwnd):
    pid = pid_of(hwnd)
    x, y, w, h = rect_of(hwnd)
    return {
        "hwnd": hwnd,
        "pid": pid,
        "exe": exe_of(pid),
        "class": class_of(hwnd),
        "title": title_of(hwnd),
        "x": x, "y": y, "w": w, "h": h,
        "visible": visible(hwnd),
    }
