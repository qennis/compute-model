"""Lane PX1 (coordinator's rulings 4 of round 1 and 1-3, 9 of round 2; D-RS-PX1-05): robustness of west_core.sales.2026 / .2027 on
the anchored series (research/PX1/make_derivations_px1_c.py), the 1 trillion USD floor and the commitments check, and the facts
behind the mapping. Replaces the rows with side = "robustness" in validation/restructure/px/px1_sales.csv (the effect rows are kept).
Run from the repository root: python research/PX1/make_sales_robustness.py
"""
import glob
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "validation" / "restructure" / "px" / "px1_sales.csv"
HERE = Path(__file__).resolve().parent
E = json.load(open(HERE / "epoch_inputs.json"))
K = 2.52653
d = pd.read_csv(glob.glob(str(ROOT / "evidence/evkit/store/ef/C-efd7a5221d1a2772/payload.*"))[0])
d["y"] = d["Start date"].str[:4].astype(int)
d["q"] = (d["Start date"].str[5:7].astype(int) - 1) // 3 + 1
H = "Compute estimate in H100e (median)"
nv = d[d["Chip manufacturer"] == "Nvidia"].copy()
nv["g"] = nv["Chip type"].map({"H100/H200": "H", "B200": "B", "B300": "B", "R200": "R"}).fillna("O")
PRICE = {"H100/H200": 25600, "B200": 37229, "B300": 43151, "R200": 75000}
w_oct = nv.apply(lambda x: 1.0 if (x.y, x.q) < (2025, 4) else (1 / 3 if (x.y, x.q) == (2025, 4) else 0.0), axis=1)
w_sep = nv.apply(lambda x: 1.0 if (x.y, x.q) < (2025, 4) else 0.0, axis=1)
cumH = float((nv["Number of Units"] * w_oct)[nv.g == "H"].sum())
cumB = {"oct": float((nv["Number of Units"] * w_oct)[nv.g == "B"].sum()), "sep": float((nv["Number of Units"] * w_sep)[nv.g == "B"].sum())}

DC = dict(q4fy26=62.3, q1=75.2, q2=89.0, q3=107.6, t3=115.8, o4=130.0)
C1, CFY26 = 60.4 / 75.2, 162361 / 193737
TR = (C1 - CFY26) / 2.5


def price_q(qq, kB=3e6 / cumB["oct"], kR=None, rub=75000, rubin_rev_share=None):
    """Anchored NVIDIA compute revenue per B300e in calendar 2026 quarter qq; Rubin's revenue share optionally reset."""
    kR = kB if kR is None else kR
    g = nv[(nv.y == 2026) & (nv.q == qq)]
    k = {"H": 4e6 / cumH, "B": kB, "R": kR, "O": 1.0}
    rev = {x: 0.0 for x in "HBRO"}
    b3e = {x: 0.0 for x in "HBRO"}
    for t, u, h, gg in zip(g["Chip type"], g["Number of Units"], g[H], g.g):
        rev[gg] += u * (rub if t == "R200" else PRICE.get(t, 0))
        b3e[gg] += h / K * k[gg]
    tot = sum(rev.values())
    if rubin_rev_share is not None and rev["R"] > 0:                 # rescale Rubin vs the rest to the requested revenue share
        fR = rubin_rev_share * tot / rev["R"]
        fO = (1 - rubin_rev_share) * tot / (tot - rev["R"])
        return tot / (b3e["R"] * fR + (b3e["H"] + b3e["B"] + b3e["O"]) * fO)
    return tot / sum(b3e.values())


def s26(kB=3e6 / cumB["oct"], kR=None, rub=75000, q4_rubin=None, trend=True, hw=0.97, o4=130.0, xs=0.675, ng=0.22):
    tr = TR if trend else 0.0
    c2, c3, c4 = C1 + tr, C1 + 2 * tr, C1 + 3 * tr
    Q2, Q3, Q4 = DC["q2"] * c2, DC["q3"] * c3, o4 * DC["q3"] / DC["t3"] * c4
    cq = [25 / 91 * 51.3 + 65 / 91 * 60.4, 26 / 91 * 60.4 + 65 / 91 * Q2, 26 / 91 * Q2 + 66 / 91 * Q3, 25 / 91 * Q3 + 67 / 98 * Q4]
    nvq = [hw * c * 1e9 / price_q(i + 1, kB, kR, rub, q4_rubin if i == 3 else None) for i, c in enumerate(cq)]
    non = E["NON"]["2026H1"] * (1 + (cq[2] + cq[3]) / (cq[0] + cq[1]))
    brg = (8.4 / 3 + 10.8 + 16.7 + 21.7 + 21.7 * 2 / 3) * xs * ng * 1e9 / 12719
    tot = sum(nvq) + non + brg
    return dict(nv=sum(nvq), other=non + brg, total=tot, q4=(nvq[3] + (non + brg) * cq[3] / sum(cq)) / tot, c4=c4,
                fy27c=60.4 + Q2 + Q3 + Q4)


def s27(g=0.12, s=0.6, rub=75000, b3=43151, kB=3e6 / cumB["oct"], hw=0.97):
    base = s26(kB=kB, rub=rub)
    d4 = DC["o4"] * DC["q3"] / DC["t3"] * 13 / 14
    G = 1 + g
    fy28dc = d4 * (G + G ** 2 + G ** 3 + G ** 4)
    cy27c = 11 / 12 * fy28dc * base["c4"] + 1 / 12 * base["fy27c"]
    p27 = 1 / (s / (rub / kB / 3.5) + (1 - s) / (b3 / kB))
    n = hw * cy27c * 1e9 / p27
    return dict(nv=n, total=n * (1 + base["other"] / base["nv"]), cy27c=cy27c,
                cy27dc=11 / 12 * fy28dc + 1 / 12 * (75.2 + 89.0 + 107.6 + DC["o4"] * DC["q3"] / DC["t3"]))


rows = []


def add(item, variant, value, unit, note=""):
    rows.append(dict(side="robustness", item=item, variant=variant, value=round(value, 4) if isinstance(value, float) else value,
                     unit=unit, note=note))


C26, C27 = s26(), s27()
add("sales.2026", "central", C26["total"], "B300e", f"NVIDIA {C26['nv']:.0f} + others {C26['other']:.0f}; calendar Q4 share {C26['q4']:.3f}")
V26 = [("blackwell_anchor_through_sep2025", dict(kB=3e6 / cumB["sep"]), "the CEO's 3 million read as through September (Epoch's units "
        f"to Sep: {cumB['sep']:.0f}): factor {3e6 / cumB['sep']:.3f} not {3e6 / cumB['oct']:.3f}"),
       ("rubin_unanchored", dict(kR=1.0), "Rubin at Epoch's units (factor 1), not Blackwell's correction"),
       ("compute_share_held_0.803", dict(trend=False), "Q2-Q4 fiscal 2027 at Q1's 0.803 instead of the trend"),
       ("q4_rubin_35pct", dict(q4_rubin=0.35), "calendar Q4 2026 with Rubin 35% of NVIDIA compute revenue (Epoch's partial Q4: 18%)"),
       ("q4_rubin_50pct", dict(q4_rubin=0.50), "calendar Q4 2026 with Rubin 50%"),
       ("rubin_65k", dict(rub=65000), "Epoch's central range for Rubin, low end ('a central range of $65k to $86.5k')"),
       ("rubin_86.5k", dict(rub=86500), "Epoch's central range, high end"),
       ("rubin_60k", dict(rub=60000), "Epoch's outer bound ('surprised if ... outside $60k to $100k')"),
       ("rubin_100k", dict(rub=100000), "Epoch's outer bound"),
       ("q4_outlook_-3pct", dict(o4=126.1), "NVIDIA's outlook band"), ("q4_outlook_+3pct", dict(o4=133.9), "NVIDIA's outlook band"),
       ("hardware_0.95", dict(hw=0.95), "Epoch's 95-99%"), ("hardware_0.99", dict(hw=0.99), "Epoch's 95-99%"),
       ("broadcom_non_google_0.15", dict(ng=0.15), "non-Google share of Broadcom XPUs (HSBC 0.22; 0.19-0.31 against Epoch's TPU rows)"),
       ("broadcom_non_google_0.31", dict(ng=0.31), "")]
for lab, kw, note in V26:
    x = s26(**kw)
    add("sales.2026", lab, x["total"], "B300e", f"ratio to central {x['total'] / C26['total']:.3f}; calendar Q4 share {x['q4']:.3f}. {note}")
add("sales.2027", "central (g 12%, Rubin 0.6)", C27["total"], "B300e", f"NVIDIA {C27['nv']:.0f}; calendar 2027 compute {C27['cy27c']:.1f} bn")
for lab, kw in (("g_4pct", dict(g=0.04)), ("g_21pct", dict(g=0.21)), ("rubin_share_0.5", dict(s=0.5)), ("rubin_share_0.9", dict(s=0.9)),
                ("rubin_65k", dict(rub=65000)), ("rubin_86.5k", dict(rub=86500)), ("rubin_60k", dict(rub=60000)), ("rubin_100k", dict(rub=100000)),
                ("low end (g 4%, s 0.5)", dict(g=0.04, s=0.5)), ("high end (g 21%, s 0.9)", dict(g=0.21, s=0.9))):
    x = s27(**kw)
    add("sales.2027", lab, x["total"], "B300e", f"ratio to central {x['total'] / C27['total']:.3f}; calendar 2027 Data Center {x['cy27dc']:.0f} bn")

# Hopper unrescaled (D-RS-PX1-07): the "West only" reading of the CEO's 4 million ("This doesn't include China and and and Asia, so
# this is just the West. ... This is just we're excluding China."), under which 4M is not a count of Epoch's H100 / H200 bucket
PRH = {"A100": {2022: 12247, 2023: 12247}, "A800": {2022: 12247, 2023: 12247}, "H100/H200": {2022: 29600, 2023: 30700, 2024: 28200, 2025: 25600},
       "H800": {2022: 29580, 2023: 29580}, "H20": {2024: 12200, 2025: 11400}, "B200": {2024: 37229, 2025: 37229}, "B300": {2025: 43151}}
FYc = {2023: 11317, 2024: 38950, 2025: 102196, 2026: 162361}
CYc = {2022: 11317, **{y: 11 / 12 * FYc[y + 1] + 1 / 12 * FYc[y] for y in (2023, 2024, 2025)}}
for y in (2022, 2023, 2024, 2025):
    m = nv.y == y
    rev = sum(u * PRH[t][y] for t, u in zip(nv[m]["Chip type"], nv[m]["Number of Units"]))
    vals = {}
    for lab, kH in (("central", 4e6 / cumH), ("hopper_unrescaled", 1.0)):
        b = (nv[m][H] / K * nv[m].g.map({"H": kH, "B": 3e6 / cumB["oct"], "R": 3e6 / cumB["oct"], "O": 1.0})).sum()
        vals[lab] = round((0.97 * CYc[y] * 1e6 / (rev / b) + E["NON"][str(y)]) / 1000) * 1000
    add(f"sales.{y}", "hopper_unrescaled (factor 1.0, the 'West only' reading)", float(vals["hopper_unrescaled"]), "B300e",
        f"central {vals['central']:,} (Hopper x {4e6 / cumH:.4f}); ratio {vals['hopper_unrescaled'] / vals['central']:.3f}. The central "
        "reads 'excluding China' as world less China: Epoch's H100 / H200 bucket already excludes the China-only parts (A800, H800, "
        "H20) and H100 / H200 sales to China were barred from Sep 2022, so the bucket and the CEO's count cover the same sales; "
        "'and Asia' is a spoken aside with no sign that Japan, Korea, Singapore, Taiwan or India are left out")

# the 1 trillion USD floor (the CEO at GTC 2026: 'At least $1 trillion', PX1-P-205; the CFO's 'foresee', PX1-P-010)
dc25 = 11 / 12 * 193.737 + 1 / 12 * 115.186
dc26 = 25 / 91 * 62.3 + 75.2 + 89.0 + 107.6 + 67 / 98 * 130.0 * 107.6 / 115.8
hop = d[(d["Chip type"].isin(["H100/H200", "H20"])) & (d.y.isin([2025, 2026]))]
hop_rev = sum(u * (25600 if t == "H100/H200" else 11400) for t, u in zip(hop["Chip type"], hop["Number of Units"])) / 1e9
br = dc25 + dc26 - hop_rev
add("check_1T.dc_revenue_cy2025", "filed", dc25, "USD bn", "11/12 FY2026 + 1/12 FY2025 Data Center (networking included)")
add("check_1T.dc_revenue_cy2026", "filed + outlook, day-weighted", dc26, "USD bn", "25 days of Q4 FY2026, Q1-Q3 FY2027, 67 of Q4 FY2027's 98 days")
add("check_1T.hopper_and_h20_cy2025_26", "Epoch units x prices", hop_rev, "USD bn", "Hopper / H20 revenue to take out")
add("check_1T.remaining_for_2027", "derived", 1000 - br, "USD bn",
    "1,000 less calendar 2025-26 Blackwell + Rubin Data Center revenue: a floor for 2027 if the CEO's 'At least $1 trillion' "
    "(GTC 2026, PX1-P-205) is read as Data Center revenue (the lane's reading; the CFO's later wording, 'the $1 trillion ... we "
    "foresee', has no 'at least')")
lo = s27(g=0.04, s=0.5)
add("check_1T.low_end_dc_2027", "g 4%, s 0.5", lo["cy27dc"], "USD bn", f"ratio to the floor {lo['cy27dc'] / (1000 - br):.3f}")
add("check_1T.central_dc_2027", "g 12%, s 0.6", C27["cy27dc"], "USD bn", f"ratio to the floor {C27['cy27dc'] / (1000 - br):.3f}")
commit_dc = 203 / (1 - 0.715) * 107.6 / 115.8
add("check_commitments.dc_fy2028", "inference (grade C)", commit_dc, "USD bn",
    "203 bn of supply and capacity commitments for fiscal 2028 (PX1-P-226) / (1 - 0.715 outlook margin, PX1-P-227) x Data Center's "
    "0.929 of revenue, if all consumed in the year")
add("check_commitments.units_2027", "s 0.6", C27["total"] * commit_dc / C27["cy27dc"], "B300e",
    "sales.2027 at the commitments-implied Data Center revenue (the range's high end must reach it)")
s9 = s27(s=0.9)
add("check_cts.47M_needs_dc_2027", "s 0.6", C27["cy27dc"] * 47e6 / C27["total"], "USD bn", "Data Center revenue CTS's 47M needs at the central mix")
add("check_cts.47M_needs_dc_2027", "s 0.9", s9["cy27dc"] * 47e6 / s9["total"], "USD bn", "at Rubin 0.9")
add("check_ceo_20M_dies.packages_2025_26", "derived", 10.7, "million GPU packages",
    "Blackwell + Rubin packages 2025-26 in this series (west_core.sales.2026's reason) against the CEO's 20M dies = 10M packages on "
    "500 bn booked in Oct 2025 (PX1-P-203); realised Blackwell + Rubin Data Center revenue about 528 bn (x 1.056 = 10.6M)")
add("check_shape.q4_share_2026", "observed (calendar, B300e)", C26["q4"], "share",
    "calendar Q4's share of 2026 sales in B300e (each quarter at its own mix); the model's Q4 weight at the 2027 central is 0.329; "
    "Rubin 35% / 50% of Q4 gives the shares in rows q4_rubin_35pct / 50pct")

add("def.dc_compute_revenue", "NVIDIA", "", "",
    "Data Center compute EXCLUDES networking: NVIDIA reports Data Center as compute + networking (10-K FY2026: 193,737 = 162,361 + "
    "31,376 USD million). Compute = GPUs, CPUs and their boards / systems, DGX Cloud and AI software (Epoch: 95-99% hardware, applied "
    "as 0.97). From Q2 FY2027 NVIDIA no longer splits compute from networking; Q2-Q4 carry the share on its trend (0.838 in FY2026, "
    f"0.803 in Q1 FY2027: {TR:+.4f} a quarter); holding 0.803 is the row compute_share_held_0.803.")
for fy, months in (("FY2023", "Feb 2022 - Jan 2023"), ("FY2024", "Feb 2023 - Jan 2024"), ("FY2025", "Feb 2024 - Jan 2025"),
                   ("FY2026", "Feb 2025 - Jan 2026"), ("FY2027 Q1", "26 Jan - 26 Apr 2026"), ("FY2027 Q2", "27 Apr - 26 Jul 2026"),
                   ("FY2027 Q3", "27 Jul - 25 Oct 2026"), ("FY2027 Q4", "26 Oct 2026 - 31 Jan 2027 (14 weeks; outlook)")):
    add("def.fiscal_to_calendar", fy, months, "", "2022-2025: calendar N = 11/12 FY(N+1) + 1/12 FY(N) (2022 = FY2023 alone); 2026 by "
        "calendar quarter, day-weighted; 2027 = 11/12 FY2028 + 1/12 FY2027")

old = pd.read_csv(OUT)
old = old[old["side"] != "robustness"] if "side" in old else old
out = pd.concat([old, pd.DataFrame(rows)], ignore_index=True)
out.to_csv(OUT, index=False, float_format="%.6g")
print(pd.DataFrame(rows)[["item", "variant", "value"]].to_string())
