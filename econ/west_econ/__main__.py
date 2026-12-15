"""Entry point: one engine run of the release C method on one state, one seed.

  python -m econ.west_econ --state S4_policed --draws 2000 --seed 1 --out <dir> [--tc Tc3 ...] [--unresolved-as sub|nosub]

It runs waterfall_v2 as the release runs did (runs_c_z10, tools/runs/run_d437.sh line file "c", case lo), with the allocator sigma
floor --alloc-sigma-floor (default 0.02 for the rebuild, D-RS-A2-06; 0.05 gives the release runs byte for byte):
  waterfall_v2 states_v2/<state>.yaml --seed K --draws N --out <dir>
      --line-sub line_inputs/ENGINE_ALLCES_D435H.csv --line-sigma line_inputs/SIGMA_D435.csv
      --line-sigma-map states_v2/inputs/SIGMA_D435_MAP.csv --unresolved-as sub
  with D435_STEP_DRAWS=1 (the per-draw waterfall steps are written too, as runs_c_z10 did; output only).
Every input is checked against PINS.csv first (refused on any difference). The engine writes its own files into <dir>
(V2_SECTORS_DRAWS_LINESUB-sub.npz holds the per-draw arrays; MANIFEST_LINESUB-sub.json its record). This wrapper adds
WEST_ECON_SUMMARY.csv: the year-1 headline loss ($M, the sum of the block columns on each draw) per contract variant Tc, as q05 /
q50 / q95 / mean over this seed's draws (np.percentile, as tools/memo/memo_numbers.py), and WEST_ECON_RUN.json (the command and pins).
The memo's pooled rows are the mean over the 5 seeds of these per-seed values (econ/tests/check_west_econ_repro.py).
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import sys
from pathlib import Path

import numpy as np

from econ.west_econ import (
    ALLOC_SIGMA_FLOOR_DEFAULT,
    ENGINE_SHA256,
    LINE_SIGMA,
    LINE_SIGMA_MAP,
    LINE_SUB,
    LINE_SUB_BY_STATE,
    PINS,
    RELEASE_STATES,
    STATES_DIR,
    TCS,
    check_pins,
    sha256,
)

LINE = "headline"
CASE_TAG = {"sub": "_LINESUB-sub", "nosub": "_LINESUB-nosub"}


def engine_argv(state: str, draws: int, seed: int, out: Path, unresolved_as: str, floor: float = ALLOC_SIGMA_FLOOR_DEFAULT) -> list[str]:
    """The engine's command line for one state and seed, as the release runs called it."""
    return [
        str(STATES_DIR / f"{state}.yaml"),
        "--draws",
        str(draws),
        "--seed",
        str(seed),
        "--out",
        str(out),
        "--line-sub",
        str(LINE_SUB_BY_STATE.get(state, LINE_SUB)),
        "--line-sigma",
        str(LINE_SIGMA),
        "--line-sigma-map",
        str(LINE_SIGMA_MAP),
        "--unresolved-as",
        unresolved_as,
        "--alloc-sigma-floor",
        repr(floor),
    ]


def summarise(out: Path, unresolved_as: str, tcs: list[str]) -> list[dict]:
    """Per contract variant Tc: q05 / q50 / q95 / mean of the year-1 headline loss ($M) over this run's draws."""
    z = np.load(out / f"V2_SECTORS_DRAWS{CASE_TAG[unresolved_as]}.npz")
    rows = []
    for tc in tcs:
        x = z[f"block/{tc}/{LINE}/year_1"].sum(axis=1)
        rows.append(
            dict(
                Tc=tc,
                line=LINE,
                window="year_1",
                unit="$M",
                draws=len(x),
                q05=repr(float(np.percentile(x, 5))),
                q50=repr(float(np.percentile(x, 50))),
                q95=repr(float(np.percentile(x, 95))),
                mean=repr(float(np.mean(x))),
            )
        )
    return rows


def main(argv: list[str] | None = None) -> int:
    """Command line: check the pins, run the engine, write WEST_ECON_SUMMARY.csv and WEST_ECON_RUN.json."""
    ap = argparse.ArgumentParser(prog="python -m econ.west_econ", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--state", required=True, help=f"a state id: {', '.join(RELEASE_STATES)}")
    ap.add_argument("--draws", type=int, default=2000)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument(
        "--tc", action="append", choices=TCS, default=None, help="contract variant(s) for the summary (default: all three; the engine always writes all three)"
    )
    ap.add_argument("--unresolved-as", choices=("sub", "nosub"), default="sub", help="sub = the release case lo (default); nosub = hi")
    ap.add_argument(
        "--alloc-sigma-floor",
        type=float,
        default=ALLOC_SIGMA_FLOOR_DEFAULT,
        help="the allocator sigma floor (D-RS-A2-06 / D438-z10g: 0.02, the rebuild; 0.05 reproduces the release runs byte for byte)",
    )
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if not (STATES_DIR / f"{a.state}.yaml").is_file():
        ap.error(f"no state {a.state!r} in {STATES_DIR}")
    bad = check_pins()
    if bad:
        print("refused: inputs differ from PINS.csv:\n  " + "\n  ".join(bad), file=sys.stderr)
        return 2
    out = Path(a.out)
    os.environ["D435_STEP_DRAWS"] = "1"  # as runs_c_z10 (output only: the per-draw step arrays)
    os.environ.pop("D435_CLASS_DRAWS", None)
    from econ.west_econ import waterfall_v2  # imported after the pin check

    argv_e = engine_argv(a.state, a.draws, a.seed, out, a.unresolved_as, a.alloc_sigma_floor)
    rc = waterfall_v2.main(argv_e)
    if rc:
        return rc
    rows = summarise(out, a.unresolved_as, a.tc or TCS)
    with open(out / "WEST_ECON_SUMMARY.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["state", "seed", *rows[0].keys()])
        w.writeheader()
        for r in rows:
            w.writerow(dict(state=a.state, seed=a.seed, **r))
    (out / "WEST_ECON_RUN.json").write_text(
        json.dumps(
            dict(
                entry="python -m econ.west_econ",
                state=a.state,
                draws=a.draws,
                seed=a.seed,
                unresolved_as=a.unresolved_as,
                engine_sha256=ENGINE_SHA256,
                alloc_sigma_floor=a.alloc_sigma_floor,
                engine_argv=argv_e,
                env={"D435_STEP_DRAWS": "1"},
                pins_sha256=sha256(PINS),
            ),
            indent=1,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
