# -*- coding: utf-8 -*-
"""雷電模擬器廣告視窗自動關閉（常駐）。

偵測雷電行程開出來的廣告視窗（目前已知：視窗類別 adframe），自動送 WM_CLOSE。
模擬器主視窗、畫面繪製視窗永遠不碰。沒見過的視窗只記錄不動作。

  python ldadcloser.py              前景執行，Ctrl+C 結束
  python ldadcloser.py --once       掃一次就結束（測試用）
  python ldadcloser.py --dry-run    只印出會關什麼，不真的關
"""
import io
import json
import os
import re
import sys
import time
from datetime import datetime

import ldwin

if getattr(sys, "frozen", False):
    HERE = os.path.dirname(os.path.abspath(sys.executable))
else:
    HERE = os.path.dirname(os.path.abspath(__file__))
RULES_PATH = os.path.join(HERE, "rules.json")
LOG_PATH = os.path.join(HERE, "ldadcloser.log")
UNKNOWN_PATH = os.path.join(HERE, "unknown.log")
LOCK_PATH = os.path.join(HERE, "ldadcloser.lock")

LD_EXES = {
    "dnplayer.exe", "dnmultiplayer.exe", "dnmultiplayerex.exe",
    "ldplayerpartner.exe", "ldplayerpartner2.exe",
    "ldtool.exe", "ldtool_update.exe", "ldplayerserviceen.exe",
}

POLL_SEC = 1.0


def log(path, msg):
    stamp = datetime.now().strftime("%m-%d %H:%M:%S")
    line = "{}\t{}\n".format(stamp, msg)
    with open(path, "a", encoding="utf-8") as f:
        f.write(line)
    try:
        print(line, end="")
    except Exception:
        pass


DEFAULT_RULES = {
    "kill_classes": ["adframe"],
    "kill_title": [],
    "never_classes": [
        "LDPlayerMainFrame", "RenderWindow", "subWin",
        "LDMultiPlayerFrame", "LDRemoteLoginFrame", "dnmultiplayerFrame",
    ],
    "min_interval_sec": 2.0,
}


def ensure_rules_file():
    """exe 旁邊沒有 rules.json 就寫出預設的（之後可自行修改，會熱載入）。"""
    if not os.path.exists(RULES_PATH):
        with open(RULES_PATH, "w", encoding="utf-8") as f:
            json.dump(DEFAULT_RULES, f, ensure_ascii=False, indent=2)


def stop_running():
    """--stop：結束背景執行中的那一個。"""
    try:
        pid = int(open(LOCK_PATH, encoding="utf-8").read().strip())
    except Exception:
        print("沒有在跑。")
        return 0
    h = ldwin.kernel32.OpenProcess(0x0001, False, pid)  # PROCESS_TERMINATE
    if h:
        ldwin.kernel32.TerminateProcess(h, 0)
        ldwin.kernel32.CloseHandle(h)
    try:
        os.remove(LOCK_PATH)
    except Exception:
        pass
    print("已停止。")
    return 0


def load_rules():
    with open(RULES_PATH, encoding="utf-8") as f:
        r = json.load(f)
    r["_kill_title_re"] = [re.compile(p) for p in r.get("kill_title", [])]
    return r


def acquire_lock():
    """單一實例：紀錄 pid，若舊 pid 還活著就退出。"""
    if os.path.exists(LOCK_PATH):
        try:
            old = int(open(LOCK_PATH, encoding="utf-8").read().strip())
        except Exception:
            old = 0
        if old and old != os.getpid() and pid_alive(old):
            print("已經有一個在跑了（pid {}），這次不啟動。".format(old))
            return False
    with open(LOCK_PATH, "w", encoding="utf-8") as f:
        f.write(str(os.getpid()))
    return True


def pid_alive(pid):
    h = ldwin.kernel32.OpenProcess(0x1000, False, pid)
    if not h:
        return False
    ldwin.kernel32.CloseHandle(h)
    return True


def classify(info, rules):
    """回傳 'kill' / 'keep' / 'unknown'。"""
    cls = info["class"]
    if cls in rules.get("never_classes", []):
        return "keep"
    if cls in rules.get("kill_classes", []):
        return "kill"
    for pat in rules["_kill_title_re"]:
        if pat.search(info["title"]):
            return "kill"
    return "unknown"


def scan(rules, dry_run, killed_recently, seen_unknown):
    now = time.time()
    for hwnd in ldwin.top_windows():
        info = ldwin.describe(hwnd)
        if info["exe"] not in LD_EXES:
            continue
        verdict = classify(info, rules)
        if verdict == "keep":
            continue
        key = (info["class"], info["title"], info["w"], info["h"])
        if verdict == "unknown":
            if key not in seen_unknown:
                seen_unknown.add(key)
                log(UNKNOWN_PATH, "沒見過的雷電視窗（沒有動作）：{} [{}] {} {}x{}".format(
                    info["exe"], info["class"], info["title"] or "(無標題)",
                    info["w"], info["h"]))
            continue
        last = killed_recently.get(key, 0)
        if now - last < rules.get("min_interval_sec", 2.0):
            continue
        killed_recently[key] = now
        if dry_run:
            log(LOG_PATH, "[試跑] 會關掉：{} [{}] {} {}x{} @{},{}".format(
                info["exe"], info["class"], info["title"] or "(無標題)",
                info["w"], info["h"], info["x"], info["y"]))
        else:
            ok = ldwin.close(hwnd)
            time.sleep(0.3)
            gone = not ldwin.alive(hwnd)
            log(LOG_PATH, "關閉廣告視窗 {} [{}] {}x{} @{},{} → 送出={} 已消失={}".format(
                info["exe"], info["class"], info["w"], info["h"],
                info["x"], info["y"], ok, gone))


def main():
    try:
        # pythonw 沒有 console，sys.stdout 會是 None
        if sys.stdout is not None and hasattr(sys.stdout, "buffer"):
            sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    except Exception:
        pass
    dry_run = "--dry-run" in sys.argv
    once = "--once" in sys.argv
    if "--stop" in sys.argv:
        return stop_running()
    ensure_rules_file()
    rules = load_rules()

    if not once and not acquire_lock():
        return 1

    log(LOG_PATH, "啟動（v1）{}{}".format(
        "　試跑模式" if dry_run else "", "　單次" if once else ""))
    killed_recently = {}
    seen_unknown = set()
    rules_mtime = os.path.getmtime(RULES_PATH)
    try:
        while True:
            try:
                m = os.path.getmtime(RULES_PATH)
                if m != rules_mtime:
                    rules = load_rules()
                    rules_mtime = m
                    log(LOG_PATH, "規則檔已重新載入")
            except Exception:
                pass
            ldwin._exe_cache.clear()
            scan(rules, dry_run, killed_recently, seen_unknown)
            if once:
                break
            time.sleep(POLL_SEC)
    except KeyboardInterrupt:
        log(LOG_PATH, "收到中斷，結束")
    finally:
        if not once and os.path.exists(LOCK_PATH):
            try:
                if open(LOCK_PATH, encoding="utf-8").read().strip() == str(os.getpid()):
                    os.remove(LOCK_PATH)
            except Exception:
                pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
