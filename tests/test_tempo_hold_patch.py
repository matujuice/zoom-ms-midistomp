import re
from pathlib import Path

import pytest

from zoomms import asm, patcher
from tests.stock import with_stock

ROOT = Path(__file__).resolve().parent.parent
PATCH = patcher.load(ROOT / "patches/tempo-hold.yaml")
OTHERS = [patcher.load(ROOT / f"patches/{n}.yaml") for n in ("midi-cc", "midi-clock", "midi-settings")]
H, H2 = 0x1181FA80, 0x1181FF20


def _word(entry):
    return int.from_bytes(bytes.fromhex(entry["data"]), "little")


def _at(addr):
    return next(e for e in PATCH["write"] if e["addr"] == addr)


@pytest.mark.skipif(not asm.available(), reason="tic6x binutils not installed")
def test_patch_bytes_match_assembly_source():
    for kind in ("write", "section"):
        for entry in PATCH[kind]:
            if "source" in entry:
                code = asm.assemble(ROOT / entry["source"], entry["addr"], whole_packets=kind == "section")
                assert code == bytes.fromhex(entry["data"]), entry["source"]


@pytest.mark.parametrize("site,tramp,vector", [
    (0xC00BB050, 0xC00CB62C, H + 0),    # tempo screen draw
    (0xC00ACFE8, 0xC00D1770, H + 8),    # knob turn
    (0xC00AC8D0, 0xC00D1BF0, H + 16),   # knob press tap
    (0xC00AC930, 0xC00D1BF0, H + 16),   # footswitch tap
    (0xC00ACB0C, 0xC00D2F30, H + 24),   # footswitch flip
    (0xC00AD1B8, 0xC00D3AF0, H + 32),   # footswitch release
    (0xC00ACF6C, 0xC00D4090, H + 40),   # type hold 228
    (0xC00ACF40, 0xC00D4090, H + 40),   # type hold 229
    (0xC00ACF10, 0xC00D4090, H + 40),   # cursor hold 230/231
    (0xC00ACFC0, 0xC00D4270, H2 + 0),   # footswitch hold
    (0xC00ACBC4, 0xC00D47B0, H2 + 8),   # AUTO SAVE check
    (0xC00AD0D8, 0xC00D86F0, H2 + 16),  # type release 69
    (0xC00AD088, 0xC00D86F0, H2 + 16),  # type release 71
    (0xC00AD038, 0xC00D86F0, H2 + 16),  # cursor release 73/75
    (0xC00AD170, 0xC00D8D10, 0x1181E7C0),  # middle knob release
])
def test_call_sites_reach_their_vector(site, tramp, vector):
    entry = _at(site)
    old, word = int.from_bytes(bytes.fromhex(with_stock(entry)["expect"]), "little"), _word(entry)
    assert word & 0xF000007F == old & 0xF000007F  # only the displacement changes
    disp = (word >> 7) & 0x1FFFFF
    disp = disp - (1 << 21) if disp & (1 << 20) else disp
    assert (site & ~31) + 4 * disp == tramp
    assert word & 0x7E == 0x12 and word >> 28 == 1  # callp .S2
    t = bytes.fromhex(_at(tramp)["data"])
    assert len(t) <= 16
    lo = (int.from_bytes(t[0:4], "little") >> 7) & 0xFFFF
    hi = (int.from_bytes(t[4:8], "little") >> 7) & 0xFFFF
    assert (hi << 16 | lo) == vector


def test_tuner_label_trampoline():
    entry = _at(0xC00BAD40)
    disp = (_word(entry) >> 7) & 0x1FFFFF
    disp = disp - (1 << 21) if disp & (1 << 20) else disp
    assert (0xC00BAD40 & ~31) + 4 * disp == 0xC00DAA30
    t = bytes.fromhex(_at(0xC00DAA30)["data"])
    lo = (int.from_bytes(t[0:4], "little") >> 7) & 0xFFFF
    hi = (int.from_bytes(t[4:8], "little") >> 7) & 0xFFFF
    assert (hi << 16 | lo) == 0xC00E90FC  # stock "EXIT"
    b = int.from_bytes(t[8:12], "little")
    d = (b >> 7) & 0x1FFFFF
    d = d - (1 << 21) if d & (1 << 20) else d
    assert b & 0xF000007F == 0x12 and 0xC00DAA20 + 4 * d == 0xC009F8F0  # b .S2 softkey


def test_word_patches():
    def cst(addr):  # mvk: register, 16-bit constant, p-bit
        w = _word(_at(addr))
        assert w & 0x7C == 0x28
        return (w >> 23) & 31, (w >> 7) & 0xFFFF, w & 1
    assert cst(0xC00ACAB8) == (4, 1, 0)       # a4 = 1: "HOLD FOR is TEMPO"
    assert cst(0xC00AC920) == (4, 1, 0)
    assert cst(0xC00CCCC8) == (6, 2000, 1)    # tempo screen closes after 2 s
    assert cst(0xC00CB2A8) == (4, 0xB0DC, 0)  # mvkh 0xC00E: "TEMPO"


def test_tempo_box_reaches_bottom_row():
    box = bytes.fromhex(_at(0xC00EB700)["data"])
    x, y, w, h = (int.from_bytes(box[k:k + 2], "little") for k in range(0, 8, 2))
    assert (x, w) == (4, 120) and y + h - 1 == 63
    assert "TEXT_Y, 53" in (ROOT / "asm/tempo_hold/hold.inc").read_text()  # 7-px font: rows 53-59


def test_shared_addresses():
    inc = (ROOT / "asm/tempo_hold/hold.inc").read_text()
    settings = (ROOT / "asm/midi_settings/settings.S").read_text()
    assert "HV, 0x1181EA24" in inc and "V_HOLDM, 36" in settings  # settings base + 36
    assert "HOLD_WORD, 0xC009D920" in inc and "HOLD_WORD, 0xC009D920" in settings
    # hold.S's variables are settings.S's trailing zero words
    assert re.search(r"V_HOLDM\n\s+\.word\s+0, 0, 0, 0, 0, 0 +; \+40\.\. hold\.S", settings)


def test_strings():
    sec = bytes.fromhex(PATCH["section"][0]["data"])
    assert b"TURN OR TAP\0" in sec and b"MIDI CLOCK\0" in sec


def test_sections_fit_free_l2():
    a, b, c, d = PATCH["section"]
    # knob_accel.S: the end of looper.S's DDR budget, before midi-cc's handler
    assert d["addr"] == 0xC00F2700 and d["addr"] + len(bytes.fromhex(d["data"])) <= 0xC00F2800
    looper, cc = (patcher.load(ROOT / f"patches/{n}.yaml") for n in ("looper", "midi-cc"))
    l2 = next(e for e in looper["section"] if e["addr"] == 0xC00F2200)
    assert l2["addr"] + len(bytes.fromhex(l2["data"])) <= 0xC00F2700
    assert any(e["addr"] == 0xC00F2800 for e in cc["section"])
    assert c["addr"] == 0x1181E7C0 and len(bytes.fromhex(c["data"])) <= 64  # clock vars end .. poll.S
    assert a["addr"] == H and H + len(bytes.fromhex(a["data"])) <= 0x1181FF00  # transport block
    assert b["addr"] == H2 and H2 + len(bytes.fromhex(b["data"])) <= 0x11820000  # end of L2
    settings = next(o for o in OTHERS if o["name"] == "midi-settings")["section"][0]
    assert settings["addr"] + len(bytes.fromhex(settings["data"])) <= H


def test_no_overlap():
    def spans(p):
        for e in p.get("write", []) + p.get("section", []):
            yield e["addr"], e["addr"] + len(bytes.fromhex(e["data"]))
    ours = list(spans(PATCH))
    theirs = [s for o in OTHERS for s in spans(o)]
    for i, (a, b) in enumerate(ours):
        for c, d in ours[i + 1:] + theirs:
            assert b <= c or d <= a, hex(a)


def _accel(same, steps, iv):
    """knob_accel.S, written out: the mixer's knob_step with range 210."""
    if not same or not steps or iv >= 20:
        return steps
    x = (21 - iv) * steps * 210
    s = abs(x) // 150 * (1 if x > 0 else -1)  # C6x signed divide truncates
    return s or steps


def test_knob_accel_curve():
    src = (ROOT / "asm/tempo_hold/knob_accel.S").read_text()
    assert "mvk     .S1     210, a6" in src and "mvk     .S2     150, b4" in src
    assert "mvk     .S1     20, a0" in src and "mvk     .S1     21, a0" in src
    assert "KNOB_ACCEL, 0xC00F2700" in (ROOT / "asm/tempo_hold/hold.inc").read_text()
    assert [_accel(False, 1, 0), _accel(True, 1, 25), _accel(True, 1, 19),
            _accel(True, 1, 0), _accel(True, -2, 10), _accel(True, 0, 0)] == [1, 1, 2, 29, -30, 0]
