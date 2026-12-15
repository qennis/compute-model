"""Triage of the flagged in-force rows (D-RS-RRTRIAGE-01d item 5): the dollar-side effect of rc.share.wf6.* (pipeline.retal.dollar, registered method,
seed 1, the same draws in every arm: one stream per row). Arms: inforce (the values before the triage: high 0.30, tw 0.05|0.10|0.65),
committed (the triage's (c): high 0.9), strict (strict (c): central 0.6 too), branchA (central 0.0675, D-RS-RRTRIAGE-04). Writes DOLLAR_WF6.csv: per case / country / line / year,
q50 and mean in each arm and the committed / strict differences against inforce. Usage: python .../dollar_wf6.py [--n 200]"""

import argparse
import io
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from pipeline.retal import dollar, params  # noqa: E402

ARMS = {
    "inforce": {k: ("0", "0.10", "0.30") for k in ("us", "jp", "nl", "kr")} | {"tw": ("0.05", "0.10", "0.65")},
    "committed": {k: ("0", "0.10", "0.9") for k in ("us", "jp", "nl", "kr")} | {"tw": ("0.05", "0.10", "0.9")},
    "strict": {k: ("0", "0.6", "0.9") for k in ("us", "jp", "nl", "kr")} | {"tw": ("0.05", "0.6", "0.9")},
    # D-RS-RRTRIAGE-04: the branch-A candidate, central 0.0675 (exports over world demand), the kept width
    "branchA": {k: ("0", "0.0675", "0.9") for k in ("us", "jp", "nl", "kr")} | {"tw": ("0.05", "0.0675", "0.9")},
}


def main():
    """Command line: the dollar-side outputs in each arm and their differences; writes DOLLAR_WF6.csv."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=200)
    a = ap.parse_args()
    load = params.load
    cases = list(params.spec().cases["cases"])
    res = {}
    for arm, v in ARMS.items():

        def patched(d=None, _v=v):
            t = load(d)
            for k, vals in _v.items():
                t.loc[f"rc.share.wf6.{k}", ["value_low", "value_central", "value_high"]] = list(vals)
            return t

        params.load = patched
        out, _, reads = dollar.compute(params.default_dir(), a.n, 1, cases)
        assert any(r.startswith("rc.share.wf6") for r in reads), "rc.share.wf6 not read"
        res[arm] = pd.read_csv(io.StringIO(out["dollar_by_country.csv"]))
        print(arm, "done", flush=True)
    params.load = load
    key = ["case", "country", "line", "year", "basis"]
    m = res["inforce"][key + ["q50", "mean"]]
    for arm in ("committed", "strict", "branchA"):
        m = m.merge(res[arm][key + ["q50", "mean"]], on=key, suffixes=("", f"_{arm}"))
    m = m.rename(columns={"q50": "q50_inforce", "mean": "mean_inforce"})
    for arm in ("committed", "strict", "branchA"):
        m[f"mean_diff_{arm}"] = m[f"mean_{arm}"] - m["mean_inforce"]
        m[f"mean_rel_{arm}"] = m[f"mean_diff_{arm}"] / m["mean_inforce"].where(m["mean_inforce"] != 0)
    m.assign(draws=a.n, seed=1).to_csv(ROOT / "validation/restructure/rrtriage/DOLLAR_WF6.csv", index=False, float_format="%.6g")
    print(m.loc[m.mean_diff_strict.abs().sort_values(ascending=False).index].head(12).to_string(max_colwidth=20))


if __name__ == "__main__":
    main()
