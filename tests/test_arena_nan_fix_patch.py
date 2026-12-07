import importlib.util
import os
import struct
import subprocess
import sys
from pathlib import Path

import pytest

from zoomms import ais, cli, macapp, parts, patcher

ROOT = Path(__file__).resolve().parent.parent
PATCH = patcher.load(ROOT / "patches/arena-nan-fix.yaml")
BASE_ADDR = 0xC00F2E60

spec = importlib.util.spec_from_file_location("builder", ROOT / "scripts" / "midistomp_builder.py")
builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)


def _disp_target(site: int, hexdata: str) -> int:
    word = int.from_bytes(bytes.fromhex(hexdata), "little")
    disp = (word >> 7) & 0x1FFFFF
    disp = disp - (1 << 21) if disp & (1 << 20) else disp
    return (site & ~31) + 4 * disp


def _load_stock_main_os() -> bytes | None:
    env_mac = os.environ.get("MIDISTOMP_70CDR_MAC_UPDATER")
    if env_mac and Path(env_mac).exists():
        return (macapp.resources(Path(env_mac)) / "Main.bin").read_bytes()
    env_win = os.environ.get("MIDISTOMP_70CDR_UPDATER")
    if env_win and Path(env_win).is_file():
        os_part = next(p for p in parts.find_parts(Path(env_win)) if p.resource_id == 129)
        return parts.read_part(Path(env_win), os_part)
    return None


def test_hook_targets_and_instruction_bits():
    w_load, w_run = PATCH["write"]

    assert (w_load["model"], w_load["addr"]) == ("ms70cdr-2.10", 0xC00AF2E4)
    assert _disp_target(w_load["addr"], w_load["expect"]) == 0xC00E14C0
    assert _disp_target(w_load["addr"], w_load["data"]) == BASE_ADDR
    old1, new1 = (int.from_bytes(bytes.fromhex(w_load[k]), "little") for k in ("expect", "data"))
    assert old1 & 0xF000007F == new1 & 0xF000007F == 0x10000010  # callp .S1, A3, non-parallel

    assert (w_run["model"], w_run["addr"]) == ("ms70cdr-2.10", 0xC0105008)
    old2, new2 = (int.from_bytes(bytes.fromhex(w_run[k]), "little") for k in ("expect", "data"))
    assert old2 == 0x300C0362  # || [!B0] B.S2 B3
    assert (new2 >> 28) == 0x3 and (new2 & 0x7F) == 0x12  # || [!B0] B.S2 disp, p=0
    assert _disp_target(w_run["addr"], w_run["data"]) == BASE_ADDR + 8


def test_patch_bytes_match_ti_cgt_assembly():
    b_spec = importlib.util.spec_from_file_location("build_mixer_ui", ROOT / "scripts" / "build_mixer_ui.py")
    b = importlib.util.module_from_spec(b_spec)
    b_spec.loader.exec_module(b)
    if not b.available():
        pytest.skip("TI CGT not installed (TI_CGT)")
    (s,) = PATCH["section"]
    assert s["addr"] == BASE_ADDR
    assembled = b.assemble(ROOT / s["source"], s["addr"])
    assert assembled == bytes.fromhex("".join(s["data"].split()))
    assert s["addr"] + len(assembled) <= 0xC00F3000


def test_in_release_and_no_unexpected_overlaps():
    assert "arena-nan-fix" in builder.PATCHES
    assert builder.PATCHES.index("arena-nan-fix") > builder.PATCHES.index("mixer-m2")
    assert builder.PATCHES.index("arena-nan-fix") > builder.PATCHES.index("pc-show-name")

    (sec,) = PATCH["section"]
    sec_len = len(bytes.fromhex("".join(sec["data"].split())))
    ours_sec = (sec["addr"], sec["addr"] + sec_len)

    for p in builder.PATCHES:
        if p == "arena-nan-fix":
            continue
        other = patcher.load(ROOT / "patches" / f"{p}.yaml")
        for s in other.get("section", []):
            a, n = s["addr"], len(bytes.fromhex("".join(s["data"].split())))
            assert a + n <= ours_sec[0] or ours_sec[1] <= a, (p, hex(a))
        for w in other.get("write", []):
            a, n = w["addr"], len(bytes.fromhex("".join(w["data"].split())))
            for ow in PATCH["write"]:
                oa, on = ow["addr"], len(bytes.fromhex(ow["data"]))
                assert a + n <= oa or oa + on <= a, (p, hex(a))


def _boot_image(tmp_path: Path, patch_list: list[str], extra_sections: list[tuple[int, bytes]] = ()):
    raw = _load_stock_main_os()
    b_spec = importlib.util.spec_from_file_location("build_mixer_ui", ROOT / "scripts" / "build_mixer_ui.py")
    b = importlib.util.module_from_spec(b_spec)
    b_spec.loader.exec_module(b)
    if raw is None or not b.available():
        pytest.skip("Needs stock MS-70CDR 2.10 updater and TI_CGT")

    sys.path.insert(0, str(ROOT / "scripts" / "screens"))
    import c6x
    import fw_shot

    img = ais.parse(raw)
    stamps = cli.build_stamp([str(ROOT / "patches" / f"{p}.yaml") for p in patch_list if p != "identity-tag"], ["version=V2.0.4.3"])
    for p in patch_list:
        if p == "identity-tag":
            continue
        patcher.apply(img, patcher.load(ROOT / "patches" / f"{p}.yaml"), "ms70cdr-2.10", stamps)
    for addr, data in extra_sections:
        img.add_section(addr, data)

    tag = "img_" + str(abs(hash((tuple(patch_list), tuple((a, len(d)) for a, d in extra_sections)))))
    mem_path = tmp_path / f"{tag}.mem"
    elf_path = tmp_path / f"{tag}.elf"
    dis_path = tmp_path / f"{tag}.dis"

    with open(mem_path, "wb") as f:
        for s in img.sections:
            f.write(struct.pack("<II", s.addr, len(s.data)) + bytes(s.data))
    elf_path.write_bytes(fw_shot.elf([(s.addr, bytes(s.data)) for s in img.sections]))
    with open(dis_path, "w") as f:
        subprocess.run([str(b.CGT / "bin/dis6x"), str(elf_path)], check=True, stdout=f)

    listing = c6x.parse_listing(dis_path)
    mem = c6x.Memory()
    mem.load(mem_path)
    cpu = c6x.CPU(listing, mem)
    cpu.run(0xC00DD800, 0xC00DD870, max_ep=5_000_000)
    return cpu, c6x


def _put_bytes(mem, addr: int, data: bytes) -> None:
    i, n = 0, len(data)
    while i < n:
        p, o = mem._page(addr + i)
        k = min(n - i, 65536 - o)
        p[o:o + k] = data[i:i + k]
        i += k


def _get_bytes(mem, addr: int, n: int) -> bytes:
    out = bytearray()
    while len(out) < n:
        p, o = mem._page(addr + len(out))
        k = min(n - len(out), 65536 - o)
        out.extend(p[o:o + k])
    return bytes(out)


def test_emulate_slot_load_wipes_poisoned_arena_only_on_id_change(tmp_path):
    cpu, _ = _boot_image(tmp_path, builder.PATCHES)

    # Slot 4 descriptor initialized by real OS _c_int00 at 0xC00EE430 + 4*12
    desc4 = 0xC00EE430 + 4 * 12
    base = cpu.mem.read(desc4, 4)
    end = cpu.mem.read(desc4 + 4, 4)
    span = cpu.mem.read(desc4 + 8, 4)
    assert (base, end, span) == (0xC04DE100, 0xC058A540, 0x000AC440)

    # Poison Slot 4's entire 705,600-byte arena + 16 guard bytes on both sides with 0xFF (-1 / -NaN)
    _put_bytes(cpu.mem, base - 16, b"\xff" * (span + 32))

    def run_hook(slot: int, fx_id: int):
        for t in sorted(cpu.wq):
            for r, v in cpu.wq[t]:
                cpu.R[r] = v
        cpu.wq, cpu.branch = {}, {}
        sp0 = 0x1180CF78
        cpu.R[47] = sp0  # B15
        cpu.R[46] = 0xC00EF748  # B14
        cpu.R[35] = 0xCAFE0001  # B3 caller return
        cpu.R[34] = 0xCAFE0002  # B2
        for i in range(10, 16):
            cpu.R[i] = 0xA0000000 | i  # A10..A15
        for i in range(10, 14):
            cpu.R[32 + i] = 0xB0000000 | i  # B10..B13
        cpu.R[4] = slot  # A4
        cpu.R[36] = fx_id  # B4
        # Execute real 0xC00AF2E4 up to 0xC00AF2E8 (LOAD_CONT)
        cpu.run(0xC00AF2E4, 0xC00AF2E8, max_ep=500_000)
        assert cpu.R[4] == slot
        assert cpu.R[36] == fx_id
        assert cpu.R[46] == 0xC00EF748
        # callee-saved registers the OS function relies on survive the hook (A10/B10 are re-set by it)
        for i in range(11, 16):
            assert cpu.R[i] == (0xA0000000 | i)
        for i in range(11, 14):
            assert cpu.R[32 + i] == (0xB0000000 | i)

    fx4_before = cpu.mem.read(0xC00EE930 + 4 * 4, 4)
    # 1) Load ModDelay (0x03000040) into poisoned Slot 4 -> arena wiped to 0, guard bytes untouched
    run_hook(4, 0x03000040)
    assert _get_bytes(cpu.mem, base - 16, 16) == b"\xff" * 16
    assert _get_bytes(cpu.mem, base + span, 16) == b"\xff" * 16
    assert _get_bytes(cpu.mem, base, span) == b"\x00" * span
    assert cpu.mem.read(0xC00EE930 + 4 * 4, 4) == fx4_before  # the hook leaves FX_TABLE to the OS callers

    # 2) Reload SAME effect ID (0x03000040) -> arena state preserved
    cpu.mem.write(base + 128, 4, 0x3F000000)
    run_hook(4, 0x03000040)
    assert cpu.mem.read(base + 128, 4) == 0x3F000000

    # 3) Load empty slot (fx_id = 0) -> records 0 without wiping, then loading 0x03000040 DOES wipe
    run_hook(4, 0)
    assert cpu.mem.read(base + 128, 4) == 0x3F000000
    run_hook(4, 0x03000040)
    assert cpu.mem.read(base + 128, 4) == 0


def test_emulate_parallel_bus_nan_does_not_silence_clean_bus(tmp_path):
    b_spec = importlib.util.spec_from_file_location("build_mixer_ui", ROOT / "scripts" / "build_mixer_ui.py")
    b = importlib.util.module_from_spec(b_spec)
    b_spec.loader.exec_module(b)
    if not b.available() or _load_stock_main_os() is None:
        pytest.skip("Needs stock MS-70CDR 2.10 updater and TI_CGT")

    # Assemble two tiny DSP effect stubs at 0xC0120000:
    #   +0x00: pass-through (BNOP B3, 5)
    #   +0x20: poisoned effect (fills F[0..15] at 0x11F03738 with -NaN 0xFFFFFFFF, +qNaN 0x7FC00000, +Inf 0x7F800000)
    stub_src = tmp_path / "stubs.S"
    stub_src.write_text(
        " .text\n .nocmp\n"
        "pass_fx:\n b .S2 b3\n nop 5\n .space 24\n"
        "nan_fx:\n"
        " mvkl .S1 0x11F03738, a4\n mvkh .S1 0x11F03738, a4\n"
        " mvk .L1 -1, a5\n"
        " mvkl .S2 0x7FC00000, b4\n mvkh .S2 0x7FC00000, b4\n"
        " mvkl .S2 0x7F800000, b5\n mvkh .S2 0x7F800000, b5\n"
        " mvk .L2 4, b0\n"
        "nan_loop:\n"
        " stw .D1T1 a5, *a4++[1]\n"
        " stw .D1T2 b4, *a4++[1]\n"
        " stw .D1T2 b5, *a4++[1]\n"
        " stw .D1T1 a5, *a4++[1]\n"
        " sub .L2 b0, 1, b0\n"
        " [b0] b .S2 nan_loop\n nop 5\n"
        " b .S2 b3\n nop 5\n"
    )
    stub_bytes = b.assemble(stub_src, 0xC0120000)
    pass_fn = 0xC0120000
    nan_fn = 0xC0120020

    def run_engine(patch_list: list[str], xf: int = 0) -> list[float]:
        cpu, _ = _boot_image(tmp_path, patch_list, extra_sections=[(0xC0120000, stub_bytes)])
        mixer_base = 0xC00F6000
        live = mixer_base + 224
        gains = mixer_base + 144

        # Parallel mode (1), Send=50, XF=xf (0 => 100% Bus A, 0% Bus B), Master=100, In=100, RA=100, RB=100, MA=100, MB=100
        # chain.h S_*: mode, send, in, ra, rb, xf, master, curve, ma, mb, phase, magic, 6 x LAYOUT, inr, mr, out, mutea, muteb, solo
        settings = [1, 50, 100, 100, 100, xf, 100, 0, 100, 100, 0, 0x4D,
                    1, 0, 0, 0, 2, 0,   # slot 0 on bus A, slot 4 on bus B
                    100, 100, 0, 0, 0, 0]
        _put_bytes(cpu.mem, live, bytes(settings))

        # Pre-settle smoothed gains (In=1, SendA=1, SendB=1, cA=1 if xf==0, cB=0 if xf==0, Lim=1, InR=1, MR=1)
        ca = 1.0 if xf == 0 else 0.6875
        cb = 0.0 if xf == 0 else 0.6875
        _put_bytes(cpu.mem, gains, struct.pack("<8f", 1.0, 1.0, 1.0, ca, cb, 1.0, 1.0, 1.0))
        _put_bytes(cpu.mem, mixer_base + 72, struct.pack("<f", 1.0))  # MASTER_G = 1.0

        # FX_TABLE: Slot 0 = pass_fx, Slot 4 = nan_fx, others pass through (FX_MUTE would zero the PRE signal)
        for s in range(6):
            fn = pass_fn if s == 0 else (nan_fn if s == 4 else pass_fn)
            cpu.mem.write(0xC00EE930 + 4 * s, 4, fn)

        # Clean stereo input block in F[0..15]: +0.25 on L[0..7], -0.25 on R[8..15]
        in_samples = [0.25] * 8 + [-0.25] * 8
        _put_bytes(cpu.mem, 0x11F03738, struct.pack("<16f", *in_samples))

        for t in sorted(cpu.wq):
            for r, v in cpu.wq[t]:
                cpu.R[r] = v
        cpu.wq, cpu.branch = {}, {}
        cpu.R[47] = 0x1180CF78
        cpu.R[46] = 0xC00EF748
        cpu.R[35] = 0xDEAD0000
        cpu.run(0xC00F8040, 0xDEAD0000, max_ep=200_000)  # C_ENGINE -> engine_run
        return list(struct.unpack("<16f", _get_bytes(cpu.mem, 0x11F03738, 64)))

    # 1) Unpatched v2.0.4.2: 0.0f * NaN == NaN -> limit() zeroes all 16 samples (total silence!)
    old_patches = [p for p in builder.PATCHES if p != "arena-nan-fix"]
    unpatched_out = run_engine(old_patches, xf=0)
    assert unpatched_out == [0.0] * 16

    # 2) Patched v2.0.4.3 with XF=0 (100% Bus A, 0% Bus B): Bus A passes through 100% intact!
    patched_out = run_engine(builder.PATCHES, xf=0)
    for i in range(8):
        assert abs(patched_out[i] - 0.25) < 1e-6
        assert abs(patched_out[i + 8] - (-0.25)) < 1e-6

    # 3) Patched v2.0.4.3 with XF=50 (both buses blended): Bus B NaNs scrub to 0.0f, Bus A still plays cleanly!
    blended_out = run_engine(builder.PATCHES, xf=50)
    for i in range(8):
        assert abs(blended_out[i] - 0.25 * 0.6875) < 1e-5
        assert abs(blended_out[i + 8] - (-0.25 * 0.6875)) < 1e-5


SP0, B14V = 0x1180CF78, 0xC00EF748


def _call_loader(cpu, slot, fx_id):
    for t in sorted(cpu.wq):
        for r, v in cpu.wq[t]:
            cpu.R[r] = v
    cpu.wq, cpu.branch = {}, {}
    cpu.R[47], cpu.R[46], cpu.R[35], cpu.R[34] = SP0, B14V, 0xCAFE0001, 0xCAFE0002
    for i in range(10, 16):
        cpu.R[i] = 0xA0000000 | i
    for i in range(10, 14):
        cpu.R[32 + i] = 0xB0000000 | i
    cpu.R[4], cpu.R[36] = slot, fx_id
    cpu.run(0xC00AF2E4, 0xC00AF2E8, max_ep=500_000)
    return {"R": {r: cpu.R[r] for r in (4, 36, 46, 47) + tuple(range(11, 16)) + tuple(range(43, 46))},
            "stack": _get_bytes(cpu.mem, SP0 - 0x40, 0x40)}


def _arena(cpu, slot):
    d = 0xC00EE430 + 12 * slot
    return cpu.mem.read(d, 4), cpu.mem.read(d + 8, 4)


def test_all_slots_wiped_exactly_and_state_matches_stock(tmp_path):
    cpu, _ = _boot_image(tmp_path, builder.PATCHES)
    stock, _ = _boot_image(tmp_path, [p for p in builder.PATCHES if p != "arena-nan-fix"])
    for slot in range(6):
        base, span = _arena(cpu, slot)
        assert span == 0x000AC440 and base == 0xC022D000 + slot * span
        _put_bytes(cpu.mem, base - 16, b"\xff" * (span + 32))
        fx_before = [cpu.mem.read(0xC00EE930 + 4 * i, 4) for i in range(6)]
        got = _call_loader(cpu, slot, 0x03000040 + slot)
        want = _call_loader(stock, slot, 0x03000040 + slot)
        assert got == want, (slot, got, want)  # same registers and same stack frame as the stock entry
        assert _get_bytes(cpu.mem, base, span) == bytes(span)
        assert _get_bytes(cpu.mem, base - 16, 16) == b"\xff" * 16
        assert _get_bytes(cpu.mem, base + span, 16) == b"\xff" * 16
        assert [cpu.mem.read(0xC00EE930 + 4 * i, 4) for i in range(6)] == fx_before


def test_out_of_range_slot_and_bad_descriptor_do_not_write(tmp_path):
    cpu, _ = _boot_image(tmp_path, builder.PATCHES)
    base0, span = _arena(cpu, 0)
    _put_bytes(cpu.mem, base0, b"\xff" * span)
    for slot in (6, 7, 0xFFFFFFFF, 0x80000000):  # not a slot: nothing may be wiped
        _call_loader(cpu, slot, 0x03000040)
    assert _get_bytes(cpu.mem, base0, span) == b"\xff" * span

    desc = 0xC00EE430
    marker = {}
    for name, (b_, sp_) in {"base below SDRAM floor": (0xC0100000, span), "zero span": (base0, 0),
                            "span above cap": (base0, 0x00100001)}.items():
        cpu.mem.write(desc, 4, b_)
        cpu.mem.write(desc + 8, 4, sp_)
        cpu.mem.write(0xC0100000, 4, 0xDEADBEEF)  # what a runaway wipe would hit
        _call_loader(cpu, 0, 0x03000050 + len(marker))  # a new id each time
        marker[name] = 1
        assert cpu.mem.read(0xC0100000, 4) == 0xDEADBEEF, name
        assert _get_bytes(cpu.mem, base0, span) == b"\xff" * span, name


def test_scrub_vector_is_a_noop_on_finite_samples(tmp_path):
    cpu, _ = _boot_image(tmp_path, builder.PATCHES)
    vals = [0x3E800000, 0xBE800000, 0, 0x80000000, 0x00000001, 0x7149F2CA, 0xF149F2CA, 0x3F800000] * 2
    bad = {0: 0x7FC00000, 3: 0xFFFFFFFF, 6: 0x7F800000, 9: 0xFF800000, 15: 0x7149F2CB}
    data = list(vals)
    for i, v in bad.items():
        data[i] = v
    _put_bytes(cpu.mem, 0x11F03738, struct.pack("<16I", *data))
    cpu.wq, cpu.branch = {}, {}
    cpu.R[35] = 0xDEAD0000
    cpu.run(0xC00F2E68, 0xDEAD0000, max_ep=100_000)
    out = struct.unpack("<16I", _get_bytes(cpu.mem, 0x11F03738, 64))
    for i in range(16):
        assert out[i] == (0 if i in bad else vals[i]), i  # denormals, +-0 and 1e30 itself pass; only NaN / Inf / >1e30 go
