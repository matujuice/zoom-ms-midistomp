"""Zoom's stock MS-70CDR 2.10 OS image, for tests that decode the stock bytes a
write replaces. The yaml keeps only their sha256 (expect_sha256), so they come
from Zoom's updater (never committed): MIDISTOMP_70CDR_UPDATER=path, else
MS-70CDR_v2.10_Win_E/ in the repo. Tests that need it skip without it."""

import functools
import os
from pathlib import Path

import pytest

from zoomms import ais, parts

ROOT = Path(__file__).resolve().parent.parent


@functools.cache
def _image():
    path = Path(os.environ.get("MIDISTOMP_70CDR_UPDATER", ROOT / "MS-70CDR_v2.10_Win_E/ZOOM MS-70CDR v2.10 Updater.exe"))
    if not path.is_file():
        return None
    os_part = next(p for p in parts.find_parts(path) if p.resource_id == 129)
    return ais.parse(parts.read_part(path, os_part))


def stock_image() -> ais.AisImage:
    img = _image()
    if img is None:
        pytest.skip("no MS-70CDR updater")
    return img


def with_stock(w: dict) -> dict:
    """The write entry with "expect" as hex: its own (bytes another patch wrote) or the stock bytes it replaces."""
    if "expect" in w:
        return w
    return {**w, "expect": stock_image().read(w["addr"], len(bytes.fromhex(w["data"]))).hex()}
