"""Verify evidence rows XB5-001..015 and write superseding rows (verifier_status accepted / corrected) for the ingest script.

Checks:
- customs rows (XB5-001..011): the quoted record is panel row row_id in the pinned trade panel (PINS.csv sha256) with the quoted
  reporter, partner, flow, hs_code, period, value_usd and qty_kg; the claim's value equals data/customs_b5.csv's 2024 world value;
- the SMM row (XB5-012): the quote is in the archived capture (pipeline.evidence.quote_check.find on raw/sources/<id>/payload.html);
- judgement rows (XB5-013..015): low / high equal data/assumptions.csv and depends_on rows exist.
A row that fails is not superseded (printed). Usage: python -m econ.china_econ.verify_xb5 --out CLAIMS.csv [--panel PATH]
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

import pandas as pd

from econ.china_econ.build_customs import PANEL, check_pins, customs_table, load_panel

ROOT = Path(__file__).resolve().parents[2]
DATA = Path(__file__).resolve().parent / "data"


def main() -> None:
    """Command line: check rows XB5-001..015 and write the superseding rows to --out."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--panel", type=Path, default=PANEL)
    a = ap.parse_args()
    check_pins({"trade_panel": a.panel})
    ev = pd.read_csv(ROOT / "evidence/tables/evidence.csv", dtype=str, low_memory=False).fillna("")
    claims = pd.read_csv(DATA / "claims_xb5.csv", dtype=str).fillna("")
    panel = pd.read_parquet(a.panel).set_index("row_id")
    cust = customs_table(load_panel(a.panel))  # unrounded (customs_b5.csv is written to 6 significant figures)
    assume = pd.read_csv(DATA / "assumptions.csv").set_index("name")
    out, n, newid = [], len(claims), {}
    for _, c in claims.iterrows():
        cid, ok, note = c.claim_id, False, ""
        if c.url.startswith("local:"):
            rid = int(re.search(r"row_id (\d+)", c.page_or_figure).group(1))
            r = panel.loc[rid]
            q = dict(kv.split("=", 1) for kv in c.quote.split(" ") if "=" in kv)
            rec_ok = (
                q["reporter"] == r.reporter
                and q["partner"] == r.partner
                and q["flow"] == r.flow
                and q["hs_code"] == r.hs_code
                and q["period"] == r.period
                and abs(float(q["value_usd"]) - r.value_usd) < 1
                and abs(float(q["qty_kg"]) - r.qty_kg) < 1
            )
            inp = re.search(r"/ ([a-z_0-9]+) \(", c["item"]).group(1)
            v = cust[(cust.input == inp) & (cust.partner == "WLD") & (cust.year == 2024)].value_usd.sum() / 1e6
            val_ok = abs(v - float(c.value)) < 0.001
            ok = rec_ok and val_ok
            note = (
                f"Quoted record = trade panel row_id {rid} (panel sha256 pinned in econ/china_econ/data/PINS.csv): {'match' if rec_ok else 'MISMATCH'}; "
                f"value = 2024 world sum recomputed from the panel (build_customs, unrounded) {v:.3f} USD m: {'match' if val_ok else 'MISMATCH'}."
            )
        elif c.url:
            from pipeline.evidence.quote_check import extract, find

            sid = ev.loc[ev.evidence_id == cid, "source_id"].iloc[0]
            f = ROOT / "raw/sources" / sid / "payload.html"
            how, score = find(c.quote, extract(f))[:2]
            ok = score >= 1.0
            note = f"Quote found in the archived capture raw/sources/{sid}/payload.html ({how}, score {score:.2f})."
        else:
            name = re.search(r"assumption / (\S+)", c["item"]).group(1)
            ok = (
                float(c.low) == assume.loc[name, "low"]
                and float(c.high) == assume.loc[name, "high"]
                and all(d in set(ev.evidence_id) for d in filter(None, c.depends_on.split(";")))
            )
            note = f"Range equals econ/china_econ/data/assumptions.csv {name}; depends_on rows present. A judgement: checked for consistency only."
        print(cid, "PASS" if ok else "FAIL", note)
        if ok:
            n += 1
            newid[cid] = f"XB5-{n:03d}"
            out.append(
                {
                    **c.to_dict(),
                    "claim_id": f"XB5-{n:03d}",
                    "supersedes": cid,
                    "verifier_status": "accepted",
                    "verifier_notes": note + " Second-model check CHECK_B5.csv (checks 3c53ec2) reviewed the lane; this row re-checked by verify_xb5.py.",
                    "depends_on": ";".join(newid.get(d, d) for d in filter(None, c.depends_on.split(";"))),
                }
            )
    pd.DataFrame(out).reindex(columns=claims.columns).to_csv(a.out, index=False)
    print(f"{len(out)} superseding rows -> {a.out}")


if __name__ == "__main__":
    main()
