param(
  [Parameter(Mandatory=$true)][string]$Deploy,
  [Parameter(Mandatory=$true)][string]$Name,
  [ValidateSet('off','2x')][string]$FG = 'off',
  [int]$SampleSec = 120,
  [int]$SettleSec = 30,
  [int]$MaxWaitSec = 1500,
  [string]$SaveId = '7952987A',
  [long]$WorldBytes = 4000000000
)

$ErrorActionPreference = 'Continue'
$game  = 'D:\GTA6.CYBERLEEK\GTA6.Xbox.v1.0.2.1-CYBERLEEK\game_scarlett_master.exe'
$bench = 'D:\GTA6.CYBERLEEK\build\v070test\bench'
$shots = 'D:\GTA6.CYBERLEEK\build\v070test\shots'
$tmp   = 'D:\GTA6.CYBERLEEK\build\tmp'
New-Item -ItemType Directory -Force -Path $bench, $shots | Out-Null

$csv  = Join-Path $bench "$Name.csv"
$cpu  = Join-Path $bench "$Name.cpu.csv"
$runTxt = Join-Path $bench "$Name.run.txt"
Remove-Item -LiteralPath $csv -ErrorAction SilentlyContinue
Remove-Item -LiteralPath $cpu -ErrorAction SilentlyContinue
Remove-Item -LiteralPath $runTxt -ErrorAction SilentlyContinue

$ini = Join-Path $Deploy "data\$SaveId\settings.ini"
$text = Get-Content $ini -Raw
$text = [regex]::Replace($text, '(?m)^frame_generation\s*=.*$', "frame_generation = $FG")
Set-Content -Path $ini -Value $text -NoNewline -Encoding utf8

$env:LARP_BENCH_CSV         = $csv
$env:LARP_BENCH_CPU         = '1'
$env:LARP_FRAME_GENERATION  = $FG
$env:LARP_LAZY_PIPELINES    = '1'
$env:LARP_NO_HOLD           = '1'
$env:LARP_LANGUAGE          = 'zh-CN'
$env:LARP_RESOLUTION        = '1280x720'
$env:LARP_DISPLAY_MODE      = 'windowed'

function Say($m) { $m | Tee-Object -FilePath $runTxt -Append }

$launchLog = Join-Path $bench "$Name.launch.log"
Remove-Item -LiteralPath $launchLog -ErrorAction SilentlyContinue
$args = @('-NoProfile','-ExecutionPolicy','Bypass','-File', (Join-Path $Deploy 'Launch-LARP-Bench.ps1'),
  '-GameExe',$game,'-Adapter','V100','-CardBudget','14848','-Resolution','1280x720','-DisplayMode','windowed')
$launcher = Start-Process -FilePath 'powershell.exe' -ArgumentList $args -WorkingDirectory $Deploy `
  -RedirectStandardOutput $launchLog -RedirectStandardError (Join-Path $bench "$Name.launch.err") -WindowStyle Hidden -PassThru
Say "[$Name] launcher_pid=$($launcher.Id) csv=$csv fg=$FG"

$sw = [Diagnostics.Stopwatch]::StartNew()
$inWorld = $false
$worldAt = 0.0
$lastEnter = -999.0
$enterCount = 0
$lastVram = 0
while ($sw.Elapsed.TotalSeconds -lt $MaxWaitSec) {
  $p = Get-Process vodka -ErrorAction SilentlyContinue
  if (-not $p) {
    if ($sw.Elapsed.TotalSeconds -gt 20) { Say "[$Name] vodka gone at $([int]$sw.Elapsed.TotalSeconds)s"; break }
    Start-Sleep -Seconds 3; continue
  }
  $line = (Get-Content -LiteralPath $csv -Tail 1 -ErrorAction SilentlyContinue)
  if ($line) {
    $parts = $line -split ','
    if ($parts.Count -gt 10 -and $parts[1] -match '^\d+$') {
      $hdr = (Get-Content -LiteralPath $csv -TotalCount 1)
      $cols = $hdr -split ','
      $idx = [array]::IndexOf($cols, 'local_used_bytes')
      if ($idx -ge 0 -and $parts[$idx] -match '^\d+$') { $lastVram = [long]$parts[$idx] }
    }
  }
  if (-not $inWorld -and $lastVram -gt $WorldBytes) {
    $inWorld = $true; $worldAt = $sw.Elapsed.TotalSeconds
    Say "[$Name] world loaded at $([int]$worldAt)s vram=$([math]::Round($lastVram/1MB))MB title=$($p.MainWindowTitle)"
  }
  if ($inWorld) {
    if (($sw.Elapsed.TotalSeconds - $worldAt) -ge ($SettleSec + $SampleSec)) { break }
  } else {
    $t = $sw.Elapsed.TotalSeconds
    if ($t -ge 45 -and ($t - $lastEnter) -ge 30) {
      $lastEnter = $t; $enterCount++
      Say "[$Name] press enter #$enterCount at $([int]$t)s vram=$([math]::Round($lastVram/1MB))MB title=$($p.MainWindowTitle)"
      & powershell.exe -NoProfile -ExecutionPolicy Bypass -File (Join-Path $tmp 'focus.ps1') -Keys 'enter' -WaitSec 3 | Out-Null
    }
  }
  Start-Sleep -Seconds 4
}

Say "[$Name] sampling done at $([int]$sw.Elapsed.TotalSeconds)s inWorld=$inWorld vram=$([math]::Round($lastVram/1MB))MB"
& powershell.exe -NoProfile -ExecutionPolicy Bypass -File (Join-Path $tmp 'focus.ps1') -WaitSec 1 -Shot (Join-Path $shots "$Name.png") | Out-Null

Stop-Process -Name vodka -Force -ErrorAction SilentlyContinue
Start-Sleep -Seconds 5
Stop-Process -Id $launcher.Id -Force -ErrorAction SilentlyContinue
Say "[$Name] stopped"
