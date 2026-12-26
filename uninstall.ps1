# DDJ-SB3 for rekordbox - uninstaller (run uninstall.bat, it starts this as administrator)
#   -DryRun   only show what would be done, change nothing
param([switch]$DryRun)
$ErrorActionPreference = "Stop"
$installDir = Join-Path $env:LOCALAPPDATA "DDJ-SB3 bridge"
$lnkPath = Join-Path ([Environment]::GetFolderPath("Startup")) "DDJ-SB3 jog bridge.lnk"

function Say($text, $color = "Gray") { Write-Host $text -ForegroundColor $color }
function Act($text, [scriptblock]$do) {
    if ($DryRun) { Say "  [dry run] $text" "DarkYellow" } else { Say "  $text"; & $do }
}

Say "DDJ-SB3 for rekordbox - uninstaller" "Cyan"
if (Get-Process rekordbox -ErrorAction SilentlyContinue) {
    Say "rekordbox is running. Close it completely, then run uninstall.bat again." "Red"
    if (-not $DryRun) { Read-Host "Press Enter to close" | Out-Null }
    exit 1
}

$bridges = Get-CimInstance Win32_Process -Filter "Name like 'python%'" | Where-Object { $_.CommandLine -like "*sb3_midi.py*" }
foreach ($p in $bridges) { Act "stopping the jog bridge (pid $($p.ProcessId))" { Stop-Process -Id $p.ProcessId -Force } }
foreach ($l in @($lnkPath, (Join-Path ([Environment]::GetFolderPath("Programs")) "DDJ-SB3 jog bridge.lnk"))) {
    if (Test-Path $l) { Act "removing shortcut $l" { Remove-Item $l -Force } }
}
$runKey = "HKCU:\Software\Microsoft\Windows\CurrentVersion\Run"
if (Get-ItemProperty $runKey -Name "DDJ-SB3 jog bridge" -ErrorAction SilentlyContinue) {
    Act "removing autostart (Run key)" { Remove-ItemProperty $runKey -Name "DDJ-SB3 jog bridge" }
}
if (Test-Path $installDir) { Act "removing $installDir" { Remove-Item $installDir -Recurse -Force } }

# restore rekordbox's own DDJ-SB2 mappings
$originals = Get-ChildItem "$env:ProgramFiles\Pioneer\rekordbox*\DDJ-SB2*.midi.csv.original",
                           "$env:ProgramFiles\Pioneer\rekordbox*\MidiMappings\DDJ-SB2*.midi.csv.original",
                           "$env:ProgramFiles\rekordbox\rekordbox*\MidiMappings\DDJ-SB2*.midi.csv.original" -ErrorAction SilentlyContinue
foreach ($o in $originals) {
    $target = $o.FullName -replace "\.original$", ""
    Act "restoring $target" { Copy-Item $o.FullName $target -Force; Remove-Item $o.FullName -Force }
}

# remove the DDJ-SB3 user mappings
foreach ($f in @("$env:APPDATA\Pioneer\rekordbox\DDJ-SB3.midi.csv", "$env:APPDATA\Pioneer\rekordbox6\MidiMappings\DDJ-SB3.midi.csv")) {
    if (Test-Path $f) { Act "removing $f" { Remove-Item $f -Force } }
}

Say ""
Say "Uninstalled. loopMIDI was left installed; remove its 'DDJ-SB2' port in loopMIDI if you do not need it." "Green"
if (-not $DryRun) { Read-Host "Press Enter to close" | Out-Null }
