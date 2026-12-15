"""Lane PX2c (D-RS-PX2C-01). Writes research/PX2C/claims_px2c.csv:
- item 2: Table 7 / Table 8 locator corrections, <id>-l1 superseding <id> (quote, value, grade unchanged; capture C-106460ea05374484);
- item 1: PX2C-D-OWN-2021..2024 (litho_cn.vintage totals at their inputs' precision) superseding PX2-D-OWN28-2021..2024, and
  PX2C-D-NW0-CTSFIX3 superseding PX2-D-NW0-CTSFIX2;
- item 3: PX2C-D-NW0-4 superseding PX2-D-NW0-3 (read from research/PX2/fleet_derivation.csv, route chinese_owned_v2c; run
  research/PX2C/derive_nw0_4.py first).
Run from the repository root."""
import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
COLS = ["claim_id", "quantity", "item", "value", "low", "high", "unit", "uncertainty_type", "as_of", "source_title", "url", "date",
        "page_or_figure", "quote", "quote_en", "source_type", "provenance", "grade", "derivation", "depends_on", "verifier_status",
        "verifier_notes", "supersedes", "notes", "capture_id"]
ev = {r["evidence_id"]: r for r in csv.DictReader(open(ROOT / "evidence/tables/evidence.csv", newline=""))}
TAG = "Lane PX2c, D-RS-PX2C-01"
T8 = "Table 8, printed p. 30 (PDF p. 31)"
LOC = {"PT-P-102": T8, "PT-P-110": T8, "PT-P-111": T8,
       "PX2-SC-DRY-2022": T8, "PX2-SC-DRY-2023": T8, "PX2-SC-DRY-2024": T8,
       "PX2-SC-ALL-2022": T8, "PX2-SC-ALL-2023": T8, "PX2-SC-ALL-2024": T8,
       "PT-P-118": "Table 7, printed p. 29 (PDF p. 30, chart image, no text layer), measured"}
out = []
for old, loc in LOC.items():
    lf = json.loads(ev[old]["legacy_fields"])
    r = {c: lf.get(c, "") for c in COLS}
    r.update(claim_id=f"{old}-l1", page_or_figure=loc, supersedes=old, depends_on=lf.get("depends_on", ""),
             notes=(lf["notes"] + f" Locator corrected (was '{lf['page_or_figure']}'), verified on the captured PDF (52 pages; the table "
                    f"is on the page whose printed marker is '- {30 if 'Table 8' in loc else 29} -'); quote, value and grade unchanged. {TAG} item 2.").strip())
    out.append(r)


def down(x):
    return math.floor(round(x * 10, 6)) / 10


def up(x):
    return math.ceil(round(x * 10, 6)) / 10


def fmt(x):
    return f"{x:.1f}".rstrip("0").rstrip(".") if abs(x - round(x)) < 1e-9 else f"{x:.1f}"


# item 1. Totals: (point, low, high, how, depends). Subtraction (central, high) from D-RS-PX2-15 item 2 / PX2-D-OWN28-*.
TOT = {"2021": (16.0, 15.0, 17.0, "the committee's Table 7 bar for FY2021 measured 16.0 at its stated precision +/- 1 unit (PT-P-118-l1, B; no Table 8 share for FY2021)", "PT-P-118-l1"),
       "2022": (81 * 0.26, 81 * 0.255, 81 * 0.265, "ASML's 81 ArFi units (PT-P-109, exact count) x Table 8's 26% (PT-P-110-l1, a whole percent: 25.5-26.5%) = 21.06 (20.655-21.465)", "PT-P-109;PT-P-110-l1"),
       "2023": (125 * 0.45, 125 * 0.445, 125 * 0.455, "ASML's 125 ArFi units (PT-P-112, exact count) x Table 8's 45% (PT-P-111-l1, a whole percent: 44.5-45.5%) = 56.25 (55.625-56.875)", "PT-P-112;PT-P-111-l1"),
       "2024": (129 * 0.70, 129 * 0.695, 129 * 0.705, "ASML's 129 ArFi units (PT-P-112, exact count) x Table 8's 70% (PT-P-102-l1, a whole percent: 69.5-70.5%) = 90.3 (89.655-90.945)", "PT-P-112;PT-P-102-l1")}
SUB = {"2021": (2.0, 3.0), "2022": (0.0, 0.0), "2023": (2.55, 4.0), "2024": (1.7, 3.0)}
vals = {}
for y, (t, tl, th, how, dep) in TOT.items():
    sc, sh = SUB[y]
    c, lo, hi = round(t - sc, 1), down(tl - sh), up(th)
    vals[y] = (c, lo, hi)
    old = ev[f"PX2-D-OWN28-{y}"]
    out.append(dict(claim_id=f"PX2C-D-OWN-{y}", quantity=old["quantity"], item=f"china.duvi_imports.chinese_owned.t28p.{y}",
                    value=fmt(c), low=fmt(lo), high=fmt(hi), unit="systems", uncertainty_type="derived bound", as_of=y,
                    source_title="Lane PX2c, research/PX2C/claims_px2c.csv (make_claims_px2c.py)", url="local:research/PX2C/claims_px2c.csv",
                    date="2026-12", page_or_figure=f"PX2-CTS28-001..003, year {y}",
                    quote=f"total {t:.3f} ({tl:.3f}-{th:.3f}); subtraction {sc:.2f} (high {sh:.2f})", quote_en="",
                    source_type="computed from primaries and a CTS relay", provenance="independent", grade="C",
                    derivation=(f"{how}; less Shaanxi + Liaoning + j x Jiangsu of CTS Table 28 (central: P50s, j 0.85 = {sc:.2f}; high subtraction: "
                                f"P90s, j 1.00 = {sh:.2f}) -> central {t - sc:.3f}, written {fmt(c)}; low = total's low - high subtraction = "
                                f"{tl - sh:.3f} -> {fmt(lo)}; high = total's high (no subtraction) = {th:.3f} -> {fmt(hi)} (one decimal, ends rounded outward)"),
                    depends_on=f"{dep};PX2-CTS28-001;PX2-CTS28-002;PX2-CTS28-003", verifier_status="unverified", verifier_notes="",
                    supersedes=f"PX2-D-OWN28-{y}",
                    notes=(f"The total carried at its inputs' precision (D-RS-PX2C-01 item 1): the 20-F unit counts are exact, Table 8's shares are "
                           f"whole percents (+/- 0.5 point), the FY2021 chart reading +/- 1 unit. Was {old['value']} ({old['low']}-{old['high']}). "
                           f"Grade C: Table 28 is CTS's price-based mixture split. Customs (calendar) years are not ASML's fiscal years; 3 of 22 "
                           f"NXT:2050i are unassigned in CTS Table 27. Jiangsu includes Hua Hong Wuxi (Chinese-owned), allowed for by j. {TAG}."),
                    capture_id=""))
sc = sum(v[0] for v in vals.values())
sl = sum(v[1] for v in vals.values())
sh_ = sum(v[2] for v in vals.values())
fx = [343 - 184 + x + 47 for x in (sc, sl, sh_)]
out.append(dict(claim_id="PX2C-D-NW0-CTSFIX3", quantity=ev["PX2-D-NW0-CTSFIX2"]["quantity"], item="china.duvi_stock.chinese_owned.2027q1.cts_corrected.t28p",
                value=f"{fx[0]:.1f}", low=f"{fx[1]:.1f}", high=f"{fx[2]:.1f}", unit="systems", uncertainty_type="derived bound", as_of="2027Q1",
                source_title="Lane PX2c, research/PX2C/claims_px2c.csv (make_claims_px2c.py)", url="local:research/PX2C/claims_px2c.csv",
                date="2026-12", page_or_figure="PX2C-D-OWN-2021..2024",
                quote=f"343 - 184 + {sc:.1f} ({sl:.1f}-{sh_:.1f}) + 47", quote_en="", source_type="computed from primaries and a CTS relay",
                provenance="independent", grade="C",
                derivation=(f"343 (PT-CTS-101) - 184 (CTS Table 38, 2021-24) + {sc:.1f} (PX2C-D-OWN-2021..2024 centrals; lows {sl:.1f}, highs {sh_:.1f}) "
                            f"+ 47 (the row's 2026Q2-Q4 judgement)"),
                depends_on="PT-CTS-101;PX2C-D-OWN-2021;PX2C-D-OWN-2022;PX2C-D-OWN-2023;PX2C-D-OWN-2024", verifier_status="unverified",
                verifier_notes="", supersedes="PX2-D-NW0-CTSFIX2",
                notes=f"litho.N_W0's census-correction cross-check with the 2021-24 totals at their inputs' precision. Was 383.4 (379.6-389.6). {TAG} item 1.",
                capture_id=""))
# item 3
fd = {(r["period"], r["route"]): r for r in csv.DictReader(open(ROOT / "research/PX2/fleet_derivation.csv", newline=""))}
b = fd[("N_W0", "chinese_owned_v2c")]
o3 = json.loads(ev["PX2-D-NW0-3"]["legacy_fields"])
r = {c: o3.get(c, "") for c in COLS}
r.update(claim_id="PX2C-D-NW0-4", value=f"{float(b['value']):.4f}", low=f"{float(b['low']):.4f}", high=f"{float(b['high']):.4f}",
         item="china.duvi_stock.chinese_owned.end2026.v2c", source_title="Lane PX2c, research/PX2/fleet_derivation.csv (research/PX2C/derive_nw0_4.py)",
         page_or_figure="row N_W0,chinese_owned_v2c", quote=f"N_W0,chinese_owned_v2c,{float(b['value']):.4f},,,,,,{float(b['low']):.4f},{float(b['high']):.4f}",
         derivation=o3["derivation"].replace("2022 0.77 / 0.95 / 1.00, 2023-26 0.90 / 0.95 / 1.00", "2022-26 0.90 / 0.95 / 1.00")
                    + " [2022 low 0.77 -> 0.90 (D-RS-PX2C-01 item 3): the 0.77 was Table 37's value share of all lithography; on CTS Table 28 the "
                      "multinational provinces took no immersion-priced imports in 2022 (share 1.00), and 2023 / 2024 sit at 0.955 / 0.981, inside "
                      "0.90-1.00; the bracket is linear in the share, so low = 328.3807 + 21.06 x 0.13]",
         depends_on="PX2-D-NW0-3;PX2-D-2025-C2;PX2-D-2026-FY2;PX2-F-001;PX2-F-002;PX2-CTS28-001;PX2-CTS28-002;PX2-CTS28-003",
         supersedes="PX2-D-NW0-3", verifier_status="unverified", verifier_notes="", capture_id="",
         notes=o3["notes"] + f" Was 377.3879 (328.3807-443.8956). {TAG} item 3.")
assert "2022-26 0.90 / 0.95 / 1.00" in r["derivation"], r["derivation"]
out.append(r)
with open(ROOT / "research/PX2C/claims_px2c.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, COLS, lineterminator="\n")
    w.writeheader()
    w.writerows(out)
for r in out:
    print(r["claim_id"], r["value"], r["low"], r["high"], r["page_or_figure"][:60])
