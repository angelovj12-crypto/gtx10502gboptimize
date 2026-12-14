param([string]$Keys = "", [int]$DelayMs = 250, [int]$WaitSec = 3, [string]$Shot = "")
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
Add-Type -Namespace U -Name W -MemberDefinition @'
[DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
[DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h,int c);
[DllImport("user32.dll")] public static extern bool IsIconic(IntPtr h);
[DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
[DllImport("user32.dll")] public static extern bool SetCursorPos(int x,int y);
[DllImport("user32.dll")] public static extern void mouse_event(uint f,uint dx,uint dy,uint d,IntPtr e);
[DllImport("user32.dll")] public static extern void keybd_event(byte vk,byte sc,uint f,IntPtr e);
public struct RECT { public int Left,Top,Right,Bottom; }
'@
$proc = Get-Process vodka -ErrorAction SilentlyContinue
if (-not $proc) { Write-Output "NO VODKA"; exit 1 }
$h = $proc.MainWindowHandle
Write-Output ("hwnd=" + $h + " iconic=" + [U.W]::IsIconic($h))
if ([U.W]::IsIconic($h)) { [U.W]::ShowWindow($h, 9) | Out-Null; Start-Sleep -Milliseconds 600 }
$sh = New-Object -ComObject WScript.Shell
try { $sh.AppActivate($proc.Id) | Out-Null } catch { }
Start-Sleep -Milliseconds 300
[U.W]::ShowWindow($h, 5) | Out-Null
[U.W]::SetForegroundWindow($h) | Out-Null
Start-Sleep -Milliseconds 500
$r = New-Object U.W+RECT
[U.W]::GetWindowRect($h, [ref]$r) | Out-Null
Write-Output ("rect=" + $r.Left + "," + $r.Top + "," + $r.Right + "," + $r.Bottom)
$cx = [int](($r.Left + $r.Right) / 2); $cy = [int](($r.Top + $r.Bottom) / 2)
[U.W]::SetCursorPos($cx, $cy) | Out-Null
Start-Sleep -Milliseconds 150
[U.W]::mouse_event(0x0002, 0, 0, 0, [IntPtr]::Zero)
[U.W]::mouse_event(0x0004, 0, 0, 0, [IntPtr]::Zero)
Start-Sleep -Milliseconds 300
$map = @{ 'enter'=0x0D; 'esc'=0x1B; 'up'=0x26; 'down'=0x28; 'left'=0x25; 'right'=0x27; 'space'=0x20; 'tab'=0x09; 'f7'=0x76; 'f9'=0x78; 'f10'=0x79; 'w'=0x57; 'a'=0x41; 's'=0x53; 'd'=0x44; 'e'=0x45 }
foreach ($t in ($Keys -split '\s+' | Where-Object { $_ -ne "" })) {
  $rep = 1
  if ($t -match '^(\w+)\*(\d+)$') { $t = $Matches[1]; $rep = [int]$Matches[2] }
  if (-not $map.ContainsKey($t.ToLower())) { Write-Output "unknown $t"; continue }
  $vk = [byte]$map[$t.ToLower()]
  for ($i=0; $i -lt $rep; $i++) {
    [U.W]::keybd_event($vk, 0, 0, [IntPtr]::Zero); Start-Sleep -Milliseconds 60
    [U.W]::keybd_event($vk, 0, 2, [IntPtr]::Zero); Start-Sleep -Milliseconds $DelayMs
  }
}
Start-Sleep -Seconds $WaitSec
Write-Output ("TITLE: " + (Get-Process vodka).MainWindowTitle)
if ($Shot -ne "") {
  $vs = [System.Windows.Forms.SystemInformation]::VirtualScreen
  $bmp = New-Object System.Drawing.Bitmap $vs.Width, $vs.Height
  $g = [System.Drawing.Graphics]::FromImage($bmp)
  $g.CopyFromScreen($vs.Location, [System.Drawing.Point]::Empty, $vs.Size)
  $bmp.Save($Shot, [System.Drawing.Imaging.ImageFormat]::Png)
  $g.Dispose(); $bmp.Dispose()
  Write-Output ("SHOT: " + $Shot)
}
