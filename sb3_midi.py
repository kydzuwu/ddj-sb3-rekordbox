"""DDJ-SB3 MIDI helper for Windows (no extra packages, uses winmm via ctypes).

  python sb3_midi.py test [seconds]   listen to the SB3; sends the init SysEx halfway through
  python sb3_midi.py init             send the init SysEx once (wakes up the jog wheels)
  pythonw sb3_midi.py bridge          run only the jog bridge; it stays running in the background

Without the init SysEx the SB3 sends no jog wheel data at all. The SB3 driver is
multi-client, so this works while rekordbox has the ports open.

rekordbox ignores jog messages from controllers it does not officially support, so
the bridge copies the SB3's jog messages to a loopMIDI port named "DDJ-SB2" - the SB3's
predecessor, with the same 720-tick platter and the same jog messages, so rekordbox's jog
tuning matches. rekordbox's built-in DDJ-SB2 mapping is replaced by a jog-only one (no
outputs, so nothing echoes back through the loopback). Buttons and LEDs stay on the SB3
mapping.
"""
import ctypes
import ctypes.wintypes as wt
import os
import subprocess
import sys
import time
from collections import Counter

winmm = ctypes.WinDLL("winmm")
DEVICE = "DDJ-SB3"
INIT_SYSEX = bytes([0xF0, 0x00, 0x20, 0x7F, 0x03, 0x01, 0xF7])
CALLBACK_FUNCTION = 0x30000
MIM_DATA = 0x3C3
VIRTUAL = "DDJ-SB2"  # loopMIDI port name rekordbox accepts jogs from
JOG_CC = {0x1F, 0x21, 0x22, 0x23, 0x26}  # jog search, side, top (vinyl), top, shift+side
JOG_NOTES = {0x36, 0x67}  # jog touch, jog touch + shift
MODE_NOTES = {0x1B, 0x1E, 0x20, 0x22, 0x69, 0x6B, 0x6D, 0x6E}  # pad mode buttons (and with shift)
SAMPLER = 0x22  # mapped to Beat Jump; pressing it again flips beat jump page 1 / 2
PAGE_LEFT, PAGE_RIGHT = 0x70, 0x71  # notes sent to the virtual port (DDJ-SB2-rb7.midi.csv)
LOG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sb3_bridge.log")
LOOPMIDI_PATHS = [os.path.expandvars(r"%ProgramFiles(x86)%\Tobias Erichsen\loopMIDI\loopMIDI.exe"),
                  os.path.expandvars(r"%ProgramFiles%\Tobias Erichsen\loopMIDI\loopMIDI.exe")]
PATCH_MARKER = "SB3 jog"  # text in the jog-only DDJ-SB2 mappings installed by install.ps1


class MIDIINCAPS(ctypes.Structure):
    _fields_ = [("wMid", wt.WORD), ("wPid", wt.WORD), ("vDriverVersion", wt.UINT),
                ("szPname", wt.WCHAR * 32), ("dwSupport", wt.DWORD)]


class MIDIOUTCAPS(ctypes.Structure):
    _fields_ = [("wMid", wt.WORD), ("wPid", wt.WORD), ("vDriverVersion", wt.UINT),
                ("szPname", wt.WCHAR * 32), ("wTechnology", wt.WORD), ("wVoices", wt.WORD),
                ("wNotes", wt.WORD), ("wChannelMask", wt.WORD), ("dwSupport", wt.DWORD)]


class MIDIHDR(ctypes.Structure):
    pass


MIDIHDR._fields_ = [("lpData", ctypes.c_char_p), ("dwBufferLength", wt.DWORD),
                    ("dwBytesRecorded", wt.DWORD), ("dwUser", ctypes.c_size_t),
                    ("dwFlags", wt.DWORD), ("lpNext", ctypes.POINTER(MIDIHDR)),
                    ("reserved", ctypes.c_size_t), ("dwOffset", wt.DWORD),
                    ("dwReserved", ctypes.c_size_t * 8)]

MidiInProc = ctypes.WINFUNCTYPE(None, wt.HANDLE, wt.UINT, ctypes.c_size_t, ctypes.c_size_t, ctypes.c_size_t)


def find(count_fn, caps_fn, caps_type, required=True, name=DEVICE):
    for i in range(count_fn()):
        caps = caps_type()
        caps_fn(i, ctypes.byref(caps), ctypes.sizeof(caps))
        if name in caps.szPname:
            return i
    if required:
        sys.exit(f"{name} not found (is it plugged in?)")
    return None


def send_init():
    dev = find(winmm.midiOutGetNumDevs, winmm.midiOutGetDevCapsW, MIDIOUTCAPS)
    h = wt.HANDLE()
    err = winmm.midiOutOpen(ctypes.byref(h), dev, 0, 0, 0)
    if err:
        sys.exit(f"cannot open {DEVICE} output (error {err}) - close rekordbox first")
    buf = ctypes.create_string_buffer(INIT_SYSEX, len(INIT_SYSEX))
    hdr = MIDIHDR(lpData=ctypes.cast(buf, ctypes.c_char_p), dwBufferLength=len(INIT_SYSEX))
    winmm.midiOutPrepareHeader(h, ctypes.byref(hdr), ctypes.sizeof(hdr))
    winmm.midiOutLongMsg(h, ctypes.byref(hdr), ctypes.sizeof(hdr))
    time.sleep(0.2)
    winmm.midiOutUnprepareHeader(h, ctypes.byref(hdr), ctypes.sizeof(hdr))
    winmm.midiOutClose(h)
    print("init SysEx sent:", INIT_SYSEX.hex(" "))


def test(seconds):
    dev = find(winmm.midiInGetNumDevs, winmm.midiInGetDevCapsW, MIDIINCAPS)
    phase = ["before init"]
    seen = {"before init": Counter(), "after init": Counter()}

    @MidiInProc
    def on_msg(h, msg, inst, p1, p2):
        if msg == MIM_DATA:
            status, d1 = p1 & 0xFF, (p1 >> 8) & 0xFF
            seen[phase[0]][f"{status:02X}{d1:02X}"] += 1

    h = wt.HANDLE()
    err = winmm.midiInOpen(ctypes.byref(h), dev, on_msg, 0, CALLBACK_FUNCTION)
    if err:
        sys.exit(f"cannot open {DEVICE} input (error {err}) - close rekordbox first")
    winmm.midiInStart(h)
    print(f"Listening {seconds}s - keep spinning the LEFT jog wheel (top and side) the whole time")
    time.sleep(seconds / 2)
    send_init()
    phase[0] = "after init"
    time.sleep(seconds / 2)
    winmm.midiInStop(h)
    winmm.midiInClose(h)
    for name, c in seen.items():
        print(f"\n{name}: {sum(c.values())} messages")
        for addr, n in c.most_common(15):
            print(f"  {addr}  x{n}")


def log(text):
    with open(LOG, "a") as f:
        f.write(time.strftime("%H:%M:%S ") + text + "\n")


def is_jog(p1):
    status, d1 = p1 & 0xFF, (p1 >> 8) & 0xFF
    if status in (0xB0, 0xB1):
        return d1 in JOG_CC
    return status in (0x90, 0x91) and d1 in JOG_NOTES


class JogBridge:
    """Copies SB3 jog messages to the virtual DDJ-SB2 port, straight from the MIDI
    callback so no extra delay is added."""

    def __init__(self):
        self.hin = self.hout = None
        self.mode = [None] * 16  # last pad mode button pressed, per deck channel
        self.page2 = [False] * 16  # beat jump page 2 active, per deck channel
        self.cb = MidiInProc(self._on_msg)  # keep a reference so it is not garbage collected

    def _on_msg(self, h, msg, inst, p1, p2):
        if msg != MIM_DATA or self.hout is None:
            return
        if is_jog(p1):
            winmm.midiOutShortMsg(self.hout, p1 & 0xFFFFFF)
            return
        status, d1, d2 = p1 & 0xFF, (p1 >> 8) & 0xFF, (p1 >> 16) & 0xFF
        if status & 0xF0 == 0x90 and d2 and d1 in MODE_NOTES:
            ch = status & 0x0F
            if d1 == SAMPLER and self.mode[ch] == SAMPLER:
                # rekordbox has no page toggle, only page left / right (halve / double the range)
                self.page2[ch] = not self.page2[ch]
                note = PAGE_RIGHT if self.page2[ch] else PAGE_LEFT
                winmm.midiOutShortMsg(self.hout, 0x90 | ch | note << 8 | 0x7F << 16)
                winmm.midiOutShortMsg(self.hout, 0x90 | ch | note << 8)
            self.mode[ch] = d1

    def open(self):
        vdev = find(winmm.midiOutGetNumDevs, winmm.midiOutGetDevCapsW, MIDIOUTCAPS, False, VIRTUAL)
        idev = find(winmm.midiInGetNumDevs, winmm.midiInGetDevCapsW, MIDIINCAPS, False)
        if vdev is None or idev is None:
            return False
        hout, hin = wt.HANDLE(), wt.HANDLE()
        if winmm.midiOutOpen(ctypes.byref(hout), vdev, 0, 0, 0):
            return False
        if winmm.midiInOpen(ctypes.byref(hin), idev, self.cb, 0, CALLBACK_FUNCTION):
            winmm.midiOutClose(hout)
            return False
        self.hout, self.hin = hout, hin
        winmm.midiInStart(hin)
        log("jog bridge open")
        return True

    def close(self):
        if self.hin is not None:
            winmm.midiInStop(self.hin)
            winmm.midiInClose(self.hin)
        if self.hout is not None:
            winmm.midiOutClose(self.hout)
        self.hin = self.hout = None


def rekordbox_paths():
    """Full paths of all running rekordbox.exe processes (rekordbox 5, 6 and 7 share the name)."""
    kernel32, psapi = ctypes.WinDLL("kernel32"), ctypes.WinDLL("psapi")
    kernel32.OpenProcess.restype = wt.HANDLE
    pids = (wt.DWORD * 4096)()
    needed = wt.DWORD()
    psapi.EnumProcesses(pids, ctypes.sizeof(pids), ctypes.byref(needed))
    paths = []
    for pid in pids[:needed.value // ctypes.sizeof(wt.DWORD)]:
        h = kernel32.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            continue
        buf = ctypes.create_unicode_buffer(1024)
        size = wt.DWORD(len(buf))
        if kernel32.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(size)):
            if buf.value.lower().endswith("\\rekordbox.exe"):
                paths.append(buf.value)
        kernel32.CloseHandle(h)
    return paths


def rekordbox_running():
    return bool(rekordbox_paths())


_patched = {}


def is_patched(exe):
    """True if this rekordbox install got the jog-only DDJ-SB2 mapping from install.ps1.
    Forwarding to a rekordbox with the stock DDJ-SB2 mapping would make it echo its LED
    messages back through loopMIDI, so the bridge stays closed for those."""
    key = os.path.normcase(exe)
    if key not in _patched:
        folder = os.path.dirname(exe)
        ok = False
        for f in (os.path.join(folder, "MidiMappings", "DDJ-SB2.midi.csv"),  # rekordbox 6 / 7
                  os.path.join(folder, "DDJ-SB2.midi.csv")):                 # rekordbox 5
            try:
                with open(f, encoding="utf-8", errors="ignore") as fh:
                    if PATCH_MARKER in fh.read():
                        ok = True
                        break
            except OSError:
                pass
        _patched[key] = ok
        log(f"rekordbox found: {exe} ({'patched' if ok else 'NOT patched - run install.bat'})")
    return _patched[key]


def single_instance():
    """Two bridges would send every jog tick twice, so only one may run."""
    kernel32 = ctypes.WinDLL("kernel32")
    single_instance.mutex = kernel32.CreateMutexW(None, False, "DDJ-SB3-jog-bridge")
    return kernel32.GetLastError() != 183  # ERROR_ALREADY_EXISTS


def restart_loopmidi():
    """loopMIDI sometimes starts at login without creating its saved ports; a restart fixes it."""
    subprocess.run(["taskkill", "/IM", "loopMIDI.exe", "/F"], capture_output=True, creationflags=0x08000000)
    time.sleep(2)
    for exe in LOOPMIDI_PATHS:
        if os.path.exists(exe):
            subprocess.Popen([exe])
            return
    log("loopMIDI.exe not found - install loopMIDI")


def bridge_forever():
    """Runs in the background no matter how rekordbox is started: keeps the jog bridge
    connected while the SB3 is plugged in and a patched rekordbox is running,
    and sends the init SysEx when the SB3 appears and again 20 s after each rekordbox
    start (once rekordbox has opened the ports). Restarts loopMIDI if its port is missing."""
    if not single_instance():
        log("bridge already running, not starting a second one")
        return
    log("bridge started")
    bridge = JogBridge()
    present, rb_was_running, init_due = False, False, None
    port_missing_since = None
    last_tick = time.time()
    while True:
        try:
            port_missing_since, present, rb_was_running, init_due, last_tick = bridge_round(
                bridge, port_missing_since, present, rb_was_running, init_due, last_tick)
        except Exception:
            import traceback
            log("error: " + traceback.format_exc().replace("\n", " | "))
            bridge.close()
        time.sleep(2)


def bridge_round(bridge, port_missing_since, present, rb_was_running, init_due, last_tick):
    """One check of the background loop; returns the updated state."""
    if time.time() - last_tick > 30:
        # the PC slept: the SB3 was reset, so reconnect and wake it up again
        log("resumed from sleep - reconnecting")
        bridge.close()
        present = False
    last_tick = time.time()
    if find(winmm.midiOutGetNumDevs, winmm.midiOutGetDevCapsW, MIDIOUTCAPS, False, VIRTUAL) is None:
        port_missing_since = port_missing_since or time.time()
        if time.time() - port_missing_since >= 30:  # give loopMIDI time to start after login
            log(f"no '{VIRTUAL}' port - restarting loopMIDI")
            restart_loopmidi()
            port_missing_since = time.time()  # wait another 30 s before trying again
    else:
        port_missing_since = None
    now_present = find(winmm.midiOutGetNumDevs, winmm.midiOutGetDevCapsW, MIDIOUTCAPS, False) is not None
    paths = rekordbox_paths()
    rb = bool(paths)
    patched_rb = any(is_patched(p) for p in paths)
    if rb and not rb_was_running:
        init_due = time.time() + 20
        bridge.close()  # fresh handles for each rekordbox start
    if bridge.hin is not None and not (now_present and patched_rb):
        bridge.close()
        log("jog bridge closed (SB3 gone)" if not now_present else "jog bridge closed (no patched rekordbox running)")
    if now_present and patched_rb and bridge.hin is None:
        bridge.open()  # virtual port missing or SB3 busy: retried next round
    if now_present and not present:
        init_due = time.time() + 3
    if now_present and init_due and time.time() >= init_due:
        try:
            send_init()
        except SystemExit:
            pass
        init_due = None
    present, rb_was_running = now_present, rb
    return port_missing_since, present, rb_was_running, init_due, last_tick


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "test"
    if cmd == "init":
        send_init()
    elif cmd == "bridge":
        bridge_forever()
    else:
        test(float(sys.argv[2]) if len(sys.argv) > 2 else 20)
