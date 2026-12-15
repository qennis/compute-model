"""Lane PX3b (D-RS-PX3b-04, Fable's check): writes research/PX3/claims_px3b_fix.csv, the correcting rows: PX3-R-118 (the
Select Committee's Table 7, CTS's source for its Table 38), PX3-R-119..121 (supersede -101..103: verbatim quote, locator) and
PX3-R-122..124 (supersede -107..109: unrounded values, "within rounding"). Run from the repository root."""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
COLS = ["claim_id", "quantity", "item", "value", "low", "high", "unit", "uncertainty_type", "as_of", "source_title", "url", "date",
        "page_or_figure", "quote", "quote_en", "source_type", "provenance", "grade", "derivation", "depends_on", "verifier_status",
        "verifier_notes", "supersedes", "notes", "capture_id"]
SC_URL = ("https://chinaselectcommittee.house.gov/sites/evo-subsites/selectcommitteeontheccp.house.gov/files/evo-media-document/"
          "selling-the-forges-of-the-future.pdf")
SC_T = "House Select Committee on the CCP, Selling the Forges of the Future (7 Oct 2025)"
NOTE = "Lane PX3b, D-RS-PX3b-04 (Fable's check, CHECK_PX3B_FABLE.csv)."
rows = []
def add(**k):
    r = {c: "" for c in COLS}
    r.update(verifier_status="unverified", provenance="independent")
    r.update({a: str(b) for a, b in k.items()})
    rows.append(r)

add(claim_id="PX3-R-118", quantity="ASML immersion units to China by model, FY2021-24 (Select Committee Table 7, stacked chart): the "
    "source CTS's Table 38 reads; FY2023 total as measured", item="ASML immersion units to China by model (Table 7 chart)",
    value=53.9, low=53, high=55, unit="count", uncertainty_type="chart reading", as_of="2023", source_title=SC_T, url=SC_URL,
    date="2025-10-07", page_or_figure="Table 7 (printed p. 29, PDF p. 30, chart image, no data labels); text p. 28",
    quote="nearly tripling their orders for the NXT:1980i between 2023 and 2024", source_type="government report", grade="B",
    depends_on="PT-P-118", capture_id="C-106460ea05374484",
    notes=NOTE + " Table 7, 'ASML Immersion Lithography Systems to China -- Unit Volume by Model', is an image: the series by model "
    "(NXT2100i, NXT2050i, NXT1980ix) for FY2021-FY2024, 'to China'. Measured totals (PT-P-118, B; the row lane PX2 cites): 16.0 / "
    "21.0 / 53.9 / 90.0, about +-1 unit. CTS's Table 38 (2100i 0/0/6/0, 2050i 2/4/16/0, 1980i 14/17/35/90; totals 16/21/57/90) is "
    "CTS's reading of this chart, not of Table 8 (no model split, no FY2021). A chart reading of a grade-A document: B (PT-P-118's "
    "rule); the quote is the report's own words on the same series. Neither Table 7 ('to China') nor Table 8 ('to the PRC') says "
    "foreign-owned fabs are excluded.")
pct = {2022: 0.26, 2023: 0.45, 2024: 0.70}
units = {2022: 81, 2023: 125, 2024: 129}
for i, y in enumerate(pct):
    add(claim_id=f"PX3-R-1{19 + i}", quantity=f"PRC share of ASML's DUV immersion lithography system sales by unit volume, FY{y}",
        item="ASML immersion sales to the PRC, share of units", value=pct[y], unit="share", uncertainty_type="point", as_of=f"{y}",
        source_title=SC_T, url=SC_URL, date="2025-10-07",
        page_or_figure="Table 8, printed p. 30 (PDF p. 31); note 113 (endnote) at PDF p. 50",
        quote="DUV immersion 26% 45% 70% lithography", source_type="government report", grade="A", capture_id="C-106460ea05374484",
        supersedes=f"PX3-R-10{1 + i}",
        notes=NOTE + " Corrects PX3-R-10%d's quote and locator. The row label is 'DUV immersion lithography', wrapped over two lines in the PDF, so the text layer holds 'DUV immersion 26%% 45%% 70%% lithography' (quoted as stored; the full label is restored in the meaning)."
        " Note 113: the denominator is ASML's own units (2024 Annual Report, p. 67); 'The sales specific to China (the "
        "numerator) were available in data reviewed by the Select Committee.' Table 8 has no model split and no FY2021." % (1 + i))
for i, y in enumerate(pct):
    v = round(pct[y] * units[y], 2)
    lo, hi = round((pct[y] - 0.005) * units[y], 2), round((pct[y] + 0.005) * units[y], 2)
    add(claim_id=f"PX3-R-1{22 + i}", quantity=f"ASML ArF immersion systems sold to the PRC in {y} (Table 8 share x ASML 20-F units)",
        item="ASML immersion units to the PRC (derived)", value=v, low=lo, high=hi, unit="count",
        uncertainty_type="derived bound (percent rounding)", as_of=f"{y}", source_title="Lane PX3b derivation on PX3-R-119..121 and PX3-R-104..106",
        date="2026-12-06", source_type="derivation", grade="B", supersedes=f"PX3-R-10{7 + i}",
        derivation=f"{pct[y]} x {units[y]} = {v}; low / high at the share -/+ 0.5 point (Table 8 rounds to whole percent): {lo} / {hi}",
        depends_on=f"PX3-R-1{19 + i};PX3-R-10{4 + i}",
        notes=NOTE + " Our own arithmetic check on the Committee's Table 7 totals (PX3-R-118, PT-P-118: 21.0 / 53.9 / 90.0 for "
        "2022-24), independent of CTS's reading of that chart (CTS Table 38: 21 / 57 / 90). It agrees within the share's rounding "
        "for 2022 and 2024; for 2023 the rounding band 55.6-56.9 sits between the chart's ~54 and CTS's 57: not exact (56.25 rounds "
        "to 56). Corrects PX3-R-10%d, which called the agreement exact and attributed CTS's figures to Table 8." % (7 + i))
with open(ROOT / "research/PX3/claims_px3b_fix.csv", "w", newline="") as f:
    w = csv.DictWriter(f, COLS)
    w.writeheader()
    w.writerows(rows)
print(len(rows), "rows")
