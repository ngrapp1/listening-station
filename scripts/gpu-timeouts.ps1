# Which GPU is timing out? (owner, 18 October 2026: GPU engine timeouts,
# LiveKernelEvent 141, daily since at least 2 October; Unreal crashes with
# DXGI_ERROR_DEVICE_RESET.) Lists the kernel's watchdog live dumps and, for
# each, the folder that holds it: AMD_WATCHDOG / AMD_REPORT_UM are written by
# AMD's own driver (a timeout on the R9700); a plain WATCHDOG dump alone is
# Windows' record. Both driver names appear inside every dump (loaded-module
# lists), so the folder, not the text, identifies the GPU.
# Needs an elevated PowerShell (the dump folder is admin-only).
#   powershell -ExecutionPolicy Bypass -File scripts\gpu-timeouts.ps1
$root = "C:\Windows\LiveKernelReports"
if (-not (Test-Path $root)) { "No $root"; exit }
$dumps = Get-ChildItem $root -Recurse -Filter *.dmp -ErrorAction Stop | Sort-Object LastWriteTime -Descending | Select-Object -First 30
"{0} dumps (newest 30 shown)" -f (Get-ChildItem $root -Recurse -Filter *.dmp).Count
foreach ($d in $dumps) {
    $who = if ($d.Directory.Name -like 'AMD_*') { 'AMD driver report (R9700)' } elseif ($d.Length -gt 1GB) { 'full kernel dump (large: delete when done)' } else { 'Windows watchdog' }
    "{0:yyyy-MM-dd HH:mm}  {1,-17} {2,12:N0} KB  {3}" -f $d.LastWriteTime, $d.Directory.Name, ($d.Length / 1KB), $who
}
"Episodes (dumps within 15 minutes grouped):"
$prev = $null
foreach ($d in ($dumps | Sort-Object LastWriteTime)) {
    if (-not $prev -or ($d.LastWriteTime - $prev).TotalMinutes -gt 15) { "  {0:yyyy-MM-dd HH:mm}" -f $d.LastWriteTime }
    $prev = $d.LastWriteTime
}
