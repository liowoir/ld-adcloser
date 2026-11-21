<#
  在 hosts 裡擋掉雷電的廣告網域。需要管理員權限。
  只擋 ad.ldplayer.net —— api-center / middledata / files.ldrescdn 是更新與設定通道，不能擋。

    powershell -ExecutionPolicy Bypass -File block_ads.ps1
    powershell -ExecutionPolicy Bypass -File block_ads.ps1 -Restore
#>
param([switch]$Restore)

$ErrorActionPreference = "Stop"
$hosts = "$env:SystemRoot\System32\drivers\etc\hosts"
$here  = Split-Path -Parent $MyInvocation.MyCommand.Path
$begin = "# === LDPlayer 廣告封鎖（ld-adcloser）開始 ==="
$end   = "# === LDPlayer 廣告封鎖（ld-adcloser）結束 ==="
$domains = @("ad.ldplayer.net")

$id = [Security.Principal.WindowsIdentity]::GetCurrent()
$pr = New-Object Security.Principal.WindowsPrincipal($id)
if (-not $pr.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    Write-Host "需要管理員權限，正在提權重跑……" -ForegroundColor Yellow
    $a = @("-ExecutionPolicy","Bypass","-File","`"$($MyInvocation.MyCommand.Path)`"")
    if ($Restore) { $a += "-Restore" }
    Start-Process powershell -Verb RunAs -ArgumentList $a
    return
}

$lines = Get-Content $hosts -Encoding UTF8
$bi = [Array]::IndexOf($lines, $begin)
$ei = [Array]::IndexOf($lines, $end)

# 先備份（只留第一份原始檔）
$bak = Join-Path $here "hosts.原始備份"
if (-not (Test-Path $bak) -and $bi -lt 0) { Copy-Item $hosts $bak }

# 移掉舊區段
if ($bi -ge 0 -and $ei -gt $bi) {
    $keep = @()
    if ($bi -gt 0) { $keep += $lines[0..($bi-1)] }
    if ($ei -lt $lines.Count-1) { $keep += $lines[($ei+1)..($lines.Count-1)] }
    $lines = $keep
}

if ($Restore) {
    Set-Content $hosts -Value $lines -Encoding UTF8
    Write-Host "已移除封鎖區段。" -ForegroundColor Green
} else {
    $block = @($begin)
    foreach ($d in $domains) {
        $block += "0.0.0.0 $d"
        $block += ":: $d"
    }
    $block += $end
    Set-Content $hosts -Value ($lines + $block) -Encoding UTF8
    Write-Host "已封鎖：$($domains -join ', ')" -ForegroundColor Green
}

ipconfig /flushdns | Out-Null
Write-Host "DNS 快取已清除。"
