import importlib.util
from pathlib import Path

import pytest

from zoomms import asm, patcher
from tests.stock import with_stock

ROOT = Path(__file__).resolve().parent.parent
PATCH = patcher.load(ROOT / "patches/pc-show-name.yaml")
WRAPPER = 0xC00F2E00

spec = importlib.util.spec_from_file_location("builder", ROOT / "scripts" / "midistomp_builder.py")
builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)


def _callp_target(site, hexdata):
    word = int.from_bytes(bytes.fromhex(hexdata), "little")
    assert word & 0x7E == 0x12 and word >> 28 == 1  # callp .S2, B3
    disp = (word >> 7) & 0x1FFFFF
    disp = disp - (1 << 21) if disp & (1 << 20) else disp
    return (site & ~31) + 4 * disp


def test_pc_load_callp_goes_to_the_wrapper():
    (w,) = PATCH["write"]
    assert (w["model"], w["addr"]) == ("ms70cdr-2.10", 0xC00ADF88)
    assert _callp_target(w["addr"], with_stock(w)["expect"]) == 0xC00B8A74   # stock: the patch loader
    assert _callp_target(w["addr"], w["data"]) == WRAPPER
    old, new = (int.from_bytes(bytes.fromhex(with_stock(w)[k]), "little") for k in ("expect", "data"))
    assert old & 0xF000007F == new & 0xF000007F  # only the displacement changes (p-bit kept)


@pytest.mark.skipif(not asm.available(), reason="tic6x binutils not installed")
def test_patch_bytes_match_assembly_source():
    (s,) = PATCH["section"]
    assert s["addr"] == WRAPPER
    assert asm.assemble(ROOT / s["source"], s["addr"], whole_packets=True) == bytes.fromhex("".join(s["data"].split()))


def test_in_release_and_nothing_else_overlaps():
    assert builder.PATCHES.index("pc-show-name") > builder.PATCHES.index("pc-force-reload")
    ours = [(e["addr"], len(bytes.fromhex("".join(e["data"].split())))) for e in PATCH["write"] + PATCH["section"]]
    for p in builder.PATCHES:
        if p == "pc-show-name":
            continue
        patch = patcher.load(ROOT / "patches" / f"{p}.yaml")
        for e in patch.get("write", []) + patch.get("section", []):
            a, n = e["addr"], len(bytes.fromhex("".join(e["data"].split())))
            for c, m in ours:
                assert a + n <= c or c + m <= a, (p, hex(a))
