"""Generate a rekordbox 5 MIDI mapping (DDJ-SB3.midi.csv) for the Pioneer DDJ-SB3.

MIDI addresses come from the official "DDJ-SB3 List of MIDI messages ver. 1.01".
Row format follows the mappings shipped with rekordbox 5.8.7 (DDJ-SB2 / DDJ-400 / DDJ-SR).

Usage: python make_sb3_mapping.py [output_path] [--rb5]

  default  rekordbox 6/7: SAMPLER button = Beat Jump (press it again for page 1 / 2)
  --rb5    rekordbox 5:   SAMPLER button = Sampler
"""
import sys

RB5 = "--rb5" in sys.argv
args = [a for a in sys.argv[1:] if a != "--rb5"]

DECK = "0,1,2,3"     # deck channels 1-4  (0x90..0x93 / 0xB0..0xB3)
PADCH = "7,8,9,10"   # performance pad channels (0x97..0x9A)
NONE4 = ",,,"

rows = []


def row(func, label, typ, inp, ins=NONE4, out="", outs=NONE4, opt="", comment=""):
    rows.append(f"{func},{label},{typ},{inp},{ins},{out},{outs},{opt},{comment}")


def deck_btn(func, label, addr, opt="", comment="", led=True):
    row(func, label, "Button", addr, DECK, addr if led else "", DECK if led else NONE4, opt, comment)


def section(title):
    rows.append(",,,,,,,,,,,,,,")
    rows.append(f"# {title},,,,,,,,,,,,,,")


rows.append("@file,1,DDJ-SB3")
rows.append("#name,function,type,input,deck1,deck2,deck3,deck4,output,deck1,deck2,deck3,deck4,option,comment")

# ---------------------------------------------------------------- Browser
section("Browser")
row("Browse", "Browse", "Rotary", "B640", comment="Browse (track/folder select)")
row("Zoom", "Browse+Shift", "Rotary", "B664", comment="Waveform zoom")
row("Forward", "Browse+Press", "Button", "9641", comment="Library forward (folder open)")
row("Back", "Browse+Press+Shift", "Button", "9642", comment="Library back (folder close)")
row("Load", "Load", "Button", "", "9646,9647,9648,9649", comment="Load to deck / instant double (double click)")
row("SortBPM", "Load1+Shift", "Button", "9658", comment="Sort by BPM")
row("SortARTIST", "Load2+Shift", "Button", "9659", comment="Sort by ARTIST")
row("SortBPM", "Load3+Shift", "Button", "9660", comment="Sort by BPM")
row("SortARTIST", "Load4+Shift", "Button", "9661", comment="Sort by ARTIST")

# ---------------------------------------------------------------- Deck
section("Deck")
deck_btn("PlayPause", "PlayPause", "900B", "Fast;Priority=50", "Play/Pause")
deck_btn("PlayPause", "PlayPause+Shift", "9047", "Fast;Priority=50", "Play/Pause")
deck_btn("Cue", "Cue", "900C", "Fast;Priority=50", "Cue set / back cue")
deck_btn("JumpToTrackStart", "Cue+Shift", "9048", "Fast;Priority=50", "Jump to track start")
deck_btn("Sync", "Sync", "9058", "Blink=600", "Beat sync on/off")
deck_btn("Master", "Sync+Shift", "905C", "", "Master on/off")
deck_btn("MasterTempo", "KeyLock", "901A", "", "Master tempo (key lock) on/off")
deck_btn("TempoRange", "KeyLock+Shift", "9060", "", "Tempo range")
deck_btn("Vinyl", "Vinyl", "9017", "", "Vinyl mode on/off (jog scratch)")
deck_btn("Slip", "Vinyl+Shift", "9040", "", "Slip mode on/off")
row("DeckState", "DeckState", "Button", "9072", DECK, opt="RO", comment="DECK 1/3 - 2/4 select state")
for ch in "0123":
    row("Shift", "Shift", "Button", f"9{ch}3F", opt="RO", comment="Shift")
rows.append(",,,,,,,,,,,,,,")
row("JogScratch", "JogScratch", "JogRotate", "B022", DECK, opt="RO", comment="Jog top (vinyl on) - scratch")
row("JogPitchBend", "JogPitchBend", "JogRotate", "B023", DECK, opt="RO", comment="Jog top (vinyl off) - pitch bend")
row("JogSearch", "JogSearch", "Difference", "B01F", DECK, opt="RO", comment="Shift + jog top - fast search")
row("JogTouch", "JogTouch", "JogTouch", "9036", DECK, opt="RO", comment="Jog touch")
row("JogTouch", "JogTouch+Shift", "JogTouch", "9067", DECK, opt="RO", comment="Jog touch (shift)")
row("WheelPitchBend", "WheelPitchBend", "JogRotate", "B021", DECK, opt="RO", comment="Jog side - pitch bend")
row("WheelSearch", "WheelSearch", "JogRotate", "B026", DECK, opt="RO", comment="Shift + jog side - search")
rows.append(",,,,,,,,,,,,,,")
row("TempoSlider", "TempoSlider", "KnobSliderHiRes", "B000", DECK, opt="Fast", comment="Tempo")
row("TempoSlider", "TempoSlider+Shift", "KnobSliderHiRes", "B005", DECK, opt="Fast", comment="Tempo (shift)")
rows.append(",,,,,,,,,,,,,,")
deck_btn("AutoLoop", "AutoLoop", "9014", "", "Auto beat loop on/off")
deck_btn("ActiveLoop", "AutoLoop+Shift", "9050", "", "Loop active / reloop")
# FLX4 style: IN / OUT set (and, while a loop plays, adjust) the loop points; Shift = 1/2X / 2X
deck_btn("LoopIn", "LoopIn", "9012", "Fast", "Loop in / loop in adjust")
deck_btn("LoopHalf", "LoopIn+Shift", "9061", "Fast", "Loop 1/2X")
deck_btn("LoopOut", "LoopOut", "9013", "Fast", "Loop out / loop out adjust")
deck_btn("LoopDouble", "LoopOut+Shift", "9062", "Fast", "Loop 2X")

# ---------------------------------------------------------------- Mixer
section("Mixer")
row("Gain", "Trim", "KnobSliderHiRes", "B004", DECK, opt="Fast", comment="Trim")
row("EQHigh", "EQHigh", "KnobSliderHiRes", "B007", DECK, opt="Fast", comment="EQ High")
row("EQMid", "EQMid", "KnobSliderHiRes", "B00B", DECK, opt="Fast", comment="EQ Mid")
row("EQLow", "EQLow", "KnobSliderHiRes", "B00F", DECK, opt="Fast", comment="EQ Low")
row("ChannelFader", "ChannelFader", "KnobSliderHiRes", "B013", DECK, comment="Channel fader")
row("ChannelFaderStartPlay", "ChannelFaderStartPlay", "Button", "9066", DECK, opt="RO", comment="Fader start (PLAY)")
row("ChannelFaderStartCue", "ChannelFaderStartCue", "Button", "9052", DECK, opt="RO", comment="Fader start (CUE)")
row("CrossFader", "CrossFader", "KnobSliderHiRes", "B61F", opt="Fast", comment="Crossfader")
row("CFXParameterCH1", "Filter CH1", "KnobSliderHiRes", "B617", opt="Fast", comment="CH1 Filter (Color FX)")
row("CFXParameterCH2", "Filter CH2", "KnobSliderHiRes", "B618", opt="Fast", comment="CH2 Filter (Color FX)")
deck_btn("HeadphoneCue", "HeadphoneCue", "9054", "", "Headphone CUE on/off")
deck_btn("TapBpm", "HeadphoneCue+Shift", "9068", "", "TAP BPM")
row("MasterCue", "MasterCue", "Button", "965B", out="965B", comment="Master CUE")
row("MasterLevel", "", "KnobSliderHiRes", "B608", comment="Hardware master level - no function assigned")
row("HeadphonesVolume", "", "KnobSliderHiRes", "B60D", comment="Hardware headphone level - no function assigned")
row("ChannelLevel", "ChannelLevel", "Indicator", "", out="B002", outs=DECK, opt="RO;Priority=50", comment="Channel level meter")

# ---------------------------------------------------------------- Effect
section("Effect")
for unit in (1, 2):
    ch = 3 + unit  # FX1 = channel 5 (0x94), FX2 = channel 6 (0x95)
    for slot, (cc, note, shift_note) in enumerate((("02", "47", "63"), ("04", "48", "64"), ("06", "49", "65")), 1):
        row(f"FX{unit}-{slot}", f"FX{unit}Level", "KnobSliderHiRes", f"B{ch}{cc}",
            comment=f"FX{unit} level knob -> slot {slot} depth")
        row(f"FX{unit}-{slot}On", f"FX{unit}-{slot}On", "Button", f"9{ch}{note}", out=f"9{ch}{note}",
            comment=f"FX{unit}-{slot} on/off")
        row(f"FX{unit}-{slot}Select", f"FX{unit}-{slot}On+Shift", "Button", f"9{ch}{shift_note}", out=f"9{ch}{shift_note}",
            comment=f"FX{unit}-{slot} effect select")
    row(f"FX{unit}BeatUpDown", f"FX{unit}Level+Shift", "KnobSliderHiRes", f"B{ch}12", comment=f"Shift + FX{unit} level knob -> beat")
    rows.append(",,,,,,,,,,,,,,")

# ---------------------------------------------------------------- Pad mode buttons
section("Pad mode")
# SB3 button (note)                    -> rekordbox pad mode
deck_btn("HotCue", "HotCueMode", "901B", "Fast", "HOT CUE -> Hot Cue")
deck_btn("BeatJump", "HotCueMode+Shift", "9069", "Fast", "Shift+HOT CUE (BEAT JUMP) -> Beat Jump")
deck_btn("PadFx1", "FadeMixMode", "901E", "Fast", "FADE MIX (FX FADE) -> Pad FX 1")
deck_btn("BeatLoop", "FadeMixMode+Shift", "906B", "Fast", "Shift+FADE MIX (ROLL) -> Beat Loop")
deck_btn("PadFx2", "PadScratchMode", "9020", "Fast", "PAD SCRATCH -> Pad FX 2")
deck_btn("Slicer", "PadScratchMode+Shift", "906D", "Fast", "Shift+PAD SCRATCH (SLICER) -> Slicer")
if RB5:
    deck_btn("Sampler", "SamplerMode", "9022", "Fast", "SAMPLER -> Sampler")
else:
    deck_btn("BeatJump", "SamplerMode", "9022", "Fast", "SAMPLER -> Beat Jump (like the FLX4)")
deck_btn("Keyboard", "SamplerMode+Shift", "906E", "Fast", "Shift+SAMPLER (TRANS) -> Keyboard")

# ---------------------------------------------------------------- Performance pads
# The SB3 sends a different note per pad mode on channel 8/9: base + pad (0-7), +8 with SHIFT.
PAD_MODES = [
    # base, label,   function for pad n,          function for SHIFT + pad n,     comment
    (0x00, "HotCue",   lambda n: f"PAD{n}_HotCue",     lambda n: f"PAD{n}_HotCue+Shift",   "Hot cue {n} / delete"),
    (0x10, "FadeMix",  lambda n: f"PAD{n}_PadFx1",     lambda n: f"PAD{n + 8}_PadFx1",     "Pad FX1 slot {n} / slot {n8}"),
    (0x20, "PadScr",   lambda n: f"PAD{n}_PadFx2",     lambda n: f"PAD{n + 8}_PadFx2",     "Pad FX2 slot {n} / slot {n8}"),
    (0x30, "Sampler",  lambda n: f"PAD{n}_Sampler",    lambda n: f"PAD{n}_Sampler+Shift",  "Sampler slot {n} play / stop")
    if RB5 else
    (0x30, "Sampler",  lambda n: f"PAD{n}_BeatJump",   None,                                "Beat jump {n} (SAMPLER mode)"),
    (0x40, "BeatJump", lambda n: f"PAD{n}_BeatJump",   None,                                "Beat jump {n}"),
    (0x50, "Roll",     lambda n: f"PAD{n + 4}_BeatLoop", None,                              "Beat loop {n}"),
    (0x60, "Slicer",   lambda n: f"PAD{n}_Slicer",     None,                                "Slicer {n}"),
    (0x70, "Trans",    lambda n: f"PAD{n}_Keyboard",   lambda n: f"PAD{n}_Keyboard+Shift", "Keyboard {n}"),
]
section("Performance pads")
for n in range(1, 9):
    for base, label, fn, shift_fn, comment in PAD_MODES:
        note = f"90{base + n - 1:02X}"
        shift_note = f"90{base + n + 7:02X}"
        text = comment.format(n=n, n8=n + 8)
        row(fn(n), f"PAD{n}_{label}", "Pad", note, PADCH, note, PADCH, "Fast", text)
        if shift_fn:
            row(shift_fn(n), f"PAD{n}_{label}+Shift", "Pad", shift_note, PADCH, shift_note, PADCH, "Fast", text + " (shift)")
    rows.append(",,,,,,,,,,,,,,")

# ---------------------------------------------------------------- Parameters
section("Parameter")
row("JogRatency", "JogRatency", "Parameter", "FFF2", opt="Value=4", comment="unused")
row("MidiOutInterval", "MidiOutInterval", "Parameter", "FFF3", opt="Value=2")

out = args[0] if args else "DDJ-SB3.midi.csv"
with open(out, "w", newline="") as f:
    f.write("\r\n".join(rows) + "\r\n")

bad = [r for r in rows if r.count(",") != 14 and not r.startswith("@")]
print(f"wrote {len(rows)} rows to {out}; malformed rows: {len(bad)}")
for r in bad:
    print("  ", r)
