"""A small replication run against a committed regression snapshot (`make replicate`; tests/test_snapshots.py under `make check`).

Runs the p6 headline ensemble at the lead slice (p central, defect-limited operating point) on the first 40 draws of the
canonical sample (seed 1; each parameter's own stream, so these are the canonical run's draws 0-39), for the eight headline pairs
and China's no-retaliation pairs, and writes the quantiles of the relative delay, China's delay and the West's delay at the claim
quarters. `--check` compares them with the committed snapshot (tests/snapshots/replicate_headline_40_a5.csv, D-RS-A5COMBO-01) to
1e-12 and fails on any difference; `--update` rewrites the snapshot (only after a logged fix or deviation).

`--variant <name>` runs a configs/toy.yaml variant against its own snapshot (tests/snapshots/replicate_headline_40_<name>.csv);
`--variant a+b` applies both, against a's snapshot (D-RS-CUTSTART-01a). `--pin <state>` runs a named old state (pipeline.runs.pins:
pre_0a0b, D-RS-INT-38; pre_lagfix06, D-RS-LAGFIX-06c) against the snapshot taken before it; an old snapshot is never rewritten.
`--snapshot FILE` (check only, D-RS-A5COMBO-01) checks against a named earlier file in tests/snapshots.

Usage: python -m pipeline.runs.replicate [--check | --update] [--variant <name>] [--pin pre_0a0b | pre_lagfix06] [--snapshot FILE]
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[2]
SNAPSHOT = ROOT / "tests" / "snapshots" / "replicate_headline_40.csv"
# D-RS-A5COMBO-01: the default's snapshot, taken for the combined state (the statutory cut-start floor, D-RS-CUTSTART-01, and
# LAGFIX-06's delay lookup). Every earlier snapshot is kept: _cutstart (the floor alone; reproduced with variant lag_rule_lagfix02),
# _lagfix06 (the lookup alone; with variant cut_start_legacy), _cov239c (neither; --pin pre_lagfix06) and its byte copy
# _cut_start_legacy; _cov239 and _cov239b (D-RS-COV239-01a, -01b); the D-RS-LAGFIX-04 file (_60dad58fc87f) and its byte copy
# _realloc_coverage_free (that variant's snapshot); D-RS-INT-38's _830cb6901174 file; and SNAPSHOT (--pin pre_0a0b).
DEFAULT_SNAPSHOT = SNAPSHOT.with_name("replicate_headline_40_a5.csv")
DRAWS = 40


def snapshot(variant: str | None = None, pin: str | None = None) -> Path:
    """The committed snapshot of the default (variant None) or of a named variant (D-RS-C2-14: west_core_buildout, the rule before).
    Under a pin (D-RS-INT-38) the snapshot as it was before 0a / 0b: the default's old file, or the variant's own (unchanged)."""
    if not variant:
        if pin == "pre_lagfix06":                       # D-RS-LAGFIX-06c: the default's snapshot before LAGFIX-06
            return SNAPSHOT.with_name("replicate_headline_40_cov239c.csv")
        return SNAPSHOT if pin else DEFAULT_SNAPSHOT
    return SNAPSHOT.with_name(f"{SNAPSHOT.stem}_{variant.split('+')[0]}.csv")     # a combination a+b: a's snapshot (D-RS-CUTSTART-01a)


def run(variant: str | None = None, pin: str | None = None) -> pd.DataFrame:
    """The replication table at the lead slice (optionally for a config variant or a pinned old state)."""
    from model import phase2
    from model.core import make_grid
    from model.p6out import LEAD, slice_cfg

    from model.core import load_params
    cfg = yaml.safe_load(open(ROOT / "configs" / "toy.yaml"))
    if variant:
        from model.scenarios import variant_cfg
        for v in variant.split("+"):        # D-RS-CUTSTART-01a: a+b applies a then b (an old variant's snapshot on the draw before)
            cfg = variant_cfg(cfg, v)
    from pipeline.runs import pins
    cfg = pins.apply_cfg(cfg, pin)
    table = pins.apply_table(load_params(ROOT / cfg["params_dir"]), pin)
    grid = make_grid(cfg["horizon"])
    pc = dict(cfg["phase6"])
    pc["report"] = {"headline": pc["report"]["headline"], "china": [["M", "R0"], ["M-full", "R0"]]}
    c = slice_cfg(dict(cfg, phase2=pc, stochastic=dict(cfg["stochastic"], draws=DRAWS)), *LEAD)
    _, _, stack, _ = phase2.ensemble(table, c, grid)
    rows = []
    for (a, r), ser in stack.items():
        for s in ("relative_installed", "delay_china_installed", "delay_west_installed"):
            x = ser[s]
            for k in pc["claim_quarters"]:
                q = np.quantile(x[:, k], [0.05, 0.5, 0.95])
                rows.append(dict(allied=a, retaliation=r, series=s, q_since_cut=k, p05=q[0], p50=q[1], p95=q[2], mean=float(x[:, k].mean())))
    return pd.DataFrame(rows)


def main() -> None:
    """Command line: check the replication against its snapshot, or update the snapshot."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--update", action="store_true")
    ap.add_argument("--variant", default=None, help="a configs/toy.yaml variant (e.g. west_core_buildout), against its own snapshot")
    ap.add_argument("--pin", default=None, help="a named old state (pipeline.runs.pins: pre_0a0b, pre_lagfix06), against the snapshot before it")
    ap.add_argument("--snapshot", default=None, help="check against this file in tests/snapshots instead (D-RS-A5COMBO-01; check only)")
    a = ap.parse_args()
    if a.update and a.pin:
        sys.exit("--update with --pin: an old snapshot is never rewritten (D-RS-INT-38)")
    if a.update and a.snapshot:
        sys.exit("--update with --snapshot: a named snapshot is never rewritten (D-RS-A5COMBO-01)")
    out = run(a.variant, a.pin)
    snap_path = SNAPSHOT.with_name(a.snapshot) if a.snapshot else snapshot(a.variant, a.pin)
    if a.snapshot and not snap_path.is_file():
        sys.exit(f"--snapshot {a.snapshot}: no such file in tests/snapshots")
    (ROOT / "build").mkdir(exist_ok=True)
    out.to_csv(ROOT / "build" / (snap_path.stem + (f"_pin_{a.pin}" if a.pin else "") + ".csv"), index=False)
    if a.update:
        snap_path.parent.mkdir(parents=True, exist_ok=True)
        out.to_csv(snap_path, index=False)
        print("snapshot updated:", snap_path.relative_to(ROOT))
    if a.check:
        snap = pd.read_csv(snap_path)
        m = snap.merge(out, on=["allied", "retaliation", "series", "q_since_cut"], suffixes=("_snap", "_now"))
        if len(m) != len(snap) or len(m) != len(out):
            sys.exit(f"replication: rows differ ({len(snap)} in the snapshot, {len(out)} now)")
        worst = max(float((m[c + "_snap"] - m[c + "_now"]).abs().max()) for c in ("p05", "p50", "p95", "mean"))
        print(f"replication: {len(m)} rows; largest difference from the snapshot {worst:.3g}")
        if worst > 1e-12:
            sys.exit("replication differs from the snapshot")


if __name__ == "__main__":
    main()
