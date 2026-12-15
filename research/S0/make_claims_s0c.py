"""Writes research/S0/claims_s0c.csv (lane S0, D-RS-S0-02d): S0-P-003, NVIDIA's 10-Q statement that it bears the 25% US tariff on
licensed H200s, read verbatim from F2-005's capture. Ingest: python -m pipeline.evidence.ingest research/S0/claims_s0c.csv --collection S0
--extractor "lane S0"."""
import csv
from pathlib import Path

COLS = ["claim_id", "quantity", "item", "value", "low", "high", "unit", "uncertainty_type", "as_of", "source_title", "url", "date",
        "page_or_figure", "quote", "quote_en", "source_type", "provenance", "grade", "derivation", "depends_on", "verifier_status",
        "verifier_notes", "supersedes", "notes", "capture_id"]
row = dict(
    claim_id="S0-P-003", item="nvidia.h200.china.us_import_tariff.borne_by_nvidia",
    quantity="US tariff on H200s shipped to China under the licensing program, and who bears it (NVIDIA: not passed to customers)",
    value=25, unit="percent", uncertainty_type="point", as_of="quarter ended 2026-07-26",
    source_title="NVIDIA Corp., Form 10-Q for the quarter ended 26 Jul 2026",
    url="https://www.sec.gov/Archives/edgar/data/1045810/000104581026000075/nvda-20260726.htm", date="2026-08",
    page_or_figure="Risk factors (export controls / China), the paragraph on the H200 licensing program",
    quote=("As a result, any H200s shipped under the new licensing program are subject to a 25% tariff upon importation into the United "
           "States. We have been unable to pass along any of the tariff to our customers"),
    source_type="company filing", provenance="independent", grade="A", verifier_status="unverified",
    capture_id="C-b3ab1d0507952026",
    notes=("D-RS-S0-02d: NVIDIA bears the tariff, so a customer's price per H200 is NVIDIA's revenue per chip; the reading of Reuters' "
           "USD 27,000 (RDR-033) as a price including the tariff (revenue 21.6k) is contradicted and not adopted. Replaces RENF-030 as that "
           "reason. Same capture as F2-005 (sha256 66cbd404...fa24; quote found in the payload, 6 Dec 2026)."))
out = Path(__file__).resolve().parent / "claims_s0c.csv"
with out.open("w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=COLS, quoting=csv.QUOTE_MINIMAL)
    w.writeheader()
    w.writerow({k: row.get(k, "") for k in COLS})
