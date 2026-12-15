"""Triage of the flagged in-force rows (D-RS-RRTRIAGE-01): one-alone and cumulative effects of the (c) undos, through pipeline/restructure/pt_headline.py.

pt_headline compares the current parameter table (new) with the same table with named rows set back (--old). This wrapper first
applies --base param=low|central|high to the loaded table, so that an effect can be measured against a chosen background whatever
the working tree holds: base = every changed row at its in-force value, then new = base with the undo(s) applied, old = base.
Same draws, seed 1 x 1,000, pair M x TC (pt_headline's defaults). Writes validation/restructure/rrtriage/<tag>.csv.

Usage: python validation/restructure/rrtriage/rrtriage_effect.py --spec SPEC.csv --tag TAG --undo GROUP [--undo GROUP ...] [--variant V]
SPEC.csv: group,param,inforce,undone (values as low|central|high). Every row is set to `inforce` (base); the rows of the named
groups are set to `undone` in the new arm; --undo ALL takes every group.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))


def main() -> None:
    """Command line: set the base, apply the undo groups in the new arm, and run pt_headline."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", required=True)
    ap.add_argument("--tag", required=True)
    ap.add_argument("--undo", action="append", required=True)
    ap.add_argument("--n", default="1000")
    ap.add_argument("--variant", default="", help="a configs/toy.yaml variant applied to model: in both arms (D-RS-RRTRIAGE-01d item 6)")
    a = ap.parse_args()
    S = pd.read_csv(a.spec, dtype=str, keep_default_na=False)
    take = S if "ALL" in a.undo else S[S.group.isin(a.undo)]
    if take.empty:
        raise SystemExit(f"no rows for {a.undo}")
    new_vals = {r.param: r.inforce for r in S.itertuples()}
    new_vals.update({r.param: r.undone for r in take.itertuples()})
    from model import core

    load = core.load_params

    def patched(*args, **kw):
        t = load(*args, **kw)
        for p, v in new_vals.items():
            if p not in t.index:
                raise SystemExit(f"{p} is not in the parameter table")
            t.loc[p, ["value_low", "value_central", "value_high"]] = v.split("|")
        return t

    core.load_params = patched
    from pipeline.restructure import pt_headline

    if a.variant:
        safe_load = pt_headline.yaml.safe_load

        def with_variant(f):
            cfg = safe_load(f)
            if "variants" in cfg and "model" in cfg:
                cfg["model"].update(cfg["variants"][a.variant])
            return cfg

        pt_headline.yaml.safe_load = with_variant
    argv = ["--tag", a.tag, "--outdir", "rrtriage", "--n", a.n]
    for r in take.itertuples():
        argv += ["--old", f"{r.param}={r.inforce}"]
    pt_headline.main(argv)


if __name__ == "__main__":
    main()
