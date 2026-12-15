"""Lane D1e (D-RS-D1E-03 item 3, D-RS-D1E-05): the gap between the model's in-China AI chip stock at end-2026 and CTS's and IFP's,
decomposed by flow. Writes research/D1E/total_gap.csv: one row per flow x comparator (gap_m_h100e = ours minus theirs, M H100e) and a
reconciling total row per comparator (its gap is the sum of the flows' gaps and equals the headline difference exactly).

Basis of the comparison: shipped (sales / production counted in the year made, no installation lag, no retirement), in China, every
chip except the licence-free RTX-class cards (the model carries them apart as conv.compliant_stock0) and compute rented abroad
(conv.rent_stock0). That is Q4's scope (Q4-D-001-c1) and the gate's "end-2026 equivalent" (pipeline.levels.extract.gate), CTS's
shipped sums ex-RTX (about 3.5M H100e; main's reference) and IFP's stock ex-RTX (3.2M).
- Ours: Q4's vintage rows (research/Q4/vintage_stock.csv, centrals; the composition behind Q4-D-001-c1) by flow, plus two method
  rows: Q4's Monte Carlo P50 (4.14M) over the sum of its centrals, and the model's draws (gate P50, mean of 5 seeds x 2,000) over Q4's P50.
- CTS: Tables A28 (TrendForce's Huawei + Cambricon, x 1.35 for other designers), A40 (sold to date, a model median), A26 (legal),
  A27 (smuggled), in B300e x 2.5 H100e (CTS: "One B300e corresponds to about 2.5 H100e").
- IFP: end-2025 domestic stock = Epoch's Huawei + Cambricon (743k), 2026 production 986k (other designers 191k), legal through 2025
  402k (incl. 72,696 pre-control A100s, 22.9k H100e), H200 100k, smuggled 663k + 341k.
"""
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
V = list(csv.DictReader((ROOT / "research/Q4/vintage_stock.csv").open()))
E = {r["evidence_id"]: r for r in csv.DictReader((ROOT / "evidence/tables/evidence.csv").open()) if r["evidence_id"].startswith("D1E-")}
ev = lambda i: float(E[i]["value"])  # noqa: E731
B = 2.5                                  # CTS's H100e per B300e (USC1-CTS-018; 5000/1979 = 2.527 would add 1%)
Q4_P50 = 4.14                            # Q4-D-001-c1, end-2026, in China, every chip (research/Q4/work/stock_derivations.txt)
GATE_P50 = [4.258, 4.290, 4.268, 4.136, 4.267]   # gate, stock_def all, "end-2026 equivalent", seeds 1-5 x 2,000 (D-RS-D1E-02 item 5)
OURS = sum(GATE_P50) / len(GATE_P50)


def q4(pred):
    rows = [r for r in V if r["kind"] in ("stock", "proj") and r["location"] != "offshore" and pred(r)]
    ids = sorted({c.strip() for r in rows for c in r["claim_ids"].split(";") if c.strip()})
    grades = sorted({r["grade"].split(" ")[0] for r in rows})
    return sum(float(r["h100e_central"]) for r in rows) / 1e6, "; ".join(ids), "/".join(grades)


hc = lambda r: r["vendor"] in ("Huawei", "Cambricon")  # noqa: E731
y26 = lambda r: r["period"].startswith("2026")  # noqa: E731
pre = lambda r: r["period"] in ("pre-2022", "2022") and "A100" in r["chip_model"]  # noqa: E731
FLOWS = [  # flow, our selector, CTS (M H100e), IFP (M H100e), primary basis
    ("domestic: Huawei + Cambricon, sold to end-2025", lambda r: r["stream"] == "domestic" and hc(r) and not y26(r),
     (8300 + 11300 + 50500 + 165900) * B / 1e6, 0.743,
     "Epoch AI chip-sales data (D1E-P-001, B): Huawei + Cambricon through 2025Q4 742.9k H100e (597.6k-945.3k), = IFP's 743k and "
     "Q4's Epoch-based rows; CTS: TrendForce shipments (purchased, paywalled; relayed in CTS Table A28, D1E-CTS-024), 236.0k B300e"),
    ("domestic: other designers (T-Head, Kunlunxin, Hygon, MetaX, Enflame ...), sold to end-2025",
     lambda r: r["stream"] == "domestic" and not hc(r) and not y26(r), 0.35 * (8300 + 11300 + 50500 + 165900) * B / 1e6, 0.0,
     "IDC via Reuters (D1E-P-010..014, C): 2025 domestic 1.65M cards, Huawei 812k, T-Head 265k (units, not compute); Q4 per-unit "
     "compute grade D; CTS x1.35 on TrendForce (D1E-CTS-025, CTS judgement); IFP's end-2025 stock is Epoch's, which covers Huawei and "
     "Cambricon only, so IFP counts none before 2026"),
    ("domestic: Huawei + Cambricon, 2026", lambda r: r["stream"] == "domestic" and hc(r) and y26(r), 330400 * B / 1e6, 0.986 - 0.191,
     "Epoch AI chip-sales data (D1E-P-002, B): Huawei + Cambricon H1 2026 431.9k H100e (186k-726k); CTS: TrendForce 330.4k B300e "
     "(paywalled, D1E-CTS-024); IFP: Epoch's HBM model + 950PR 500k units set for consistency with TrendForce (D1E-IFP-010)"),
    ("domestic: other designers, 2026", lambda r: r["stream"] == "domestic" and not hc(r) and y26(r), 0.35 * 330400 * B / 1e6, 0.191,
     "IDC H1 2026 shares (Q4-1-034, C); CTS x1.35 (D1E-CTS-025) and IFP +30% (D1E-IFP-011) are the same TrendForce-based construct"),
    ("domestic: CTS model median (Table A40, 770k) over its sum of centrals (764.6k)", lambda r: False, (770000 - 764640) * B / 1e6, 0.0,
     "CTS Table A40 vs Table A28 (method)"),
    ("licensed: pre-control A100s (before Oct 2022)", lambda r: r["stream"] == "licensed" and pre(r), 0.0, 0.0229,
     "Nvidia FY2021-22 China revenue (Q4-1-017, A) with assumed data-centre share (D); Epoch owners 2022; CTS starts at Q4 2022 A800s"),
    ("licensed: China-spec chips Q4 2022 to 2025 (A800, H800, H20, MI308X)",
     lambda r: r["stream"] == "licensed" and not pre(r) and not r["period"].startswith("2026"),
     (3510 + 57300 + 62000 + 49000 - 12400) * B / 1e6, 0.402 - 0.0229,
     "Epoch AI chip-sales data (D1E-P-003, B): A800 + H800 + H20 + MI308X 391.6k H100e (306k-502k); Nvidia 10-K FY2026 and Q2 FY26 "
     "commentary (D1E-P-005, -006, A): $650M H20 outside China, about $60M licensed H20 to China; AMD Q4 2025 (D1E-P-008, A): MI308 "
     "China revenue about $390M"),
    ("licensed: H200s, 2026", lambda r: r["stream"] == "licensed" and r["period"].startswith("2026"), 31700 * B / 1e6, 0.1,
     "Nvidia Q3 FY27 CFO commentary (D1E-P-004, A): Data Center Hopper shipments to China $2.4B in Aug-Oct 2026; units need a price "
     "(not stated): $2.4B at $25-30k is 80-96k H200 = 0.08-0.10M H100e. Q4's 30k rests on the FT via TNW (C) and a projection (D) "
     "made before that filing; lane S0's S0-D-001 (0.114M) is context only, one price source for units (D-RS-S0-02f); this flow stays Q4's rows"),
    ("smuggled: data-centre chips to end-2025", lambda r: r["stream"] == "smuggled" and not y26(r), (23000 + 63000 + 190000) * B / 1e6, 0.663,
     "Epoch smuggling estimate (D1E-EPO-001, B): 660k H100e (290k-1.6M) through 2025, the base of all three"),
    ("smuggled: data-centre chips, 2026", lambda r: r["stream"] == "smuggled" and y26(r), 180000 * B / 1e6, 0.341,
     "No primary measure. Epoch chip-imports data (D1E-P-009, B): China 2.71M H100e cumulative customs arrivals to 2026Q2; CTS 2x "
     "Epoch's H1 imports (D1E-CTS-026, CTS judgement); IFP its own customs and leasing reading; Q4 a projection (D)"),
]
ZERO = [  # flows outside the compared scope in all three (gap 0), stated so the decomposition is complete
    ("RTX-class / compliant cards (outside all three sums)", "conv.compliant_stock0 (C): 0.22|0.34|0.50M H100e, carried apart; "
     "CTS legal RTX 106.9k B300e (0.27M) + smuggled RTX 5090s 53.1k (0.13M); IFP RTX-class 344k"),
    ("rented abroad (outside all three sums)", "conv.rent_stock0 (C) and the leased pool; CTS and IFP count it as remote access"),
    ("stockpile (zero at end-2026)", "the model's stockpile stream starts after t=0"),
    ("installation lag (all three on a shipped basis)", "CTS's published 1.5M B300e installed counts 65% of a year's sales at year-end; "
     "on CTS's installed basis the CTS figure is lower and the gap larger"),
    ("date convention (end-2026 in all three)", "the model's t=0 is end-2027Q1; the gate takes 2027Q1's in-China additions back out"),
]

rows = []
for comp, idx in (("CTS", 2), ("IFP", 3)):
    tot_o = tot_t = 0.0
    for f in FLOWS:
        o, ids, g = q4(f[1])
        t = f[idx]
        if comp == "IFP" and f[0].startswith("domestic: CTS model median"):
            continue
        rows.append(dict(flow=f"{f[0]} (vs {comp})", source=comp, ours_m_h100e=round(o, 4), theirs_m_h100e=round(t, 4),
                         gap_m_h100e=round(o - t, 4), driver_row="Q4 vintage rows -> conv.N_Z0_quarters.in_china x levels.stock0_share.*",
                         driver_evidence=ids, driver_grade=g, primary_basis=f[4]))
        tot_o += round(o, 4)
        tot_t += round(t, 4)
    m1 = round(Q4_P50 - tot_o, 4)
    rows.append(dict(flow=f"method: Q4's Monte Carlo P50 over the sum of its centrals (vs {comp})", source=comp, ours_m_h100e=m1,
                     theirs_m_h100e=0.0, gap_m_h100e=m1, driver_row="Q4-D-001-c1", driver_evidence="Q4-D-001-c1", driver_grade="D",
                     primary_basis="right-skewed ranges (domestic 2026 and smuggled highs) put the P50 above the sum of centrals"))
    m2 = round(OURS - Q4_P50, 4)
    rows.append(dict(flow=f"method: the model's draws over Q4's P50 (vs {comp})", source=comp, ours_m_h100e=m2, theirs_m_h100e=0.0,
                     gap_m_h100e=m2, driver_row="conv.N_Z0_quarters.in_china (C) x conv.output_mh100e_q (C)",
                     driver_evidence="Q4-P03; Q4-D-006", driver_grade="C",
                     primary_basis=f"gate P50 4.136-4.290 over 5 seeds (mean {OURS:.3f}) against Q4's 4.14"))
    for name, why in ZERO:
        rows.append(dict(flow=f"{name} (vs {comp})", source=comp, ours_m_h100e=0.0, theirs_m_h100e=0.0, gap_m_h100e=0.0,
                         driver_row="", driver_evidence="", driver_grade="", primary_basis=why))
    # D-RS-D1E-06: the legs at the model's own level (central share x the model's total), which spreads the two method rows over the
    # legs; reported beside the flows (gap_at_model_level_m_h100e), outside the reconciling column gap_m_h100e
    theirs_leg = {"domestic": sum(f[idx] for f in FLOWS if f[0].startswith("domestic")),
                  "smuggled": sum(f[idx] for f in FLOWS if f[0].startswith("smuggled")),
                  "licensed": sum(f[idx] for f in FLOWS if f[0].startswith("licensed"))}
    LEG = []
    from pipeline.levels.china import load_rows     # D-RS-S0-02: the rows' centrals as committed (were 0.61 / 0.27 / 0.12 hard-coded)
    cen = {k: load_rows()[f"levels.stock0_share.{k}"][1] for k in ("domestic", "smuggled", "licensed")}
    for leg, sh in cen.items():
        o = sh * OURS
        LEG.append(dict(flow=f"leg at the model's level: {leg}, central share {sh} x the model's P50 (vs {comp})", source=comp,
                        ours_m_h100e=round(o, 4), theirs_m_h100e=round(theirs_leg[leg], 4), gap_m_h100e=None,
                        gap_at_model_level_m_h100e=round(o - theirs_leg[leg], 4), driver_row=f"levels.stock0_share.{leg} x the run's total",
                        driver_evidence="Q4-D-001-c1", driver_grade="D",
                        primary_basis="the method rows spread over the legs in proportion to the shares; not in the reconciling sum"))
    flows = [r for r in rows if r["source"] == comp]
    o_all = round(sum(r["ours_m_h100e"] for r in flows), 4)
    t_all = round(sum(r["theirs_m_h100e"] for r in flows), 4)
    gap = round(sum(r["gap_m_h100e"] for r in flows), 4)
    assert abs(gap - (o_all - t_all)) < 1e-3 and abs(o_all - round(OURS, 4)) < 1e-3, (gap, o_all, t_all)
    rows.extend(LEG)
    rows.append(dict(flow=f"total, in China ex-RTX ex-rented, shipped, end-2026 (vs {comp})", source=comp, ours_m_h100e=o_all,
                     theirs_m_h100e=t_all, gap_m_h100e=gap, gap_at_model_level_m_h100e=round(sum(x["gap_at_model_level_m_h100e"] for x in LEG), 4),
                     driver_row="", driver_evidence="", driver_grade="",
                     primary_basis="reconciles: the flows' gaps (gap_m_h100e) sum to ours minus theirs; so do the legs at the model's level"))
out = Path(__file__).with_name("total_gap.csv")
with out.open("w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["flow", "source", "ours_m_h100e", "theirs_m_h100e", "gap_m_h100e", "gap_at_model_level_m_h100e",
                                      "driver_row", "driver_evidence", "driver_grade", "primary_basis"])
    w.writeheader()
    w.writerows(rows)
for r in rows:
    print(f"{r['flow'][:80]:80s} {r['ours_m_h100e']:8.3f} {r['theirs_m_h100e']:8.3f} {r['gap_m_h100e'] or 0:+8.3f} {r.get('gap_at_model_level_m_h100e') or 0:+8.3f}")
