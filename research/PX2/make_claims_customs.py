"""Writes research/PX2/claims_customs.csv (lane PX2, D-RS-PX2-01 3(c)): China's imports of lithography machines (HS 84862031 + 84862039)
from the Netherlands, units and USD m, by year 2012-2025 and by quarter of 2026, each line quoted from the manual evkit capture of
research/PX2/data/china_litho_imports_nl_jp.csv (C-16ea2805c31159da; built by make_customs_table.py from UN Comtrade's tariff-line
responses in research/PX2/data and from trade_data/clean_v2's GACC months). Grade B: the project's own tabulation of official customs
data (a manual capture cannot be A). Run from the repository root."""
import csv
import glob
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CID = "C-16ea2805c31159da"
p = glob.glob(str(ROOT / "evidence/evkit/store" / CID[2:4] / CID / "payload.*"))[0]
lines = open(p, encoding="utf-8").read().splitlines()
hdr = lines[0].split(",")
COLS = ["claim_id", "quantity", "item", "value", "low", "high", "unit", "uncertainty_type", "as_of", "source_title", "url", "date",
        "page_or_figure", "quote", "quote_en", "source_type", "provenance", "grade", "derivation", "depends_on", "verifier_status",
        "verifier_notes", "supersedes", "notes", "capture_id"]
rows = []
for ln in lines[1:]:
    r = dict(zip(hdr, ln.split(",")))
    if r["partner"] != "NLD":
        continue
    per = r["period"]
    b = dict(source_title="China customs (GACC) via UN Comtrade tariff-line data (to 2023) and GACC's statistics portal (2024 on): imports of HS 84862031 + 84862039 by origin, tabulated by lane PX2",
             url="local:research/PX2/data/china_litho_imports_nl_jp.csv", date="2026-12", page_or_figure=f"row NLD {per}", quote=ln, quote_en="",
             source_type="government statistics", provenance="independent", grade="B", derivation="sum over months and the two 8-digit lines (make_customs_table.py)",
             depends_on="", verifier_status="unverified", verifier_notes="", supersedes="", low="", high="", capture_id="", as_of=per,
             notes=f"{r['months']} months; source {r['source']}. Manual capture of the file: C-16ea2805c31159da.")
    if r["units"]:
        rows.append(dict(b, claim_id=f"PX2-CU-NL-{per}-U", item=f"china.imports.litho.nld.units.{per}", quantity=f"China's imports of lithography machines from the Netherlands, {per} (units)",
                         value=float(r["units"]), unit="systems", uncertainty_type="point"))
    rows.append(dict(b, claim_id=f"PX2-CU-NL-{per}-V", item=f"china.imports.litho.nld.usd_m.{per}", quantity=f"China's imports of lithography machines from the Netherlands, {per} (USD m)",
                     value=float(r["usd_m"]), unit="USD m", uncertainty_type="point"))
with open(ROOT / "research/PX2/claims_customs.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, COLS, extrasaction="ignore")
    w.writeheader()
    for r in rows:
        w.writerow({c: r.get(c, "") for c in COLS})
print(len(rows))
