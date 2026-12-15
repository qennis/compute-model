"""Lane D1e (D-RS-D1E-01/-02): the end-2026 in-China stock split by source, mapped from CTS and IFP onto the model's definition, and
the widen-only union with the prior range. Reads only evidence/tables/evidence.csv (rows D1E-*); prints and writes split.csv.

Model definition (pipeline/levels/china.py stock0): in-China base stock, shipped (sales / production counted in the year made, as
Q4-D-001-c1 counts), 8-bit compute, licensed without the licence-free RTX-class cards (the model's conv.compliant_stock0), smuggled
= data-centre chips. Shares are unit-free, so B300e (CTS) and H100e (IFP) need no conversion.
- CTS, shipped basis: domestic = Chinese designers' sales to date (Table A40); licensed = legal sales by year (Table A26) less the
  RTX GPUs; smuggled = Table A27's arrivals, data-centre chips (2023 and 2024 are all data-centre).
- IFP: domestic stock; licensed = legal stock through 2025 + H200s x 1.0 H100e (the 2026 RTX cards left out); smuggled stock.
Ranges, as D-RS-D1-05 built them: one stream at its low or high, the others central. CTS's smuggled share range is its own model's
p10-p90 (Table A23, installed basis; the shipped p10 / p90 of a sum of four years is not published).

D-RS-D1E-04 (after Fable's check, CHECK_D1E_FABLE.csv): CTS and IFP are not independent on the quantity that moves the shares (IFP's
2026 domestic production is set for consistency with TrendForce, CTS's base, and its other-designer uplift is CTS's construct; their
licensed and smuggled legs both rest on Epoch), and no primary source supports the domestic level on its own, so the central stays the
prior's (Q4's 61 / 27 / 12) and only the widening stands (CONVENTIONS.md section 2). The mapping's sensitivities are written to
split_sensitivity.csv (D-RS-D1E-04 item 5).
"""
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
E = {r["evidence_id"]: r for r in csv.DictReader((ROOT / "evidence/tables/evidence.csv").open()) if r["evidence_id"].startswith("D1E-")}
v = lambda i, k="value": float(E[i][k])  # noqa: E731
PRIOR = {"domestic": (0.5, 0.61, 0.72), "smuggled": (0.18, 0.27, 0.38), "licensed": (0.08, 0.12, 0.18)}   # D-RS-D1-05


def shares(domestic, smuggled, licensed):
    d, s, lic = domestic, smuggled, licensed
    t = d + s + lic
    return {"domestic": d / t, "smuggled": s / t, "licensed": lic / t}


def one_at_a_time(lv):
    """lv: {k: (low, central, high)} levels -> {k: (share low, share central, share high)}, the stream itself moved."""
    c = {k: lv[k][1] for k in lv}
    out = {}
    for k in lv:
        lo = shares(**{**c, k: lv[k][0]})[k]
        hi = shares(**{**c, k: lv[k][2]})[k]
        out[k] = (lo, shares(**c)[k], hi)
    return out


# CTS, shipped basis (B300e)
cts_dom = (v("D1E-CTS-009", "low"), v("D1E-CTS-009"), v("D1E-CTS-009", "high"))
leg_ids = ["D1E-CTS-010", "D1E-CTS-011", "D1E-CTS-012", "D1E-CTS-013", "D1E-CTS-015"]
rtx_ids = ["D1E-CTS-014", "D1E-CTS-016"]
cts_lic = tuple(sum(v(i, k) for i in leg_ids) - sum(v(i, k) for i in rtx_ids) for k in ("low", "value", "high"))
smg_ids = ["D1E-CTS-018", "D1E-CTS-019", "D1E-CTS-020", "D1E-CTS-022"]
cts_smg = tuple(sum(v(i, k) for i in smg_ids) for k in ("low", "value", "high"))
cts = one_at_a_time({"domestic": cts_dom, "smuggled": cts_smg, "licensed": cts_lic})
cts["smuggled"] = (v("D1E-CTS-005", "low"), cts["smuggled"][1], v("D1E-CTS-005", "high"))
# IFP (H100e)
ifp_dom = (v("D1E-IFP-001", "low"), v("D1E-IFP-001"), v("D1E-IFP-001", "high"))
ifp_smg = (v("D1E-IFP-007", "low"), v("D1E-IFP-007"), v("D1E-IFP-007", "high"))
ifp_lic = tuple(v("D1E-IFP-004", k) + v("D1E-IFP-006", k) * 1.0 for k in ("low", "value", "high"))
ifp = one_at_a_time({"domestic": ifp_dom, "smuggled": ifp_smg, "licensed": ifp_lic})

rows = []
print("levels  CTS (B300e, shipped):", [round(x) for x in cts_dom], [round(x) for x in cts_smg], [round(x) for x in cts_lic])
print("levels  IFP (H100e):", ifp_dom, ifp_smg, ifp_lic)
cen = {k: PRIOR[k][1] for k in PRIOR}          # D-RS-D1E-04: no independent basis to move the central
sys.path.insert(0, str(ROOT))
from pipeline.levels.china import range_rule_ok  # noqa: E402

for k in PRIOR:
    lo = min(PRIOR[k][0], cts[k][0], ifp[k][0])
    hi = max(PRIOR[k][2], cts[k][2], ifp[k][2])
    rows.append(dict(row=f"levels.stock0_share.{k}", cts_low=cts[k][0], cts_central=cts[k][1], cts_high=cts[k][2],
                     ifp_low=ifp[k][0], ifp_central=ifp[k][1], ifp_high=ifp[k][2], prior=" | ".join(map(str, PRIOR[k])),
                     new_low=round(lo - 0.005, 2) if round(lo, 2) > lo else round(lo, 2), new_central=round(cen[k], 3),
                     new_high=round(hi + 0.005, 2) if round(hi, 2) < hi else round(hi, 2),
                     range_rule_ok=range_rule_ok(f"levels.stock0_share.{k}")))
for r in rows:
    print({k: (round(x, 4) if isinstance(x, float) else x) for k, x in r.items()})
print("sum of new centrals:", round(sum(r["new_central"] for r in rows), 4))
with (Path(__file__).with_name("split.csv")).open("w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    for r in rows:
        w.writerow({k: (round(x, 4) if isinstance(x, float) else x) for k, x in r.items()})


# mapping sensitivities (D-RS-D1E-04 item 5; Fable's FAIL 5): domestic / smuggled / licensed shares under each choice
B = lambda ids, k="value": sum(v(i, k) for i in ids)  # noqa: E731
S = []
OTHER = {"CTS, installed (Table A23 as published)": "installed basis (65% of a year's sales) incl. RTX: another definition",
         "CTS, installed, legal RTX out": "installed basis (65% of a year's sales): another definition",
         "Epoch only, end-2025 (primary rows)": "end-2025, Huawei + Cambricon only: another date and coverage"}


def sens(name, d, sm, lic, note):  # noqa: E302
    sh = shares(d, sm, lic)
    S.append(dict(variant=name, domestic=round(sh["domestic"], 4), smuggled=round(sh["smuggled"], 4), licensed=round(sh["licensed"], 4),
                  admitted=name not in OTHER, note=note + ("; not admitted to the ranges (D-RS-D1E-06): " + OTHER[name] if name in OTHER else "")))
sens("CTS, shipped, the lane's mapping", cts_dom[1], cts_smg[1], cts_lic[1], "A40 median + sums of A26 / A27 centrals, RTX out")
sens("CTS, shipped, with smuggled RTX 5090s", cts_dom[1], cts_smg[1] + B(["D1E-CTS-021", "D1E-CTS-023"]), cts_lic[1], "RTX 5090s are smuggled, not licence-free")
sens("CTS, shipped, smuggled at CTS's installed median scaled (550k / 432k)", cts_dom[1], cts_smg[1] * 550 / 432, cts_lic[1],
     "median-consistent: CTS's smuggled median is above the sum of its centrals")
sens("CTS, installed (Table A23 as published)", B(["D1E-CTS-001", "D1E-CTS-002"]), v("D1E-CTS-004"), v("D1E-CTS-003"), "incl. RTX; 65% of a year's sales")
sens("CTS, installed, legal RTX out", B(["D1E-CTS-001", "D1E-CTS-002"]), v("D1E-CTS-004"), v("D1E-CTS-003") - 0.65 * v("D1E-CTS-016") - v("D1E-CTS-014"),
     "legal RTX removed (2026 at 65%)")
sens("IFP, the lane's mapping", ifp_dom[1], ifp_smg[1], ifp_lic[1], "RTX out, H200 1.0 H100e")
sens("IFP, pre-control A100s out", ifp_dom[1], ifp_smg[1], ifp_lic[1] - 22900, "72,696 A100s, 22.9k H100e")
sens("Q4 (Q4-D-001-c1, the prior)", 0.61, 0.27, 0.12, "research/Q4/vintage_stock.csv centrals")
sens("Epoch only, end-2025 (primary rows)", 742900, 660000, 391600, "D1E-P-001, D1E-EPO-001, D1E-P-003: Huawei + Cambricon only; end-2025, not end-2026")
with (Path(__file__).with_name("split_sensitivity.csv")).open("w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(S[0]))
    w.writeheader()
    w.writerows(S)
for x in S:
    print(x)
