"""Writes research/S0/claims_s0b.csv (lane S0, D-RS-S0-02b / -02c): S0-D-004, NVIDIA's filed Aug-Oct 2026 China Hopper dollars converted
to H200 units at two independent prices, Epoch's (PX1-P-022) and Reuters' (RDR-033), side by side; numbers from research/S0/s0.py.
Ingest: python -m pipeline.evidence.ingest research/S0/claims_s0b.csv --collection S0 --extractor "lane S0"."""
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import s0  # noqa: E402

COLS = ["claim_id", "quantity", "item", "value", "low", "high", "unit", "uncertainty_type", "as_of", "source_title", "url", "date",
        "page_or_figure", "quote", "quote_en", "source_type", "provenance", "grade", "derivation", "depends_on", "verifier_status",
        "verifier_notes", "supersedes", "notes", "capture_id"]

lo, c, hi = s0.H200["aug_oct"]
row = dict(
    claim_id="S0-D-004", item="china.licensed.h200.units.2026q3_aug_oct.two_prices",
    quantity="H200s shipped to China, Aug-Oct 2026: NVIDIA's filed USD 2.4bn of Data Center Hopper (D1E-P-004) / price, at Reuters' "
             "USD 27,000 per H200 (RDR-033); Epoch's price (PX1-P-022) in the derivation",
    value=round(s0.h200_reuters_q3), low=round(lo), high=round(hi), unit="chips", uncertainty_type="range derived", as_of="2026-10",
    source_title="Lane S0 derivation (research/S0/s0.py)", date="2026-12-06", source_type="derivation", provenance="independent",
    grade="B",
    derivation=(f"USD 2.4bn / 27,000 (Reuters, Dec 2025, RDR-033, B, captured C-cda8977cbbc13707) = {s0.h200_reuters_q3:,.0f}; "
                f"/ Epoch's 25,600 (22,000-30,000, PX1-P-022, B) = {c:,.0f} ({lo:,.0f}-{hi:,.0f}): the Reuters figure lies inside "
                f"Epoch's range. Calendar 2026 (May-Jul 20,000, Nov-Dec 0): {s0.h200_reuters_c:,.0f} vs {s0.h200_new[1]:,.0f} H100e, both "
                f"inside S0-D-001's {s0.h200_new[0]:,.0f}-{s0.h200_new[2]:,.0f}. Composition (S0-D-003's legs): Reuters "
                + " / ".join(f"{s0.new_c_reuters[k]:.4f}" for k in s0.ROWS) + ", Epoch " + " / ".join(f"{s0.new_c[k]:.4f}" for k in s0.ROWS)
                + "; both 0.60 / 0.26 / 0.14. Sensitivity, not adopted: 27k read as the buyer's price incl. the 25% US charge (RENF-030) "
                f"gives {s0.h200_tariff_q3:,.0f} Aug-Oct and " + " / ".join(f"{s0.new_c_tariff[k]:.4f}" for k in s0.ROWS)
                + " (0.59 / 0.26 / 0.15)."),
    depends_on="D1E-P-004;RDR-033;PX1-P-022;RENF-030;S0-D-001;S0-D-003", verifier_status="unverified",
    notes="D-RS-S0-02b / -02c (main's ruling on D-RS-D1E-04: units need a second price independent of Epoch). Reuters cites its own "
          "sources (people familiar, Dec 2025), not Epoch. Grade B: two independent B prices on A dollars agree to within 5%; the price "
          "is a Dec 2025 order price, not a 2026 invoice.")
out = Path(__file__).resolve().parent / "claims_s0b.csv"
with out.open("w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=COLS, quoting=csv.QUOTE_MINIMAL)
    w.writeheader()
    w.writerow({k: row.get(k, "") for k in COLS})
