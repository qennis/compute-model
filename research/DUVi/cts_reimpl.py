"""The CTS report's calculation (Brown and Khan 2026, Appendices D and F) re-implemented as stated.

Run from the repository root:  PYTHONPATH=. python research/DUVi/cts_reimpl.py
Prints a comparison and writes research/DUVi/cts_reimpl_out.csv (published vs re-implemented, one row per number).

What is stated and what is not.  The report gives every input as P10/P50/P90 and says positive inputs are fitted in log
space and yields in logit space (p.81, 100,000 draws).  It does not say how the upper and lower halves join (we use a
two-piece distribution, the same as Appendix E, p.90), whether inputs are correlated (we draw them independently, with
the inputs that are shared between tool types shared within a draw) or what the smooth rise to mature levels looks like.
The equations of p.84-86 and p.116 are images and are missing from the text; the forms used here are rebuilt from the
surrounding words and checked against the published tables.  Where a choice had to be made it is a named option below, and
the output records every option that was run.
"""

import csv
from pathlib import Path

import numpy as np
from scipy.stats import norm

ROOT = Path(__file__).resolve().parents[2]
N = 100_000
Z90 = norm.ppf(0.9)
rng = np.random.default_rng(20261022)


# ------------------------------------------------------------------ distributions
def two_piece(q: tuple, u: np.ndarray, space: str = "log") -> np.ndarray:
    """Value at quantile u of a two-piece normal in log (positive) or logit (yield, in percent) space."""
    lo, mid, hi = q
    if space == "log":
        f, g = np.log, np.exp
    else:

        def f(x):
            x = np.asarray(x, float) / 100
            return np.log(x / (1 - x))

        def g(y):
            return 100 / (1 + np.exp(-y))

    z = norm.ppf(u)
    s_lo = (f(mid) - f(lo)) / Z90
    s_hi = (f(hi) - f(mid)) / Z90
    return g(f(mid) + np.where(z < 0, z * s_lo, z * s_hi))


def draw(q, space="log", u=None):
    return two_piece(q, rng.uniform(1e-6, 1 - 1e-6, N) if u is None else u, space)


def pct(x):
    return tuple(float(np.percentile(x, p)) for p in (10, 50, 90))


# ------------------------------------------------------------------ Appendix D
# (published P10/P50/P90, page) keyed by label.  Inputs are Tables 16-22.
PUB_D = {
    "T15 leading 2050i/2100i 910C-eq/month": ((34e3, 42e3, 54e3), 81),
    "T15 leading 1980i 910C-eq/month": ((30e3, 37e3, 47e3), 81),
    "T15 China 2050i/2100i 910C-eq/month": ((10e3, 14e3, 19e3), 81),
    "T15 China 1980i 910C-eq/month": ((6e3, 10e3, 15e3), 81),
    "T19 leading 2050i dies/month": ((204e3, 258e3, 332e3), 84),
    "T19 leading 1980i dies/month": ((160e3, 213e3, 280e3), 84),
    "T19 SMIC N+2 2050i dies/month": ((90e3, 128e3, 179e3), 84),
    "T19 SMIC N+2 1980i dies/month": ((54e3, 98e3, 152e3), 84),
    "T22 leading 2050i stacks/month": ((406e3, 527e3, 703e3), 85),
    "T22 leading 1980i stacks/month": ((374e3, 484e3, 647e3), 85),
    "T22 CXMT 2050i stacks/month": ((144e3, 209e3, 302e3), 85),
    "T22 CXMT 1980i stacks/month": ((89e3, 159e3, 254e3), 85),
    "T23 leading 2050i logic 910C-eq": ((102e3, 129e3, 166e3), 86),
    "T23 leading 1980i logic 910C-eq": ((80e3, 106e3, 140e3), 86),
    "T23 leading 2050i memory 910C-eq": ((51e3, 66e3, 88e3), 86),
    "T23 leading 1980i memory 910C-eq": ((47e3, 61e3, 81e3), 86),
    "T23 SMIC 2050i logic 910C-eq": ((45e3, 64e3, 89e3), 86),
    "T23 SMIC 1980i logic 910C-eq": ((27e3, 49e3, 76e3), 86),
    "T23 CXMT 2050i memory 910C-eq": ((18e3, 26e3, 38e3), 86),
    "T23 CXMT 1980i memory 910C-eq": ((11e3, 20e3, 32e3), 86),
}


def loss(u, p10=0.6, p50=0.8, p90=0.9):
    """Footnote 126/134: the extra yield-loss factor of 1980i against 2050i/2100i at SMIC/CXMT (0.6/0.8/0.9 at P10/50/90)."""
    return two_piece((p10, p50, p90), u, "log")


def appendix_d(coupled: bool = False) -> dict:
    """Appendix D end to end.  coupled=True draws every input at one common quantile (upper bound on the spread)."""
    u0 = rng.uniform(1e-6, 1 - 1e-6, N)

    def d(q, space="log"):
        return draw(q, space, u0 if coupled else None)

    n_l, dpw_l = d((32, 38, 45)), d((76, 80, 85))
    n_h, dpw_h = d((15, 19, 23)), d((550, 575, 610))
    pack_lead, pack_cn = d((97, 98, 99), "logit") / 100, d((65, 75, 85), "logit") / 100
    back_lead, back_cn = d((90, 95, 99), "logit") / 100, d((70, 80, 90), "logit") / 100
    out = {}
    for tool, expo_q in (("2050i", (135e3, 150e3, 180e3)), ("1980i", (131e3, 145e3, 174e3))):
        e = d(expo_q)
        u_y = u0 if coupled else rng.uniform(1e-6, 1 - 1e-6, N)
        if tool == "2050i":
            y_lead = two_piece((74, 80, 86), u_y, "logit") / 100
            y_cn = two_piece((30, 40, 50), u_y, "logit") / 100
            f_lead = d((90, 95, 99), "logit") / 100
            f_cn = d((35, 45, 55), "logit") / 100
        else:
            y_lead = two_piece((57, 69, 78), u_y, "logit") / 100
            y_cn = two_piece((18, 32, 45), u_y, "logit") / 100
            f_lead = d((85, 90, 95), "logit") / 100
            f_cn = d((21, 36, 50), "logit") / 100
        wafers_l = e / n_l
        wafers_h = e / n_h
        for where, y, f, back, pack in (
            ("leading", y_lead, f_lead, back_lead, pack_lead),
            ("China", y_cn, f_cn, back_cn, pack_cn),
        ):
            dies = wafers_l * dpw_l * y
            stacks = wafers_h * dpw_h * f * back / 8  # 8 DRAM dies per 8-Hi stack
            logic = dies / 2  # 2 logic dies per 910C
            mem = stacks / 8  # 8 stacks per 910C
            blended = logic * mem / (logic + mem) * pack  # fleet split in inverse proportion to throughput
            lab = "SMIC N+2" if where == "China" else "leading"
            lab_m = "CXMT" if where == "China" else "leading"
            out[f"T19 {lab} {tool} dies/month"] = dies
            out[f"T22 {lab_m} {tool} stacks/month"] = stacks
            out[f"T23 {'SMIC' if where == 'China' else 'leading'} {tool} logic 910C-eq"] = logic
            out[f"T23 {lab_m} {tool} memory 910C-eq"] = mem
            out[f"T15 {where} {'2050i/2100i' if tool == '2050i' else '1980i'} 910C-eq/month"] = blended
    return out


# ------------------------------------------------------------------ Appendix F
YEARS = list(range(2026, 2036))
# Table 47, China's annual NXT:1980i-equivalent imports (p.118): published
T47 = {
    "Imports banned": [0] * 9,
    "2024-2025 Pace": [90] * 9,
    "Diminished": [55, 50, 50, 50, 50, 50, 50, 50, 50],
    "Robust": [90, 90, 99, 109, 120, 132, 145, 159, 175],
    "Acceleration": [120, 150, 195, 254, 330, 428, 557, 724, 941],
}


def imports_rule(name: str) -> list:
    """Table 47 from the rules in the text (p.118-119): ASML 130/169/220 systems in 2026/27/28, then growth g;
    China's share s of them.  Robust: 90 in 2027-28 then +10%; Acceleration: 70% of ASML; Diminished: not reproducible."""
    asml = {2026: 130.0, 2027: 169.0, 2028: 220.0}
    g, s = {"Robust": (0.10, 0.40), "Acceleration": (0.30, 0.70), "Diminished": (0.0, 0.25)}.get(name, (0, 0))
    out = []
    for y in range(2027, 2036):
        a = asml.get(y, 220.0 * (1 + g) ** (y - 2028))
        out.append(s * a)
    if name == "2024-2025 Pace":
        return [90.0] * 9
    if name == "Imports banned":
        return [0.0] * 9
    if name == "Robust":  # 90 held through 2028 ("healthy growth from the 2024-25 baseline"), then +10% a year
        return [90.0, 90.0] + [90.0 * (1 + g) ** k for k in range(1, 8)]
    return out


def smooth(k: float, kind: str, ramp: float = 5.0) -> float:
    """Share of the way from the 2026 (Chinese) level to the mature level at year 2026+k, k=0..5 (p.116: 'smoothly')."""
    t = min(max(k / ramp, 0.0), 1.0)
    t2 = min(max((k - 0.25) / ramp, 0.0), 1.0)  # the same ramp starting a quarter of a year into 2026 (a fit, see reproduction.md)
    return {
        "linear": t,
        "smoothstep": 3 * t * t - 2 * t**3,
        "quadratic": t * t,
        "smoothstep_shifted": 3 * t2 * t2 - 2 * t2**3,
    }[kind]


# H100-equivalents per Ascend 910C: the text gives 800 TFLOPS FP16 (p.36 fn 57) against 989 for an H100 (p.9 fn 9) = 0.809.
H_STATED = 800 / 989

PUB_F = {  # Table 45, existing stockpile, "Physical ceiling" rows and "Mobilization" rows (million H100-eq), P10/P50/P90
    ("ceiling", 2026): (13, 23, 38),
    ("ceiling", 2027): (16, 28, 47),
    ("ceiling", 2028): (25, 42, 69),
    ("ceiling", 2029): (39, 62, 102),
    ("ceiling", 2030): (54, 85, 141),
    ("ceiling", 2031): (61, 99, 169),
    ("ceiling", 2032): (63, 102, 181),
    ("ceiling", 2033): (64, 105, 194),
    ("ceiling", 2034): (65, 109, 208),
    ("ceiling", 2035): (66, 112, 224),
    ("mobilization", 2026): (2, 4, 7),
    ("mobilization", 2030): (27, 44, 73),
    ("mobilization", 2035): (44, 80, 164),
    ("baseline", 2026): (0, 1, 2),
    ("baseline", 2030): (8, 12, 22),
    ("baseline", 2035): (12, 24, 49),
}
PUB_F_BANNED_CEILING = {2026: (1, 1, 3), 2030: (10, 16, 26), 2035: (13, 21, 42)}  # new 2026 imports only


def throughput_paths(dd: dict, kind: str, ramp: float = 5.0):
    """Per-tool-year 910C-eq throughput in each year (millions of chips per tool-year) for 1980i and 2050i/2100i."""
    p = {}
    for tool, key in (("1980i", "1980i"), ("2100", "2050i")):
        cn, lead = (
            dd[f"T15 China {'1980i' if key == '1980i' else '2050i/2100i'} 910C-eq/month"],
            dd[f"T15 leading {'1980i' if key == '1980i' else '2050i/2100i'} 910C-eq/month"],
        )
        p[tool] = [(cn + smooth(k, kind, ramp) * (lead - cn)) * 12 / 1e6 for k in range(10)]
    return p


def appendix_f(dd: dict, kind: str, h_per_chip: float, coupled_stock: bool = False, g_fixed=None, ramp: float = 5.0, service_loss: float = 0.0) -> dict:
    """Physical-ceiling output (million H100-eq) from the existing stockpile and from 2026 imports, by year."""
    u = rng.uniform(1e-6, 1 - 1e-6, N)
    stock = two_piece((249, 270, 294), u if coupled_stock else rng.uniform(1e-6, 1 - 1e-6, N), "log")
    g = draw((0.01, 0.03, 0.08), "log") if g_fixed is None else g_fixed
    paths = throughput_paths(dd, kind, ramp)
    keep = 1.0 - service_loss  # share of throughput kept, applied to every tool from 2027 (an illustration, not in the report)
    res = {}
    new26 = draw((56, 58, 60))  # imports after Q1 2026, 1980i-equivalent
    for k, y in enumerate(YEARS):
        perf = h_per_chip * (1 + g) ** k * (keep if y >= 2027 else 1.0)
        res[("ceiling", y)] = (stock * paths["1980i"][k] + 28 * paths["2100"][k]) * perf
        w = 0.5 if y == 2026 else 1.0  # half weight in the delivery year
        res[("banned_new", y)] = w * new26 * paths["1980i"][k] * perf
        for name, imp in T47.items():  # newly imported tools, Table 47 as published, full weight after the delivery year
            n_eff = w * new26 + sum(imp[v - 2027] * (0.5 if v == y else 1.0) for v in range(2027, y + 1))
            res[("new", name, y)] = n_eff * paths["1980i"][k] * perf
    return res


def implied_h(dd: dict, kind: str) -> float:
    """H100-eq per 910C-eq that makes the ceiling's P50 equal the published 2031 P50 (99)."""
    r = appendix_f(dd, kind, 1.0)[("ceiling", 2031)]
    return 99 / float(np.percentile(r, 50))


PUB_NEW = {  # Table 45, "Physical ceiling" rows, production from newly imported DUVi, P10/P50/P90 (p.115)
    ("Imports banned", 2030): (10, 16, 26),
    ("Imports banned", 2035): (13, 21, 42),
    ("2024-2025 Pace", 2030): (65, 103, 171),
    ("2024-2025 Pace", 2035): (175, 302, 601),
    ("Diminished", 2030): (41, 66, 109),
    ("Diminished", 2035): (105, 180, 355),
    ("Robust", 2030): (68, 108, 180),
    ("Robust", 2035): (232, 400, 792),
    ("Acceleration", 2030): (113, 179, 299),
    ("Acceleration", 2035): (694, 1200, 2393),
}
# Table 45 rows: (label, [existing, indigenous, Robust-imports triples], published Total triple)
ADD = [
    ("2030 Baseline", [(8, 12, 22), (0, 0, 0), (9, 17, 31)], (17, 29, 53)),
    ("2030 Mobilization", [(27, 44, 73), (0, 0, 1), (35, 55, 93)], (62, 99, 167)),
    ("2030 Physical ceiling", [(54, 85, 141), (0, 0, 1), (68, 108, 180)], (122, 193, 322)),
    ("2033 Baseline", [(11, 19, 38), (0, 1, 3), (26, 51, 103)], (37, 71, 144)),
    ("2035 Baseline", [(12, 24, 49), (2, 4, 13), (42, 86, 189)], (56, 114, 251)),
    ("2035 Mobilization", [(44, 80, 164), (6, 15, 40), (154, 283, 580)], (204, 378, 784)),
    ("2035 Physical ceiling", [(66, 112, 224), (8, 20, 55), (232, 400, 792)], (306, 532, 1071)),
    ("2026 Physical ceiling", [(13, 23, 38), (0, 0, 0), (1, 1, 3)], (14, 24, 41)),
]
# Table 45 P50, existing stockpile: Physical ceiling, Mobilization and Baseline rows, 2026-2035 (for the implied AI share)
P50_CEIL = [23, 28, 42, 62, 85, 99, 102, 105, 109, 112]
P50_MOB = [4, 8, 19, 29, 44, 55, 60, 66, 73, 80]
P50_BASE = [1, 1, 4, 8, 12, 16, 18, 19, 21, 24]


def main() -> None:
    rows = []

    def add(table, label, pub, got, page, note=""):
        rows.append(
            {
                "table": table,
                "row": label,
                "pub_p10": pub[0],
                "pub_p50": pub[1],
                "pub_p90": pub[2],
                "reimpl_p10": round(got[0], 2),
                "reimpl_p50": round(got[1], 2),
                "reimpl_p90": round(got[2], 2),
                "p50_ratio": round(got[1] / pub[1], 3) if pub[1] else "",
                "page": page,
                "note": note,
            }
        )

    print("== Appendix D (per-scanner throughput), independent inputs")
    dd = appendix_d()
    for lab, (pub, page) in PUB_D.items():
        add("D independent", lab, pub, pct(dd[lab]), page)
        print(f"{lab:42s} pub {pub[1]:>9,.0f}  got {pct(dd[lab])[1]:>9,.0f}  ratio {pct(dd[lab])[1] / pub[1]:.3f}")
    ddc = appendix_d(coupled=True)
    for lab, (pub, page) in PUB_D.items():
        add("D comonotone", lab, pub, pct(ddc[lab]), page, "every input at one common quantile")
    spread = [(pct(dd[k])[2] / pct(dd[k])[0]) / (v[0][2] / v[0][0]) for k, v in PUB_D.items()]
    spreadc = [(pct(ddc[k])[2] / pct(ddc[k])[0]) / (v[0][2] / v[0][0]) for k, v in PUB_D.items()]
    print(f"P90/P10 spread, ours/published: independent median {np.median(spread):.2f}, comonotone {np.median(spreadc):.2f}")

    print("\n== Table 47 (imports) from the stated rules")
    for name, pubv in T47.items():
        got = imports_rule(name)
        flag = [round(g - p, 1) for g, p in zip(got, pubv, strict=True)]
        print(f"{name:16s} diff (rule - published), 2027..2035: {flag}")
        for y, g_, p_ in zip(range(2027, 2036), got, pubv, strict=True):
            rows.append(
                {
                    "table": "T47 imports",
                    "row": f"{name} {y}",
                    "pub_p50": p_,
                    "reimpl_p50": round(g_, 1),
                    "p50_ratio": round(g_ / p_, 3) if p_ else "",
                    "page": 118,
                }
            )

    print("\n== Appendix F, Physical ceiling from the existing stockpile (million H100-eq)")
    for kind in ("linear", "smoothstep", "quadratic", "smoothstep_shifted"):
        h_imp = implied_h(dd, kind)
        print(f"ramp {kind:10s}: H100-eq per 910C needed to hit the published 2031 cell = {h_imp:.3f} (stated 800/989 = {H_STATED:.3f})")
        for hname, h in (("stated 0.809", H_STATED), (f"implied {h_imp:.3f}", h_imp)):
            res = appendix_f(dd, kind, h)
            line = []
            for y in YEARS:
                pub = PUB_F[("ceiling", y)]
                got = pct(res[("ceiling", y)])
                add(f"F ceiling [{kind}, h {hname}]", f"existing stockpile {y}", pub, got, 114 if y < 2031 else 115, f"ramp {kind}; H100e/chip {hname}")
                line.append(f"{y}:{got[1]:.0f}/{pub[1]}")
            print(f"   h {hname:14s} " + " ".join(line))
            for y, pub in PUB_F_BANNED_CEILING.items():
                add(f"F ceiling banned [{kind}, h {hname}]", f"2026 imports only {y}", pub, pct(res[("banned_new", y)]), 114 if y < 2031 else 115)
            if kind == "smoothstep_shifted" and hname.startswith("implied"):
                print("   newly imported tools, Physical ceiling, P50 got/published (table 45):")
                for (name, y), pub in PUB_NEW.items():
                    got = pct(res[("new", name, y)])
                    add("F ceiling new imports [smoothstep_shifted, implied h]", f"{name} {y}", pub, got, 115)
                    print(f"      {name:15s} {y}: {got[1]:7.0f} / {pub[1]:<6} ratio {got[1] / pub[1]:.2f}")

    print("\n== Total column of Table 45 against the sum of its three component columns (Robust imports), P10/P50/P90")
    for lab, comps, tot in ADD:
        sums = tuple(sum(c[i] for c in comps) for i in range(3))
        print(f"   {lab:28s} sum of components {sums}  published total {tot}  {'exact' if sums == tot else 'differs'}")
        rows.append(
            {
                "table": "T45 additivity",
                "row": lab,
                "pub_p10": tot[0],
                "pub_p50": tot[1],
                "pub_p90": tot[2],
                "reimpl_p10": sums[0],
                "reimpl_p50": sums[1],
                "reimpl_p90": sums[2],
                "page": 115,
                "note": "sum of component quantiles",
            }
        )

    print("\n== Sensitivity of the Physical-ceiling outputs, P50, million H100-eq (ramp shape smoothstep_shifted, h implied)")
    h = implied_h(dd, "smoothstep_shifted")
    base = appendix_f(dd, "smoothstep_shifted", h)
    cases = {
        "central": {},
        "performance factor 0% a year": {"g_fixed": 0.0},
        "performance factor 1% a year": {"g_fixed": 0.01},
        "performance factor 8% a year": {"g_fixed": 0.08},
        "no convergence (China 2026 levels throughout)": {"ramp": 1e9},
        "convergence by 2035, not 2031": {"ramp": 9.0},
        "H100-eq per 910C as stated (0.809)": {"_h": H_STATED},
        "servicing loss 5% from 2027 (our litho.service_loss low)": {"service_loss": 0.05},
        "servicing loss 50% from 2027 (central)": {"service_loss": 0.5},
        "servicing loss 100% from 2027 (high)": {"service_loss": 1.0},
    }
    for lab, kw in cases.items():
        kw = dict(kw)
        hh = kw.pop("_h", h)
        r = appendix_f(dd, "smoothstep_shifted", hh, **kw)
        e35 = float(np.percentile(r[("ceiling", 2035)], 50))
        n35 = float(np.percentile(r[("new", "Robust", 2035)], 50))
        e30 = float(np.percentile(r[("ceiling", 2030)], 50))
        b35 = float(np.percentile(base[("ceiling", 2035)], 50))
        print(f"   {lab:58s} stockpile 2030 {e30:6.0f}  2035 {e35:6.0f} ({e35 / b35:4.2f}x)  Robust new imports 2035 {n35:6.0f}")
        rows.append(
            {
                "table": "F sensitivity",
                "row": lab,
                "reimpl_p50": round(e35, 1),
                "p50_ratio": round(e35 / b35, 3),
                "page": 116,
                "note": f"stockpile ceiling P50 2035; 2030 {e30:.0f}; Robust new imports 2035 {n35:.0f}",
            }
        )

    print("\n== Log-width ln(P90/P10): re-implementation (independent draws) against published")
    r0 = appendix_f(dd, "smoothstep_shifted", h)
    for y in (2026, 2030, 2035):
        pub = PUB_F[("ceiling", y)]
        got = pct(r0[("ceiling", y)])
        print(f"   stockpile ceiling {y}: ours {np.log(got[2] / got[0]):.2f}  published {np.log(pub[2] / pub[0]):.2f}")

    print("\n== Implied AI share of the existing stockpile (published Mobilization / Physical ceiling, P50)")
    print("   Mobilization:", [round(m / c, 2) for m, c in zip(P50_MOB, P50_CEIL, strict=True)], "(text: 0.52 in 2030, 0.72 in 2035)")
    print("   Baseline    :", [round(m / c, 2) for m, c in zip(P50_BASE, P50_CEIL, strict=True)], "(text: 0.10 AI use x ~0.4 in advanced fabs in 2026)")
    for y, m, b, c in zip(YEARS, P50_MOB, P50_BASE, P50_CEIL, strict=True):
        rows.append({"table": "F implied AI share", "row": f"Mobilization/ceiling {y}", "pub_p50": round(m / c, 3), "page": 114})
        rows.append({"table": "F implied AI share", "row": f"Baseline/ceiling {y}", "pub_p50": round(b / c, 3), "page": 114})

    pd_path = ROOT / "research/DUVi/cts_reimpl_out.csv"
    cols = ["table", "row", "pub_p10", "pub_p50", "pub_p90", "reimpl_p10", "reimpl_p50", "reimpl_p90", "p50_ratio", "page", "note"]
    with open(pd_path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    print("\nwrote", pd_path.relative_to(ROOT), len(rows), "rows")


if __name__ == "__main__":
    main()
