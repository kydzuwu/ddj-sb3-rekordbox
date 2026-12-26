# DDJ-SB3 for rekordbox - installer (run install.bat, it starts this as administrator)
#   -DryRun   only show what would be done, change nothing
param([switch]$DryRun)
$ErrorActionPreference = "Stop"
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$maps = Join-Path $here "mappings"
$installDir = Join-Path $env:LOCALAPPDATA "DDJ-SB3 bridge"
$oldLnk = Join-Path ([Environment]::GetFolderPath("Startup")) "DDJ-SB3 jog bridge.lnk"  # used by older versions
$lnkPath = Join-Path ([Environment]::GetFolderPath("Programs")) "DDJ-SB3 jog bridge.lnk"  # Start menu
$runKey = "HKCU:\Software\Microsoft\Windows\CurrentVersion\Run"
$stamp = Get-Date -Format "yyyy-MM-dd"

function Say($text, $color = "Gray") { Write-Host $text -ForegroundColor $color }
function Act($text, [scriptblock]$do) {
    if ($DryRun) { Say "  [dry run] $text" "DarkYellow" } else { Say "  $text"; & $do }
}
function Fail($text) {
    Say ""; Say $text "Red"; Say ""
    if (-not $DryRun) { Read-Host "Press Enter to close" | Out-Null }
    exit 1
}

Say "DDJ-SB3 for rekordbox - installer" "Cyan"
if ($DryRun) { Say "(dry run - nothing is changed)" "DarkYellow" }
Say ""

# ---------------------------------------------------------------- 1. rekordbox must be closed
# rekordbox rewrites its mapping files when it exits, which would undo the install
if (Get-Process rekordbox -ErrorAction SilentlyContinue) {
    Fail "rekordbox is running. Close rekordbox completely, then run install.bat again."
}

# ---------------------------------------------------------------- 2. Python
function Find-Pythonw {
    $candidates = @()
    foreach ($cmd in @("py", "python")) {
        try {
            $a = if ($cmd -eq "py") { @("-3", "-c", "import sys;print(sys.executable)") } else { @("-c", "import sys;print(sys.executable)") }
            $exe = (& $cmd @a 2>$null | Select-Object -First 1)
            if ($exe) { $candidates += $exe.Trim() }
        } catch { }
    }
    $candidates += Get-ChildItem "$env:LOCALAPPDATA\Programs\Python\Python3*\python.exe", "$env:ProgramFiles\Python3*\python.exe" -ErrorAction SilentlyContinue | ForEach-Object FullName
    foreach ($c in $candidates) {
        if ($c -like "*WindowsApps*") { continue }  # Microsoft Store stub, not a real Python
        $w = Join-Path (Split-Path $c) "pythonw.exe"
        if (Test-Path $w) { return $w }
    }
    return $null
}
$pythonw = Find-Pythonw
if (-not $pythonw) {
    Fail "Python 3 was not found. Install it from https://www.python.org/downloads/ (tick 'Add python.exe to PATH'), then run install.bat again."
}
Say "Python:    $pythonw" "Green"

# ---------------------------------------------------------------- 3. loopMIDI with a port called DDJ-SB2
$loopmidi = @("${env:ProgramFiles(x86)}\Tobias Erichsen\loopMIDI\loopMIDI.exe",
              "$env:ProgramFiles\Tobias Erichsen\loopMIDI\loopMIDI.exe") | Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $loopmidi) {
    Fail "loopMIDI was not found. Install it from https://www.tobias-erichsen.de/software/loopmidi.html, then run install.bat again."
}
Say "loopMIDI:  $loopmidi" "Green"

# ---------------------------------------------------------------- 4. rekordbox installs
$rekordboxes = @(Get-ChildItem "$env:ProgramFiles\Pioneer\rekordbox*\rekordbox.exe",
                               "$env:ProgramFiles\rekordbox\rekordbox*\rekordbox.exe" -ErrorAction SilentlyContinue)
if (-not $rekordboxes) { Fail "No rekordbox found in Program Files." }
$rb5 = @(); $rb67 = @()
foreach ($exe in $rekordboxes) {
    $dir = Split-Path $exe.FullName
    if (Test-Path (Join-Path $dir "MidiMappings")) { $rb67 += $dir } else { $rb5 += $dir }
}
foreach ($d in $rb5)  { Say "rekordbox: $d  (rekordbox 5)" "Green" }
foreach ($d in $rb67) { Say "rekordbox: $d  (rekordbox 6/7)" "Green" }
Say ""

# ---------------------------------------------------------------- 5. stop an old bridge
$old = Get-CimInstance Win32_Process -Filter "Name like 'python%'" | Where-Object { $_.CommandLine -like "*sb3_midi.py*" }
foreach ($p in $old) { Act "stopping running bridge (pid $($p.ProcessId))" { Stop-Process -Id $p.ProcessId -Force } }

Say "Installing:" "Cyan"

# loopMIDI port + autostart
$portKey = "HKCU:\Software\Tobias Erichsen\loopMIDI\Ports"
Act "loopMIDI port 'DDJ-SB2'" {
    New-Item -Path $portKey -Force | Out-Null
    New-ItemProperty -Path $portKey -Name "DDJ-SB2" -Value 1 -PropertyType DWord -Force | Out-Null
}
Act "loopMIDI starts with Windows" {
    New-ItemProperty -Path "HKCU:\Software\Microsoft\Windows\CurrentVersion\Run" -Name "loopMIDI" -Value $loopmidi -PropertyType String -Force | Out-Null
}
Act "restarting loopMIDI so it creates the port" {
    Get-Process loopMIDI -ErrorAction SilentlyContinue | Stop-Process -Force
    Start-Sleep -Seconds 1
    Start-Process $loopmidi
}

# bridge
Act "jog bridge -> $installDir" {
    New-Item -ItemType Directory -Path $installDir -Force | Out-Null
    Copy-Item (Join-Path $here "sb3_midi.py") $installDir -Force
}

# built-in DDJ-SB2 mappings -> jog-only (backups as .original, made only once)
function Patch($target, $source) {
    if (-not (Test-Path $target)) { return }
    Act "jog-only DDJ-SB2 mapping -> $target" {
        if (-not (Test-Path "$target.original")) { Copy-Item $target "$target.original" }
        Copy-Item $source $target -Force
    }
}
foreach ($d in $rb5) { Patch (Join-Path $d "DDJ-SB2.midi.csv") (Join-Path $maps "DDJ-SB2-jog-only-rekordbox5.midi.csv") }
foreach ($d in $rb67) {
    foreach ($n in @("DDJ-SB2.midi.csv", "DDJ-SB2 MIDI.midi.csv")) {
        Patch (Join-Path $d "MidiMappings\$n") (Join-Path $maps "DDJ-SB2-jog-only.midi.csv")
    }
}

# the DDJ-SB3 mapping itself (user mapping folders; an existing file is backed up)
function Put-Mapping($folder, $source) {
    $target = Join-Path $folder "DDJ-SB3.midi.csv"
    Act "DDJ-SB3 mapping -> $target" {
        New-Item -ItemType Directory -Path $folder -Force | Out-Null
        if ((Test-Path $target) -and -not (Test-Path "$target.bak-$stamp")) { Copy-Item $target "$target.bak-$stamp" }
        Copy-Item $source $target -Force
    }
}
if ($rb5)  { Put-Mapping (Join-Path $env:APPDATA "Pioneer\rekordbox") (Join-Path $maps "DDJ-SB3-rekordbox5.midi.csv") }
if ($rb67) { Put-Mapping (Join-Path $env:APPDATA "Pioneer\rekordbox6\MidiMappings") (Join-Path $maps "DDJ-SB3.midi.csv") }

# start with Windows (Run key - the same way loopMIDI starts) and a Start menu shortcut
$bridgeCmd = "`"$pythonw`" `"$installDir\sb3_midi.py`" bridge"
Act "start with Windows (Run key 'DDJ-SB3 jog bridge')" {
    New-ItemProperty -Path $runKey -Name "DDJ-SB3 jog bridge" -Value $bridgeCmd -PropertyType String -Force | Out-Null
}
if (Test-Path $oldLnk) { Act "removing old Startup-folder shortcut" { Remove-Item $oldLnk -Force } }
Act "Start menu shortcut -> $lnkPath" {
    $sh = New-Object -ComObject WScript.Shell
    $l = $sh.CreateShortcut($lnkPath)
    $l.TargetPath = $pythonw
    $l.Arguments = "`"$installDir\sb3_midi.py`" bridge"
    $l.WorkingDirectory = $installDir
    $l.Description = "DDJ-SB3 jog wheels for rekordbox"
    $l.Save()
}
# start it now (from the next login on, Windows starts it through the Run key)
Act "starting the jog bridge" {
    Start-Process -FilePath $pythonw -ArgumentList "`"$installDir\sb3_midi.py`" bridge" -WorkingDirectory $installDir
}

Say ""
Say "Done. Plug in the DDJ-SB3 and start rekordbox." "Green"
Say "If the jogs ever stop: open Start, type 'DDJ-SB3 jog bridge' and press Enter."
Say "Log file: $installDir\sb3_bridge.log"
Say ""
if (-not $DryRun) { Read-Host "Press Enter to close" | Out-Null }
