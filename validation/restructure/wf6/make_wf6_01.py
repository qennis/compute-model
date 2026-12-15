"""D-RS-WF6-01 (PF-RR-2): the six WF6 rows' denominator made 2026-consistent: input w NFG-017 (world demand 2025, 9,500 t/yr) ->
NFG-017-n1 (world demand 2026, over 11,000 t, the same sentence and capture), NFG-017 kept as context at the end of the evidence ids;
grade_cap's reason names the new row; the reason gains the derivation note. Values unchanged (0.0929 rounds to 0.10). Re-runnable
(idempotent). Run once from the repository root after the ingest; then python -m pipeline.derivations.generate --write."""

from __future__ import annotations

import csv
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
ROWS = ("west.wf6.china_share", "rc.share.wf6.us", "rc.share.wf6.jp", "rc.share.wf6.nl", "rc.share.wf6.kr", "rc.share.wf6.tw")
X = (335.6 + 45 + 100.7) * 12 / 9
OLD_W, NEW_W, C, S = 9500.0, 11000.0, 0.30, 0.65


def share(w: float) -> float:
    """China's WF6 share for world demand w."""
    return X / (w - (C * w - X) / S)


D_CN = (C * NEW_W - X) / S
TAG = (
    f" [lane WF6, D-RS-WF6-01, 2026-12-07 (PF-RR-2): the denominator made 2026-consistent. Every input of the formula is a 2026 "
    f"quantity (X = Jan-Sep 2026 exports annualised, {X:.1f} t/yr, RWFI-004 + RRTL-006-u1, B, tonnes; c = NFG-011 0.30, 2026, B; "
    f"s = NFG-014 0.65, 2026, C) except w, which was NFG-017's 2025 world demand (9,500 t/yr, 9,000-10,000, C). w is now "
    f"NFG-017-n1: world WF6 demand in 2026, 'projected to exceed 11,000 tons' (the same sentence of the same capture, "
    f"C-ce35b6e548082bd3; C; a lower bound; t/year); NFG-017 stays as context. Why: the share is one year's flows, China's 2026 "
    f"exports over the West's 2026 use (D340's quantity); a 2025 denominator against 2026 exports (+39% YoY Jan-Jul) mixes years "
    f"in a growing market and overstates the share. Computed: P = 0.30 x 11,000 = {C * NEW_W:,.0f} t, D_cn = ({C * NEW_W:,.0f} - "
    f"{X:.1f}) / 0.65 = {D_CN:,.1f} t, the West's use {NEW_W - D_CN:,.1f} t, share {share(NEW_W):.4f} (was {share(OLD_W):.4f} on "
    f"9,500 t), rounded to the nearest 0.05 (D-RS-RRTRIAGE-05) = 0.10: the central does not change. The rounded central is 0.10 "
    f"for any w from about 7,700 t to about 14,057 t; 2026 supply after Japan's exit (about 12,000 - 2,200 = 9,800 t, the same "
    f"capture) gives {share(9800):.3f}. Values unchanged.]"
)


def main() -> None:
    """Rewrite the six WF6 rows' evidence ids and reasons in derivations.csv."""
    p = ROOT / "evidence/tables/derivations.csv"
    d = pd.read_csv(p, dtype=str, keep_default_na=False)
    idx = d.index[d.param_id.isin(ROWS)]
    assert len(idx) == 6, len(idx)
    for i in idx:
        ids = d.at[i, "evidence_ids"].split(";")
        if "NFG-017-n1" not in ids:
            ids[ids.index("NFG-017")] = "NFG-017-n1"
            ids.append("NFG-017")
            d.at[i, "evidence_ids"] = ";".join(ids)
        a = json.loads(d.at[i, "args"])
        a["inputs"]["w"] = ["NFG-017-n1", 11000]
        a["grade_cap"]["reason"] = a["grade_cap"]["reason"].replace(
            "world demand (NFG-017, C, unverified)", "world demand 2026 (NFG-017-n1, C, unverified, a lower bound)"
        )
        d.at[i, "args"] = json.dumps(a)
        if TAG not in d.at[i, "reason"]:
            d.at[i, "reason"] += TAG
    d.to_csv(p, index=False, quoting=csv.QUOTE_ALL, lineterminator="\n")


if __name__ == "__main__":
    main()
