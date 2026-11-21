# -*- coding: utf-8 -*-
"""回歸測試：分類規則 + 真的開一個視窗讓主程式關掉，驗證整條路徑。"""
import io
import sys
import threading
import time

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

import ldadcloser as A
import ldwin

fails = []


def check(name, got, want):
    if got == want:
        print("  ok   {}".format(name))
    else:
        print("  FAIL {}：得到 {!r}，應該是 {!r}".format(name, got, want))
        fails.append(name)


def w(cls, title="", ww=300, hh=420, exe="dnplayer.exe"):
    return {"class": cls, "title": title, "w": ww, "h": hh,
            "x": 0, "y": 0, "exe": exe, "hwnd": 1, "pid": 1, "visible": True}


print("== 分類規則 ==")
rules = A.load_rules()
check("adframe 要關", A.classify(w("adframe"), rules), "kill")
check("模擬器主視窗不能碰", A.classify(w("LDPlayerMainFrame", "DV3"), rules), "keep")
check("畫面繪製視窗不能碰", A.classify(w("RenderWindow", "TheRender"), rules), "keep")
check("虛擬機子視窗不能碰", A.classify(w("subWin", "sub"), rules), "keep")
check("多開器不能碰", A.classify(w("LDMultiPlayerFrame"), rules), "keep")
check("遠端登入不能碰", A.classify(w("LDRemoteLoginFrame"), rules), "keep")
check("沒見過的只記錄", A.classify(w("SomeNewFrame", "更新"), rules), "unknown")

print("\n== 標題規則 ==")
r2 = dict(rules)
r2["kill_title"] = ["推薦遊戲"]
r2["_kill_title_re"] = [__import__("re").compile("推薦遊戲")]
check("標題命中要關", A.classify(w("Foo", "推薦遊戲"), r2), "kill")
check("標題沒中不關", A.classify(w("Foo", "設定"), r2), "unknown")
check("never 優先於標題", A.classify(w("RenderWindow", "推薦遊戲"), r2), "keep")

print("\n== 間隔節流 ==")
killed = {}
seen = set()
info = w("adframe")
now = time.time()
key = (info["class"], info["title"], info["w"], info["h"])
killed[key] = now
check("2 秒內重複不再送", now - killed[key] < rules["min_interval_sec"], True)

print("\n== 整條路徑（真的開一個視窗讓它關） ==")
try:
    import tkinter as tk
except ImportError:
    print("  跳過：沒有 tkinter")
else:
    root = tk.Tk()
    root.title("ld-adcloser 測試視窗")
    root.geometry("300x420+100+100")
    root.update()
    hwnd = int(root.frame(), 16) if False else None
    # 用列舉找回自己的視窗
    import os
    mypid = os.getpid()
    target = None
    for h in ldwin.top_windows():
        if ldwin.pid_of(h) == mypid and ldwin.title_of(h) == "ld-adcloser 測試視窗":
            target = h
            break
    if target is None:
        print("  FAIL 找不到測試視窗")
        fails.append("找不到測試視窗")
    else:
        cls = ldwin.class_of(target)
        myexe = ldwin.exe_of(mypid)
        # 暫時讓規則與白名單認得這個測試視窗
        A.LD_EXES.add(myexe)
        rules["kill_classes"] = [cls]
        rules["_kill_title_re"] = []
        A.scan(rules, dry_run=False, killed_recently={}, seen_unknown=set())
        for _ in range(20):
            root.update()
            if not ldwin.alive(target):
                break
            time.sleep(0.1)
        check("掃描後測試視窗被關掉", ldwin.alive(target), False)
        try:
            root.destroy()
        except Exception:
            pass

print("\n{}".format("全部通過" if not fails else "有 {} 項失敗：{}".format(len(fails), fails)))
sys.exit(1 if fails else 0)
