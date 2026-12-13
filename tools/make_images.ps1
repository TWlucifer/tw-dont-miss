# 用 Chrome 無頭模式把 tools/og.html、tools/logo.html 轉成 static/og.png、static/logo.png
# 只有改設計時才需要重新跑：powershell -ExecutionPolicy Bypass -File tools\make_images.ps1
$root = Split-Path -Parent $PSScriptRoot
$chrome = @("$env:ProgramFiles\Google\Chrome\Application\chrome.exe", "${env:ProgramFiles(x86)}\Microsoft\Edge\Application\msedge.exe") | Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $chrome) { throw 'Chrome or Edge not found' }
$profile = Join-Path $env:TEMP 'dm-og-profile'
foreach ($job in @(@{src='og.html'; out='og.png'; size='1200,630'}, @{src='logo.html'; out='logo.png'; size='512,512'})) {
  $src = 'file:///' + ((Join-Path $PSScriptRoot $job.src) -replace '\\', '/')
  $out = Join-Path $root ('static\' + $job.out)
  & $chrome --headless=new --disable-gpu --hide-scrollbars --user-data-dir="$profile" --virtual-time-budget=3000 --window-size=$($job.size) --screenshot="$out" $src 2>$null | Out-Null
  Write-Output ("{0}: {1} bytes" -f $job.out, (Get-Item $out).Length)
}
