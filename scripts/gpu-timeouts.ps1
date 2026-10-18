# Which GPU is timing out? (owner, 18 October 2026: GPU engine timeouts,
# LiveKernelEvent 141, daily since at least 2 October; Unreal crashes with
# DXGI_ERROR_DEVICE_RESET.) Lists the kernel's watchdog live dumps and, for
# each, the display driver named inside it (amdkmdag = AMD R9700, igdkmd =
# Intel Arc). Needs an elevated PowerShell (the dump folder is admin-only).
#   powershell -ExecutionPolicy Bypass -File scripts\gpu-timeouts.ps1
$root = "C:\Windows\LiveKernelReports"
if (-not (Test-Path $root)) { "No $root"; exit }
$dumps = Get-ChildItem $root -Recurse -Filter *.dmp -ErrorAction Stop | Sort-Object LastWriteTime -Descending | Select-Object -First 30
"{0} dumps (newest 30 shown)" -f (Get-ChildItem $root -Recurse -Filter *.dmp).Count
foreach ($d in $dumps) {
    $bytes = [System.IO.File]::ReadAllBytes($d.FullName)
    $text = [System.Text.Encoding]::ASCII.GetString($bytes) + [System.Text.Encoding]::Unicode.GetString($bytes)
    $who = @()
    if ($text -match 'amdkmdag') { $who += 'AMD (amdkmdag)' }
    if ($text -match 'igdkmd') { $who += 'Intel Arc (igdkmd)' }
    if (-not $who) { $who = @('unknown') }
    "{0:yyyy-MM-dd HH:mm}  {1,-10} {2,8:N0} KB  {3}" -f $d.LastWriteTime, $d.Directory.Name, ($d.Length / 1KB), ($who -join ', ')
}
