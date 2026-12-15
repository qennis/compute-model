"""NAMED_STATES.csv: every named state of the candidate grid grid-20261207-8904cb49 (commit 534c7328) beside the headline
match_s4281 + retal_tc, at q16 and q28: grid quantiles, shifts in medians, paired per-draw differences on seed 1 (A_s1.npz), and
each library entry's label, status and decision ids."""

import argparse
import re
import os
import glob
import numpy as np
import pandas as pd
import yaml

# Inputs as arguments, no default (D-RS-RELCLEAN-02, CF-04): --grid is the cand1207 grid (git show 534c7328:grid/GRID.csv > GRID.csv),
# --work the states folder (work/GRID_NOTES.csv, tree534/library, ...) the table was built from
_ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
_ap.add_argument("--grid", required=True, help="GRID.csv of grid-20261207-8904cb49: git show 534c7328:grid/GRID.csv")
_ap.add_argument("--work", required=True, help="the cand1207 states folder (was ~/match_data/cand1207/states)")
_a = _ap.parse_args()
W = os.path.expanduser(_a.work)
WK = W + "/work"
LIB = W + "/tree534/library"
g = pd.read_csv(os.path.expanduser(_a.grid), low_memory=False)
notes = pd.read_csv(WK + "/GRID_NOTES.csv")
H = "match_s4281+retal_tc"
cell = g[
    (g.axis == "months")
    & (g.line == "delay_installed")
    & (g.level == "diff")
    & g.side.isin(["relative", "china"])
    & g.horizon.isin(["q16", "q28"])
    & g.country.isna()
    & g.sector.isna()
    & g.firm.isna()
]
# library entries
ent = {}
for f in glob.glob(LIB + "/*/*.yaml"):
    txt = open(f).read()
    d = yaml.safe_load(txt)
    ids = sorted(set(re.findall(r"D-RS-[A-Z0-9]+(?:-[A-Za-z0-9]+)*", txt)))
    src = [str(s) for s in (d.get("sources") or [])]
    ent[d["id"]] = dict(label=d.get("label", ""), status=d.get("status", ""), kind=d.get("kind", ""), drs=";".join(ids), sources=";".join(src))
_all = list(cell.combo.unique())
combos = [c for c in _all if "+" in c or c.startswith("chain_") or (c.startswith("pol_") and not any(x.startswith(c + "+retal") for x in _all))]


def parts(c):
    """A combo's library entries."""
    return c.split("+")


def fam(c):
    """The family a combo is listed under."""
    p = parts(c)
    pol = p[0]
    rest = [x for x in p[1:] if x not in ("retal_tc", "retal_tcf")]
    st = [x for x in rest if not x.startswith("realloc_")]
    if pol.startswith("match_fold"):
        return "match_fold"
    if pol.startswith("chain_"):
        return "chain"
    if pol == "match_s4281" and not rest:
        return "headline"
    if pol == "match_s4281":
        if not st:
            return "headline" if rest == ["realloc_none"] else "realloc"
        s = st[0]
        for k in ("fade", "idle_tools", "fleet_wear", "us_site_migration", "buy_ahead", "demand_response", "parts"):
            if s.startswith(k):
                return k
        if s.startswith("takeover"):
            return "takeover"
        if s.startswith("resp_") or s in ("service_local", "teardown"):
            return "resp_*"
        return "other_response"
    if pol.startswith("match_exec"):
        return "exec"
    if pol.startswith("pol_"):
        return "pol_*"
    if pol.startswith("text_"):
        return "policy_text (bill texts)"
    return "policy_match (other match_* policies)"


FORDER = [
    "headline",
    "realloc",
    "fade",
    "idle_tools",
    "fleet_wear",
    "us_site_migration",
    "resp_*",
    "takeover",
    "buy_ahead",
    "demand_response",
    "parts",
    "exec",
    "match_fold",
    "pol_*",
    "policy_match (other match_* policies)",
    "policy_text (bill texts)",
    "chain",
]


def twin(c):
    """The combo's realloc twin (its policy pair plus the same realloc state), or None."""
    p = parts(c)
    r = [x for x in p if x.startswith("realloc_")]
    base = "+".join(p[:2]) if len(p) > 1 else p[0]
    if not r or len(p) <= 3:
        return None
    return base + "+" + r[0]


A = np.load(WK + "/A_s1.npz")


def paired(c, side, h):
    """Per-draw differences against the headline at horizon h (seed 1), or None if not evaluated."""
    key = f"{c}|" + ("relative_installed" if side == "relative" else "delay_china_installed")
    if key not in A.files or c == H:
        return None
    hk = f"{H}|" + key.split("|")[1]
    i = int(h[1:])
    d = A[key][:, i] - A[hk][:, i]
    v = A[key][:, i]
    return dict(
        dp50=np.median(d), dp05=np.quantile(d, 0.05), dp95=np.quantile(d, 0.95), s1p50=np.median(v), share_up=(d > 1e-9).mean(), share_down=(d < -1e-9).mean()
    )


idx = cell.set_index(["combo", "side", "horizon"])
rows = []
for c in combos:
    p = parts(c)
    comp = [x for x in p if x not in ("match_s4281", "retal_tc")] if p[0] == "match_s4281" else [x for x in p if x not in ("retal_tc", "retal_tcf")]
    comp_ent = [x for x in comp if x in ent]
    for side in ("relative", "china"):
        r = dict(
            family=fam(c),
            combo=c,
            side=side,
            pair="S. 4281 x TC" if p[0] == "match_s4281" else ("fold x TCF" if "retal_tcf" in p else ("x TC" if "retal_tc" in p else "")),
            state=" + ".join(comp) if comp else "(headline)",
            library_label=" | ".join(f"{x}: {ent[x]['label']}" for x in comp_ent),
            library_status=" | ".join(f"{x}: {ent[x]['status']}" for x in comp_ent),
            d_rs_ids=";".join(sorted(set(";".join(ent[x]["drs"] for x in comp_ent).split(";")) - {""})),
            other_sources=" | ".join(f"{x}: {ent[x]['sources']}" for x in comp_ent),
        )
        twn = twin(c)
        for h in ("q16", "q28"):
            try:
                x = idx.loc[(c, side, h)]
            except KeyError:
                x = None
            hx = idx.loc[(H, side, h)]
            st = x["status"] if x is not None else "absent"
            r[f"{h}_status"] = st
            if x is not None and st != "not_built":
                r[f"{h}_p50"] = x.p50
                r[f"{h}_p05"] = x.p05
                r[f"{h}_p95"] = x.p95
                r[f"{h}_p50 (p05-p95)"] = f"{x.p50:.2f} ({x.p05:.2f} to {x.p95:.2f})"
                r[f"{h}_shift_in_medians_vs_headline"] = x.p50 - hx.p50
                if twn is not None and (twn, side, h) in idx.index:
                    r[f"{h}_shift_in_medians_vs_realloc_twin"] = x.p50 - idx.loc[(twn, side, h)].p50
            pr = paired(c, side, h)
            if pr:
                r[f"{h}_paired_delta_p50"] = pr["dp50"]
                r[f"{h}_paired_delta_p05"] = pr["dp05"]
                r[f"{h}_paired_delta_p95"] = pr["dp95"]
                r[f"{h}_paired_share_up"] = pr["share_up"]
                r[f"{h}_paired_share_down"] = pr["share_down"]
                r[f"{h}_seed1_p50"] = pr["s1p50"]
        r["realloc_twin"] = twn or ""
        r["delta_label"] = (
            (
                "paired Δ: median of per-draw differences vs match_s4281+retal_tc, seed 1 x 2,000 (this lane, re-deriver evaluator on 534c7328); "
                "shift columns are differences of medians on seeds 1-5 x 2,000"
            )
            if paired(c, side, "q16")
            else ("headline" if c == H else "shift in medians only (difference of grid medians, seeds 1-5 x 2,000; NOT paired)")
        )
        nt = notes[(notes.combo == c) & notes.side.isin([side, "*"]) & notes.axis.isin(["months", "*"]) & notes.line.isin(["delay_installed", "*"])]
        hn = set(notes[(notes.combo == H)].note)
        r["grid_notes"] = " || ".join(dict.fromkeys(n for n in nt.note if n not in hn))
        r["never_blend"] = "named state: shown beside the headline, never blended into it"
        r["grid_run"] = "grid-20261207-8904cb49 (commit 534c7328; candidate, not canonical)"
        rows.append(r)
df = pd.DataFrame(rows)
df["_f"] = df.family.map({f: i for i, f in enumerate(FORDER)})
df["_s"] = df.side.map({"relative": 0, "china": 1})
df = df.sort_values(["_f", "combo", "_s"]).drop(columns=["_f", "_s"])
lead = [
    "family",
    "combo",
    "side",
    "pair",
    "state",
    "q16_p50 (p05-p95)",
    "q16_shift_in_medians_vs_headline",
    "q16_paired_delta_p50",
    "q28_p50 (p05-p95)",
    "q28_shift_in_medians_vs_headline",
    "q28_paired_delta_p50",
    "delta_label",
    "library_label",
    "d_rs_ids",
]
df = df[lead + [c for c in df.columns if c not in lead]]
df.to_csv(W + "/NAMED_STATES.csv", index=False, float_format="%.4f")
print(len(df), df.family.value_counts().to_dict())
