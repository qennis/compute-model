"""Writes research/PX2/claims_px2b_15b.csv (lane PX2b, D-RS-PX2-15b, Fable F-06): PX2-SC-SCOPE-2 and -3 re-issued with corrected
locators (quote, value and grade unchanged), superseding the originals. Run from the repository root."""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
src = {r["claim_id"]: r for r in csv.DictReader(open(ROOT / "research/PX2/claims_px2b.csv", newline=""))}
cols = list(next(iter(src.values())).keys())
LOC = {"PX2-SC-SCOPE-2": "Printed p. 30 (PDF p. 31), text under Table 8",
       "PX2-SC-SCOPE-3": "Endnote 113, printed p. 49 (PDF p. 50)"}
out = []
for cid, loc in LOC.items():
    r = dict(src[cid])
    r.update(claim_id=f"{cid}-q1", page_or_figure=loc, supersedes=cid,
             notes=r["notes"] + f" Locator corrected (was '{src[cid]['page_or_figure']}'); quote and value unchanged. Lane PX2b, D-RS-PX2-15b (Fable F-06).")
    out.append(r)
with open(ROOT / "research/PX2/claims_px2b_15b.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, cols, lineterminator="\n"); w.writeheader(); w.writerows(out)
print(len(out))
