"""west_econ: the retaliation v2 dollar engine (SPEC_v1 section 0), brought in from the retal_v2 repository.

What is here (every file pinned by sha256 in PINS.csv; the entry point refuses to run if any differs):
  waterfall_v2.py            the engine, byte for byte rv2-z10f's (sha256 38d1447b..., D438-z10f): the release C runs' module
                             891be2bc plus --alloc-sigma-floor (D-RS-A2-06); at 0.05 its outputs are 891be2bc's byte for byte
  sens_defaults_d3*.yaml     the engine's sibling files for its sensitivity flags (read only when a flag is on)
  states_v2/<state>.yaml     the 8 release states (the 7 of runs_c_z10 and the partial (a) C0_S4_policed_relabel_ev)
  states_v2/inputs/          sector_names.csv (D382) and SIGMA_D435_MAP.csv (D435r), at the paths the engine expects
  line_inputs/               the C method's line file ENGINE_ALLCES_D435H.csv and SIGMA_D435.csv (frozen by hash, D435g / D435q);
                             ENGINE_ALLCES_N185EV.csv, the line file of C0_S4_policed_relabel_ev (D-RS-A2-03)

The engine is not edited: it resolves its sibling files through Path(__file__), so the folder keeps its layout.
Run it through the entry point: python -m econ.west_econ --state <id> --draws N --seed K [--tc ...] --out <dir>
"""

from __future__ import annotations

import csv
import hashlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
ENGINE = HERE / "waterfall_v2.py"
ENGINE_SHA256 = "38d1447bc7ba208de05a4a0bc1e520df886b4e0c633b96d1219ae3c0befd1213"
ENGINE_SHA256_RELEASE = "891be2bcf4f72cfbb1fa1adacc68cc982aec0d79490e3f8f3fa49862196c740e"  # the release engine (runs_c_z10); 38d1447b at floor 0.05 is it byte for byte (Z10F_PROOFS)
ALLOC_SIGMA_FLOOR_DEFAULT = 0.02  # D-RS-A2-06 / D438-z10g: the rebuild's allocator sigma floor (the engine's own default stays 0.05)
STATES_DIR = HERE / "states_v2"
LINE_SUB = HERE / "line_inputs" / "ENGINE_ALLCES_D435H.csv"
# D-RS-A2-03: a state with a line file of its own (the release runs of runs_c_c0relabel_ev / runs_c_z10f_base005_relabel_ev read
# ENGINE_ALLCES_N185EV.csv for the partial (a) state); every other state reads LINE_SUB
LINE_SUB_BY_STATE = {"C0_S4_policed_relabel_ev": HERE / "line_inputs" / "ENGINE_ALLCES_N185EV.csv"}
LINE_SIGMA = HERE / "line_inputs" / "SIGMA_D435.csv"
LINE_SIGMA_MAP = STATES_DIR / "inputs" / "SIGMA_D435_MAP.csv"
PINS = HERE / "PINS.csv"
RELEASE_STATES = [
    "C0_S1_tolerated",
    "C0_S1_tolerated_origin",
    "C0_S4_policed",
    "C0_S4_policed_relabel_ev",
    "S2_tolerated",
    "S2_policed",
    "S0q_squeezed",
    "S4_policed",
]
TCS = ["Tc0", "Tc3", "Tcinf"]


def sha256(p: Path) -> str:
    """The sha256 hex digest of a file."""
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def check_pins() -> list[str]:
    """Every file in PINS.csv must exist with its pinned sha256; returns the mismatches (empty = all good)."""
    bad = []
    with open(PINS, newline="") as f:
        for r in csv.DictReader(f):
            p = HERE / r["path"]
            if not p.is_file():
                bad.append(f"{r['path']}: missing")
            elif sha256(p) != r["sha256"]:
                bad.append(f"{r['path']}: sha256 {sha256(p)} is not the pinned {r['sha256']}")
    if sha256(ENGINE) != ENGINE_SHA256:
        bad.append(f"waterfall_v2.py: sha256 {sha256(ENGINE)} is not the engine {ENGINE_SHA256}")
    return bad
