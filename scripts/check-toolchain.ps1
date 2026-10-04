# Confirms the Windows toolchain for Listening Station (CLAUDE.md "First task").
# Run from the repo root in PowerShell:   powershell -ExecutionPolicy Bypass -File scripts\check-toolchain.ps1

$ErrorActionPreference = "SilentlyContinue"
$fail = 0

function Report($name, $ok, $detail, $fix) {
    if ($ok) { Write-Host ("PASS  {0,-22} {1}" -f $name, $detail) -ForegroundColor Green }
    else {
        Write-Host ("FAIL  {0,-22} {1}" -f $name, $detail) -ForegroundColor Red
        if ($fix) { Write-Host ("      fix: {0}" -f $fix) }
        $script:fail++
    }
}

# Rust (MSVC host toolchain)
$rustc = (rustc --version) 2>$null
$host_ = ((rustc -vV) | Select-String "^host:").ToString()
Report "Rust" ($rustc -and $host_ -match "msvc") "$rustc ($host_)" "winget install Rustlang.Rustup; then: rustup default stable-x86_64-pc-windows-msvc"

# MSVC C++ build tools (linker)
$vswhere = "${env:ProgramFiles(x86)}\Microsoft Visual Studio\Installer\vswhere.exe"
$vc = if (Test-Path $vswhere) { & $vswhere -latest -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property displayName } else { $null }
Report "MSVC build tools" ([bool]$vc) "$vc" "winget install Microsoft.VisualStudio.2022.BuildTools --override `"--add Microsoft.VisualStudio.Workload.VCTools --includeRecommended --passive`""

# Node
$node = (node --version) 2>$null
$major = if ($node) { [int]($node.TrimStart("v").Split(".")[0]) } else { 0 }
Report "Node.js (>= 20)" ($major -ge 20) "$node" "winget install OpenJS.NodeJS.LTS"

# WebView2 runtime (Evergreen; ships with Windows 11)
$guid = "{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}"
$wv = $null
foreach ($k in @("HKLM:\SOFTWARE\WOW6432Node\Microsoft\EdgeUpdate\Clients\$guid", "HKLM:\SOFTWARE\Microsoft\EdgeUpdate\Clients\$guid", "HKCU:\Software\Microsoft\EdgeUpdate\Clients\$guid")) {
    $v = (Get-ItemProperty -Path $k -Name pv).pv
    if ($v -and $v -ne "0.0.0.0") { $wv = $v; break }
}
Report "WebView2 runtime" ([bool]$wv) "$wv" "https://developer.microsoft.com/microsoft-edge/webview2/ (Evergreen Bootstrapper)"

# Tauri CLI (installed per project by npm install)
$tauri = (npx --no-install tauri --version) 2>$null
Report "Tauri CLI" ($tauri -match "tauri-cli") "$tauri" "npm install   (in the repo root)"

# Audio device format, for the 'locked' signal path (reported, not required)
Write-Host ""
Write-Host "Before the first run (CLAUDE.md):"
Write-Host "  - Spotify: Settings > Playback > Normalize volume OFF; Spotify volume 100 %"
Write-Host "  - Sound settings > output device > Properties > Format: 44.1 kHz / 24-bit"
Write-Host "  - TV: Game mode, motion smoothing off, 120 Hz if the HDMI link carries it at 4K"

if ($fail) { Write-Host "`n$fail check(s) failed." -ForegroundColor Red; exit 1 }
Write-Host "`nToolchain OK." -ForegroundColor Green
