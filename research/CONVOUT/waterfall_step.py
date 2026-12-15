"""Lane CONVOUT (D-RS-CONVOUT-02c/02e; was 02a): the options (ii-a/b/c) are as costed at high 0.6 under 02c (not re-run); the CONVOUT steps in validation/restructure/HEADLINE_WATERFALL.csv (f1rebase's columns),
one row per q x side from each effect table on the merged integration model ce964a8a (f1rebase in). Round 2's steps (the 0.31 central,
on d50d77b1 and ba63d60a) are withdrawn with the census-correction reading."""
import csv
from pathlib import Path
P = Path("validation/restructure/HEADLINE_WATERFALL.csv")
cols = ["step", "decision_id", "q", "side", "old_p50", "new_p50", "paired_p50", "paired_p05", "paired_p95", "note"]
rows = list(csv.DictReader(open(P))) if P.exists() else []
rows = [r for r in rows if not r["step"].startswith("CONVOUT")]
D = "validation/restructure/convout/convout_merged_{}.csv"
STEPS = [
    ("CONVOUT", "i066", "COMMITTED (widen-only default until main rules; D-RS-CONVOUT-02e high): 0.19|0.36|0.5 -> 0.19|0.36|0.66"),
    ("CONVOUT-IIA", "iia", "OPTION (ii-a), not applied, for main: 0.19|0.36|0.5 -> 0.19|0.32|0.6 (Epoch per-unit; Q4 +0.02 literal)"),
    ("CONVOUT-IIB", "iib", "OPTION (ii-b), not applied, for main: 0.19|0.36|0.5 -> 0.19|0.33|0.6 (Epoch per-unit; others 0.073)"),
    ("CONVOUT-IIC", "iic", "OPTION (ii-c), not applied, for main: 0.19|0.36|0.5 -> 0.19|0.34|0.6 (Epoch per-unit; others 0.087)"),
]
for step, tag, what in STEPS:
    note = (f"conv.output_mh100e_q {what}; merged integration model ce964a8a (f1rebase in, nonfab_unit output), M x TC, "
            "seed 1 x 1,000, paired; inside main's gate (q16 +/-0.15, q28 +/-0.3)")
    for r in csv.DictReader(open(D.format(tag))):
        if r["side"] in ("china", "west", "relative"):
            g = abs(float(r["paired_diff_p50"])) > {"16": 0.15, "28": 0.3}.get(r["q"], 1e9)
            rows.append(dict(step=step, decision_id="D-RS-CONVOUT-02c/02e", q=r["q"], side=r["side"], old_p50=r["old_p50"],
                             new_p50=r["new_p50"], paired_p50=r["paired_diff_p50"], paired_p05=r["paired_diff_p05"],
                             paired_p95=r["paired_diff_p95"], note=note.replace("inside main's gate", "OVER main's gate") if g else note))
w = csv.DictWriter(open(P, "w", newline=""), cols, lineterminator="\n"); w.writeheader(); w.writerows(rows)
print(len(rows), "rows;", sum("OVER" in r["note"] for r in rows), "over the gate")
