# 雷電模擬器去廣告（ld-adcloser）

對付**模擬器本身**的廣告，三個層次。模擬器裡面的 App 廣告不歸這裡管。

雷電路徑 `C:\LDPlayer\LDPlayer14`，版本 14.0.25.2。

## 直接使用（免安裝 Python）

到 Releases 下載 `ld-adcloser-*-win64.zip`，解壓縮後：

- 雙擊 `ldadcloser.exe` — 背景常駐（無視窗，單一實例），自動關閉雷電的 `adframe` 廣告視窗
- `ldadcloser.exe --stop` — 停止背景執行的那一個
- `ldadcloser.exe --dry-run` — 只記錄會關什麼，不真的關（看 `ldadcloser.log`）
- `rules.json` 放在 exe 旁邊，可自行修改，免重開
- 開機自動啟動：把 exe 的捷徑放進 `shell:startup`

以下的 hosts 封鎖與推廣程式停用腳本需要原始碼版（`block_ads.ps1`、`disable_partner.ps1`）。

## 一、廣告網域封鎖（hosts）

`dnplayer.exe` 內嵌 `https://ad.ldplayer.net`，UI 廣告位從那裡抓；`leidians.config` 的 `adLoadtime` 是上次抓取時戳。

```
powershell -ExecutionPolicy Bypass -File block_ads.ps1
powershell -ExecutionPolicy Bypass -File block_ads.ps1 -Restore
```

需要管理員權限，腳本會自己提權。原始 hosts 備份在 `hosts.原始備份`（只備份第一次）。

**只擋 `ad.ldplayer.net`**。同一支執行檔裡還有 `api-center.ldplayer.net`、`middledata.ldplayer.net`、`files.ldrescdn.com`、`appcenter.ldplayer.net`、`sg-datahub.changzhi.top`，那些是更新與設定通道，擋了會讓模擬器啟動卡住，不要加進去。

hosts 區段寫在 Tailscale 區段**之後**，Tailscale 重寫自己那段時不會動到。

## 二、推廣程式停用

`ldplayerpartner.exe` / `ldplayerpartner2.exe`，紀錄寫在 `log\ldpartner.log`（`LDPlayerPartnerImpl::entrance`）。多開器啟動時會帶 `from=multi` 叫它。

```
powershell -ExecutionPolicy Bypass -File disable_partner.ps1
powershell -ExecutionPolicy Bypass -File disable_partner.ps1 -Restore
```

改名成 `.disabled`，正在跑的會先結束。**雷電更新後可能被放回來，更新完再跑一次。**

## 三、廣告視窗自動關閉（常駐）

雷電會另外開一個獨立的最上層視窗放廣告：視窗類別 **`adframe`**、300x420、屬於 `dnplayer.exe`、浮在畫面角落。送 `WM_CLOSE` 就會消失，模擬器主視窗不受影響（2026-09-18 實測）。

```
start.cmd      背景啟動（單一實例，重複按不會開第二個）
stop.cmd       停止
```

或直接跑：

```
python ldadcloser.py            前景執行
python ldadcloser.py --dry-run  只印出會關什麼，不真的關
python ldadcloser.py --once     掃一次就結束
```

零依賴，只用 `ctypes` 呼叫 user32，不需要 pywin32。

### 判斷規則

`rules.json`，改了不用重開，主程式會自己重新載入。

- `never_classes` — **永遠不碰**。`LDPlayerMainFrame`（模擬器主視窗）、`RenderWindow`（畫面）、`subWin`（虛擬機子視窗）、`LDMultiPlayerFrame`、`LDRemoteLoginFrame`。優先度最高，壓過其他規則。
- `kill_classes` — 命中就關。目前只有 `adframe`。
- `kill_title` — 標題的正規表示式，要同時屬於雷電行程才算。
- `min_interval_sec` — 同一個視窗多久內不重複送，預設 2 秒。

**沒見過的雷電視窗只寫進 `unknown.log`，不會動它。** 之後如果冒出新的廣告視窗，先看那個檔案再決定要不要加規則。

### 認新的廣告視窗

```
python probe.py           列出目前的雷電視窗
python probe.py --all     連非雷電的也列
python probe.py --watch   每秒偵測，只印出新出現／消失的
```

廣告跳出來的時候開 `--watch`，新出現的那一行就是。

### 紀錄

- `ldadcloser.log` — 啟動、關掉了什麼
- `unknown.log` — 沒見過的雷電視窗

### 回歸測試

```
python selftest.py
```

會驗分類規則，並真的開一個視窗讓主程式關掉，確認整條路徑通。

## 開機自動啟動

沒有做成排程工作。要的話把 `start.cmd` 的捷徑丟進：

```
%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup
```

## 不做的事

- 不改 `leidians.config` 的 `vipMode`。那是雷電官方付費去廣告的旗標，改它等於破解。
- 不碰模擬器裡面 App 播的廣告（那是 `C:\AI\bs-adcloser` 的範圍）。
