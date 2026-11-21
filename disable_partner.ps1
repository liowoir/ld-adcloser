<#
  停用雷電的推廣程式 ldplayerpartner.exe / ldplayerpartner2.exe（改名，可還原）。
  紀錄在 log\ldpartner.log。雷電更新後可能被重新放回來，再跑一次即可。

    powershell -ExecutionPolicy Bypass -File disable_partner.ps1
    powershell -ExecutionPolicy Bypass -File disable_partner.ps1 -Restore
#>
param(
    [switch]$Restore,
    [string]$LdPath = "C:\LDPlayer\LDPlayer14"
)

$ErrorActionPreference = "Stop"
$targets = @("ldplayerpartner.exe", "ldplayerpartner2.exe")

if (-not (Test-Path $LdPath)) { Write-Host "找不到雷電目錄：$LdPath" -ForegroundColor Red; exit 1 }

# 正在跑就先停掉
Get-Process -ErrorAction SilentlyContinue |
    Where-Object { $_.ProcessName -match 'ldplayerpartner' } |
    ForEach-Object { Write-Host "先結束執行中的 $($_.ProcessName) (pid $($_.Id))"; Stop-Process -Id $_.Id -Force }

foreach ($t in $targets) {
    $live = Join-Path $LdPath $t
    $off  = "$live.disabled"
    if ($Restore) {
        if (Test-Path $off) {
            if (Test-Path $live) { Remove-Item $live -Force }
            Rename-Item $off $t
            Write-Host "已還原 $t" -ForegroundColor Green
        } else {
            Write-Host "$t 沒有備份可還原，略過"
        }
    } else {
        if (Test-Path $off) { Write-Host "$t 早已停用"; continue }
        if (-not (Test-Path $live)) { Write-Host "找不到 $t，略過"; continue }
        Rename-Item $live "$t.disabled"
        Write-Host "已停用 $t" -ForegroundColor Green
    }
}
