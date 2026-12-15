"""D-RS-RELCLEAN-02b (RCB-06): grid.build's _mi applies the library guard, so an entry with a non-default timing / leakage block is
refused instead of built as if the block were absent; every entry of the current library passes."""

from __future__ import annotations

import copy

import pytest

from grid import build as gb
from library import load_library, refuse_unmapped, to_model_inputs


class _Lib:
    def __init__(self, entry):
        self.entry = entry

    def get(self, _i):
        return self.entry


def test_grid_mi_refuses_unmapped_timing_and_leakage():
    lib = load_library()
    base = copy.deepcopy(lib.get(lib.ids(kind="policy")[0]))
    for block, val in (("timing", {"end": "2029Q4"}), ("leakage", {"tool": 0.5})):
        e = dict(base, **{block: val})
        with pytest.raises(ValueError, match=f"{block}\\."):
            gb._mi(_Lib(e), e["id"])


def test_every_library_entry_passes_the_guard():
    lib = load_library()
    for i in lib.ids():
        refuse_unmapped(to_model_inputs(lib.get(i)), i)
