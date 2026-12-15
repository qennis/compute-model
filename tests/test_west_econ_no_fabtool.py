"""RCB-08 (D-RS-RELCLEAN-02e): the pinned West engines mention --fabtool / --off, which need pipeline.retal.fabtool_layer, a module
this repository does not have; the entry point python -m econ.west_econ must not expose them."""

from __future__ import annotations

import importlib.util
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_entry_point_has_no_fabtool_or_off():
    r = subprocess.run([sys.executable, "-m", "econ.west_econ", "--help"], cwd=ROOT, capture_output=True, text=True, check=True)
    assert "--fabtool" not in r.stdout and "--off" not in r.stdout


def test_the_fabtool_module_is_absent():
    assert importlib.util.find_spec("pipeline.retal.fabtool_layer") is None
