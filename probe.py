# -*- coding: utf-8 -*-
"""列出雷電相關行程的所有視窗，用來認出廣告視窗長什麼樣。

  python probe.py            列出目前的雷電視窗
  python probe.py --all      連非雷電的視窗也列（找 WebView2 宿主用）
  python probe.py --watch    每秒偵測一次，只印出新出現／消失的視窗
"""
import sys
import time

import ldwin

LD_EXES = {
    "dnplayer.exe", "dnmultiplayer.exe", "dnmultiplayerex.exe",
    "ldplayerpartner.exe", "ldplayerpartner2.exe", "ldconsole.exe",
    "dnconsole.exe", "ldtool.exe", "ldtool_update.exe", "ldplayerserviceen.exe",
}


def is_ld(info):
    return info["exe"] in LD_EXES


def snapshot(show_all=False, children=True):
    rows = []
    for hwnd in ldwin.top_windows():
        info = ldwin.describe(hwnd)
        if not show_all and not is_ld(info):
            continue
        info["depth"] = 0
        rows.append(info)
        if children:
            for kid in ldwin.child_windows(hwnd, depth=2):
                if not ldwin.visible(kid):
                    continue
                kinfo = ldwin.describe(kid)
                kinfo["depth"] = 1
                rows.append(kinfo)
    return rows


def line(info):
    pad = "    " * info.get("depth", 0)
    return "{}{:>10} {:<24} {:>5}x{:<5} @{:>5},{:<5} [{}] {}".format(
        pad, info["hwnd"], info["exe"], info["w"], info["h"],
        info["x"], info["y"], info["class"], info["title"])


def main():
    show_all = "--all" in sys.argv
    if "--watch" in sys.argv:
        seen = {}
        print("偵測中，Ctrl+C 結束。只印出變化。")
        while True:
            now = {r["hwnd"]: r for r in snapshot(show_all)}
            for h, r in now.items():
                if h not in seen:
                    print("+ " + line(r))
            for h, r in seen.items():
                if h not in now:
                    print("- " + line(r))
            seen = now
            time.sleep(1.0)
    else:
        rows = snapshot(show_all)
        for r in rows:
            print(line(r))
        print("\n共 {} 個視窗".format(len(rows)))


if __name__ == "__main__":
    main()
