"""The paired chain of effects as a document, from a registered chain run.

--phase 7 (default): docs/phase7/CHAIN_OF_EFFECTS.md from a chain7 run (model.p7out: each step of configs/toy.yaml phase7.chain on
the same 1,000 draws at the lead slice, p central and defect-limited).

Where the chain starts and ends: its first step against the canonical run it starts from (PHASES[...]["start"]; the run's
chain7_check.csv), its last step against the current canonical run (evidence/tables/run_roles.csv) at the lead slice, the rows that
belong to no step (chain7_unattributed.csv), and the phase's fixes (FIX-007 to FIX-020, docs/reorg/FIX_LOG.md) that have no step,
with the log's own description. For each step after the first: the paired change from the step before (median, mean, 5th to 95th
percentile over the draws) at 8, 16 and 28 quarters, for the relative delay in installed compute and in compute in use, under fade +
hold and fade + fold with no reallocation and with full priority; then the level of the 16-quarter median after each step, for every
pair the chain runs.

--phase 8: the chain from p6-2c20f5afd7eb (model.run --steps p8chain, chain8*.csv), written to docs/phase8/CHAIN_OF_EFFECTS.md,
fixes FIX-021 to FIX-038. --phase 8b: the chain from p6-66109b1a0114 (--steps p8bchain, chain8b*.csv), written to
docs/phase8b/CHAIN_OF_EFFECTS.md, fixes FIX-039 to FIX-046.

Usage: python -m pipeline.reports.chain_effects [--phase 7|8|8b] [--run runs/<chain run>]
       (default: the latest registered chain run of that phase)
"""

from __future__ import annotations

import argparse
import filecmp
import re
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
PAIRS = [
    ("M", "TC", "fade + hold, no reallocation"),
    ("M-full", "TC", "fade + hold, full priority"),
    ("M-fold", "TCf", "fade + fold, no reallocation"),
    ("M-full-fold", "TCf", "fade + fold, full priority"),
]
SERIES = [("relative_installed", "installed compute"), ("relative_used_trend", "compute in use (trend)")]
FIRST_FIX = 7  # phase 7's fixes are numbered from FIX-007 (docs/history/TOY_MODEL_PHASE7.md, E.1)
# per phase: the run role, the chain files' prefix, the run the chain starts from, the document, the first fix of the phase
PHASES: dict[str, dict[str, Any]] = {
    "7": dict(role="phase 7 chain of effects", tag="chain7", start="p6-c87fc8013f24", doc="docs/phase7/CHAIN_OF_EFFECTS.md", first_fix=7, last_fix=20),
    "8": dict(role="phase 8 chain of effects", tag="chain8", start="p6-2c20f5afd7eb", doc="docs/phase8/CHAIN_OF_EFFECTS.md", first_fix=21, last_fix=38),
    "8b": dict(role="phase 8b chain of effects", tag="chain8b", start="p6-66109b1a0114", doc="docs/phase8b/CHAIN_OF_EFFECTS.md", first_fix=39, last_fix=46),
}
P = PHASES["7"]
SAME = 1e-9  # months: a difference below this is floating-point noise (the runs are on the same platform)


def latest_chain_run() -> str:
    """The last run registered with the phase's chain role."""
    R = pd.read_csv(ROOT / "evidence" / "tables" / "runs.csv", dtype=str, keep_default_na=False)
    R = R[R.role == P["role"]]
    return R.run_id.iloc[-1]


def lines_for(run: str) -> list[str]:
    """The document's body for a chain run: where it starts and ends, each step's paired change, and the levels by step."""
    C = pd.read_csv(ROOT / "runs" / run / f"{P['tag']}.csv")
    steps = list(dict.fromkeys(C.step))
    f = lambda r: f"{r.p50:+.2f} / {r['mean']:+.2f} ({r.p05:+.2f} to {r.p95:+.2f})"
    out = (
        [
            f"Chain run `{run}` (registered in evidence/tables/runs.csv): {len(steps)} steps on the same draws at the lead slice (p central, "
            "SMIC defect-limited). Steps: " + " -> ".join(steps) + ".",
            "",
        ]
        + ends(run, C)
        + ["Each step's paired change from the step before, in months of relative delay: median / mean (5th to 95th percentile) over the draws.", ""]
    )
    for s, label in SERIES:
        out += [f"**{label.capitalize()}**", "", "| Step | Pair | 8 quarters | 16 quarters | 28 quarters |", "|---|---|---|---|---|"]
        for st in steps[1:]:
            d = C[(C.step == st) & (C.part != "level") & (C.series == s)]
            for a, r_, name in PAIRS:
                g = d[(d.allied == a) & (d.retaliation == r_)].set_index("q_since_cut")
                if len(g):
                    out.append(f"| {st} | {name} | " + " | ".join(f(g.loc[q]) if q in g.index else "" for q in (8, 16, 28)) + " |")
        out.append("")
    lv = C[(C.part == "level") & (C.series == "relative_installed") & (C.q_since_cut == 16)]
    pairs = lv[["allied", "retaliation"]].drop_duplicates().itertuples(index=False)
    out += ["**The 16-quarter median after each step** (installed compute, months):", "", "| Pair | " + " | ".join(steps) + " |", "|---|" + "---|" * len(steps)]
    for a, r_ in pairs:
        g = lv[(lv.allied == a) & (lv.retaliation == r_)].set_index("step")
        out.append(f"| {a}, {r_} | " + " | ".join(f"{g.loc[st, 'p50']:.2f}" if st in g.index else "" for st in steps) + " |")
    return out


def canonical_run() -> str:
    """The current canonical run (the latest canonical row of run_roles.csv)."""
    R = pd.read_csv(ROOT / "evidence" / "tables" / "run_roles.csv", dtype=str, keep_default_na=False)
    return R[R.role == "canonical"].run_id.iloc[-1]


def ends(run: str, C: pd.DataFrame) -> list[str]:
    """Whether the chain starts at its starting run and ends at the current canonical run; the rows and fixes with no step."""
    d = ROOT / "runs" / run
    steps = list(dict.fromkeys(C.step))
    first = pd.read_csv(d / f"{P['tag']}_check.csv")
    out = [
        f"**Where the chain starts and ends.** Its first step reproduces the canonical run it starts from, `{P['start']}`, on all "
        f"{int(first.draws.max()):,} draws ({len(first)} outputs in {P['tag']}_check.csv; largest difference {first.max_abs_diff.max():.2g} months)."
    ]
    can = canonical_run()
    lead = ROOT / "runs" / can / "slice_p-central_op-defect" / "p5_draws.csv"
    if lead.exists():
        D, diffs = pd.read_csv(lead), []
        for r in C[(C.step == steps[-1]) & (C.part == "level")].itertuples():
            col = f"{r.allied}|{r.retaliation}|{r.series}|{r.q_since_cut}"
            if col in D:
                v = D[col].to_numpy(float)
                diffs += [abs(np.quantile(v, q) - getattr(r, k)) for k, q in (("p05", 0.05), ("p50", 0.5), ("p95", 0.95))] + [abs(v.mean() - r.mean)]
        same = filecmp.cmp(d / "params_used.csv", ROOT / "runs" / can / "params_used.csv", shallow=False)
        worst = max(diffs) if diffs else float("nan")
        out.append(
            f"Its last step ({steps[-1]}) {'reproduces' if diffs and worst < SAME else 'does not reproduce'} the current canonical run "
            f"`{can}` at the lead slice: {len(diffs):,} statistics (5th, 50th and 95th percentiles and means at the quarters that run "
            f"reports), largest difference {worst:.2g} months; {'the same' if same else 'not the same'} parameter table, byte for byte."
        )
    else:
        out.append(f"The current canonical run `{can}` has no lead-slice table here to compare the last step with.")
    un = pd.read_csv(d / f"{P['tag']}_unattributed.csv")
    out.append(
        f"Every parameter row whose values differ from the starting run's belongs to a step ({P['tag']}_unattributed.csv is empty, as the tests require)."
        if un.empty
        else f"{len(un)} parameter rows differ from the starting run's but belong to no step ({P['tag']}_unattributed.csv)."
    )
    log = (ROOT / "docs" / "reorg" / "FIX_LOG.md").read_text()
    fixes = [
        (m[1], m[3])
        for m in re.finditer(r"^## (FIX-(\d{3})): .*\(([^()]*)\)\s*$", log, re.M)
        if P["first_fix"] <= int(m[2]) <= P["last_fix"] and m[1] not in steps and not any(s in m[0] for s in steps if s.startswith("Q"))
    ]  # a fix whose title names its step (FIX-025: Q100)
    if fixes:
        out.append(
            f"The fixes logged in phase {[k for k, v in PHASES.items() if v is P][0]} with no step change no parameter value and no model code, by the fix log's own "
            "description: " + "; ".join(f"{i} ({what})" for i, what in fixes) + "."
        )
    return out + [""]


def main() -> None:
    """Write the chain-of-effects document from the registered chain run."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="")
    ap.add_argument("--phase", default="7", choices=sorted(PHASES))
    a = ap.parse_args()
    global P
    P = PHASES[a.phase]
    run = Path(a.run).name if a.run else latest_chain_run()
    doc = [
        f"# The chain of effects (phase {a.phase})",
        "",
        "Generated by `python -m pipeline.reports.chain_effects` from the run's own output "
        f"(`{P['tag']}.csv`); do not edit by hand. Each research block, and each decision and fix that changes a parameter value or the "
        "model's code, is one step, adopted before its effect was seen (TOY_MODEL_PHASE7.md, Rules: no prior).",
        "",
    ] + lines_for(run)
    out = ROOT / P["doc"]
    out.write_text("\n".join(doc) + "\n")
    print(f"{run} -> {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
