"""A small replication run against a committed regression snapshot (`make replicate`; tests/test_snapshots.py under `make check`).

Runs the p6 headline ensemble at the lead slice (p central, defect-limited operating point) on the first 40 draws of the
canonical sample (seed 1; each parameter's own stream, so these are the canonical run's draws 0-39), for the eight headline pairs
and China's no-retaliation pairs, and writes the quantiles of the relative delay, China's delay and the West's delay at the claim
quarters. `--check` compares them with the committed snapshot (tests/snapshots/replicate_headline_40_pilzsmresp.csv, the PILZ-MERGE
candidate's defaults with D-PILZ-MERGE-SMUGGLING-03; _pilzcand before it, D-PILZ-MERGE-INTEG-05; _a5 before the PILZ merge, D-RS-A5COMBO-01) to
1e-12 and fails on any difference; `--update` rewrites the snapshot (only after a logged fix or deviation).

`--variant <name>` runs a configs/toy.yaml variant against its own snapshot (tests/snapshots/replicate_headline_40_<name>.csv);
`--variant a+b` applies both, against a's snapshot (D-RS-CUTSTART-01a). `--pin <state>` runs a named old state (pipeline.runs.pins:
pre_0a0b, D-RS-INT-38; pre_lagfix06, D-RS-LAGFIX-06c) against the snapshot taken before it; an old snapshot is never rewritten.
`--snapshot FILE` (check only, D-RS-A5COMBO-01) checks against a named earlier file in tests/snapshots.
Every snapshot file taken before a later default flip is checked in the state it was taken in (SNAPSHOT_STATE: the model keys of
that state, applied before the variant and pin), so it reproduces bit for bit and is never rewritten (D-PILZ-MERGE-INTEG-05).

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
# D-PILZ-MERGE-INTEG-05: the PILZ merge flipped five defaults that move China's run (D-PILZ-MERGE-ALLCOMPUTE-01 stock_def all,
# D-PILZ-MERGE-SMUGGLING-01 smuggled_anchor world, D-PILZ-MERGE-H200-05 licensed_hk_stock land, D-PILZ-MERGE-REMOTE-01
# rented_us_migration share at the drawn m; D-PILZ-MERGE-MIRROR-01 us_stock_mirror moves no replication series). The candidate's
# default snapshot is a new file (_pilzcand). Every earlier file is kept unchanged and checked in the state it was taken in: the
# rules before each flip it predates (SNAPSHOT_STATE, on top of its variant or pin). The merge workers' own default files are kept
# too: _allchips (allcompute: all chips, before the other flips), _pilzmerge (integ: smuggled_anchor world on the FU stock) and
# _remote01 (remote: drawn migration on the FU stock); the byte copies of _a5 are the old-default variants' snapshots
# (_stock_fu_t2k, _smuggled_fab, _us_site_migration_none).
# D-PILZ-MERGE-SMUGGLING-03 flipped smuggled_response to replace (the smuggled response at most one chip per domestic chip lost): the
# default snapshot is _pilzsmresp; _pilzcand is kept and checked with smuggled_response share (its byte copy _smuggled_response_share
# is that variant's snapshot), and every earlier file is checked with share too.
DEFAULT_SNAPSHOT = SNAPSHOT.with_name("replicate_headline_40_pilzsmresp.csv")
DRAWS = 40
FU = {"stock_def": "fu", "fu_threshold": "T2k"}             # the stock before D-PILZ-MERGE-ALLCOMPUTE-01
FAB = {"smuggled_anchor": "fab"}                            # before D-PILZ-MERGE-SMUGGLING-01
HK_OFF = {"licensed_hk_stock": "off"}                       # before D-PILZ-MERGE-H200-05
MIGR_NONE = {"rented_us_migration": "none"}                 # before D-PILZ-MERGE-REMOTE-01
SHARE = {"smuggled_response": "share"}                      # before D-PILZ-MERGE-SMUGGLING-03
PRE_PILZ_MERGE = {**FU, **FAB, **HK_OFF, **MIGR_NONE, **SHARE}
PRE_ALLCHIPS_MODEL = FU  # the name tests use for the FU stock of the old fixtures
SNAPSHOT_STATE = {
    **{f: PRE_PILZ_MERGE for f in (
        "replicate_headline_40.csv", "replicate_headline_40_60dad58fc87f.csv", "replicate_headline_40_830cb6901174.csv",
        "replicate_headline_40_a5.csv", "replicate_headline_40_cov239.csv", "replicate_headline_40_cov239b.csv",
        "replicate_headline_40_cov239c.csv", "replicate_headline_40_cut_start_legacy.csv", "replicate_headline_40_cutstart.csv",
        "replicate_headline_40_fleet_wear_anchored_v1.csv", "replicate_headline_40_fleet_wear_shared.csv",
        "replicate_headline_40_lagfix06.csv", "replicate_headline_40_realloc_coverage_free.csv",
        "replicate_headline_40_west_core_buildout.csv", "replicate_headline_40_stock_fu_t2k.csv",
        "replicate_headline_40_smuggled_fab.csv", "replicate_headline_40_us_site_migration_none.csv",
    )},
    "replicate_headline_40_allchips.csv": {**FAB, **HK_OFF, **MIGR_NONE, **SHARE},
    "replicate_headline_40_pilzmerge.csv": {**FU, **HK_OFF, **MIGR_NONE, **SHARE},
    "replicate_headline_40_remote01.csv": {**FU, **FAB, **HK_OFF, **SHARE},
    "replicate_headline_40_pilzcand.csv": SHARE,
    "replicate_headline_40_smuggled_response_share.csv": SHARE,
}
PRE_ALLCHIPS = frozenset(f for f, st in SNAPSHOT_STATE.items() if st.get("stock_def") == "fu")


def snapshot(variant: str | None = None, pin: str | None = None) -> Path:
    """The committed snapshot of the default (variant None) or of a named variant (D-RS-C2-14: west_core_buildout, the rule before).
    Under a pin (D-RS-INT-38) the snapshot as it was before 0a / 0b: the default's old file, or the variant's own (unchanged)."""
    if not variant:
        if pin == "pre_lagfix06":                       # D-RS-LAGFIX-06c: the default's snapshot before LAGFIX-06
            return SNAPSHOT.with_name("replicate_headline_40_cov239c.csv")
        return SNAPSHOT if pin else DEFAULT_SNAPSHOT
    return SNAPSHOT.with_name(f"{SNAPSHOT.stem}_{variant.split('+')[0]}.csv")     # a combination a+b: a's snapshot (D-RS-CUTSTART-01a)


def run(variant: str | None = None, pin: str | None = None, state: dict | None = None) -> pd.DataFrame:
    """The replication table at the lead slice (optionally for a config variant or a pinned old state; state: the model keys of the
    state an old snapshot was taken in, SNAPSHOT_STATE, applied before the variant and pin)."""
    from model import phase2
    from model.core import make_grid
    from model.p6out import LEAD, slice_cfg

    from model.core import load_params
    cfg = yaml.safe_load(open(ROOT / "configs" / "toy.yaml"))
    if state:  # the state the snapshot was taken in, under its variants (a variant naming one of these keys still applies)
        cfg = dict(cfg, model=dict(cfg["model"], **state))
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
    snap_path = SNAPSHOT.with_name(a.snapshot) if a.snapshot else snapshot(a.variant, a.pin)
    if a.update and snap_path.name in SNAPSHOT_STATE:
        sys.exit(f"--update: {snap_path.name} predates a later default flip (D-PILZ-MERGE-INTEG-05) and is never rewritten")
    out = run(a.variant, a.pin, state=SNAPSHOT_STATE.get(snap_path.name))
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
