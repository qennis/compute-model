"""Lane B3: register the toolmaker_revenue rows (params_econ/toolmaker_revenue.csv) in evidence/tables/parameter_rows.csv and
evidence/tables/derivations.csv (CONVENTIONS §2: new parameters need a row in both tables; values come from the derivation).
Idempotent: drops any earlier tm.* rows first. Then: python -m pipeline.derivations.generate --write.

Usage: python research/B3/build_rows.py
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

import pandas as pd

from pipeline.derivations.methods import _display, formula_value

ROOT = Path(__file__).resolve().parents[2]
FILE = "params_econ/toolmaker_revenue.csv"
TAG = " [new row, restructure lane B3 (D-B3-01..05): toolmaker_revenue]"
J = "pipeline.derivations.methods:judgement"
C = "pipeline.derivations.methods:computed"
A = "pipeline.derivations.methods:adopt_claim"
REL_EV = "B17-018;B3-E-004;B3-W-009"
REL_WHY = ("China's share of the service line over its share of all revenue. Only ASML lets it be computed (0.18 / 0.291 = 0.62, "
           "B17-018, B3-E-004); no other firm discloses China's share of its service revenue. Taken from ASML, widened to 0.4-1.0: "
           "China's installed base is younger than its 2023-25 buying (below 1), while AMAT said half of its FY2025 export-rule "
           "headwind was service (B3-W-009), so it is not small. Judgement (D-B3-03).")


def comp(inputs: dict, low: str, central: str, high: str) -> tuple[str, dict]:
    names = {k: float(v[1]) for k, v in inputs.items()}
    vals = tuple(formula_value(f, names) if f else None for f in (low, central, high))
    lo, c, hi = _display(vals, {})
    return C, {"inputs": {k: [e, str(x)] for k, (e, x) in inputs.items()}, "formula": {"low": low, "central": central, "high": high},
               "value_low": lo, "value_central": c, "value_high": hi}


def judge(lo, c, hi) -> tuple[str, dict]:
    return J, {"value_low": str(lo), "value_central": str(c), "value_high": str(hi)}


ROWS: list[tuple[str, str, str, tuple[str, dict], str]] = []      # (param, unit, note, (function, args), reason)


CAPS: dict[str, tuple[str, str]] = {}      # param -> (grade, reason): checker f6ab9ec item 1 (grade_cap, as other derivations)
JD = "the derivation is the lane's judgement (its text says D): the weakest grade, whatever the cited rows"
for _p in ("tm.amat.displace_bl", "tm.lam.w.etch", "tm.lam.displace_bl", "tm.kla.displace_bl", "tm.tel.backlog_years",
           "tm.tel.displace_bl", "tm.screen.displace_bl", "tm.kokusai.displace_bl", "tm.asmi.displace_bl", "tm.displace_lr",
           "tm.price_uplift", "tm.svc_parts_share"):
    CAPS[_p] = ("D", JD)
CAPS["tm.asml.china_rev"] = ("B", "its central is a guided share times a guided total and its low a half-year at an annual rate, not a full-year figure")
CAPS["tm.kla.backlog_years"] = ("B", "a proxy: KLA's order backlog includes service orders, divided by product revenue")
CAPS["tm.screen.backlog_years"] = ("C", "a proxy: group-wide contract liabilities (customer advances) stand in for SPE's undisclosed order backlog")


def add(param, unit, note, fa, reason, ev):
    if param in CAPS:
        g, why = CAPS[param]
        fa = (fa[0], {**fa[1], "grade_cap": {"grade": g, "reason": why}})
    ROWS.append((param, unit, note, fa, reason, ev))


# ---------------------------------------------------------------------------------------------------------------- ASML (EUR m)
add("tm.asml.china_rev", "EUR million a year", "ASML: China net sales (customer-facility location), no-shock base",
    comp({"h1": ("B17-016", 2883), "g": ("B17-019", 0.2), "sl": ("B3-L-008", 44000), "sh": ("B3-L-008", 45000),
          "y25": ("B3-E-003", 9519.7)}, "h1*2", "round(g * (sl + sh) / 2, 1)", "y25"),
    "Central: ASML's 2026 guidance, China about 20% (B17-019) of EUR 44-45bn total net sales (B3-L-008): 8,900. Low: H1 2026 at an "
    "annual rate (2 x 2,883, B17-016; China 15.9% of H1). High: 2025, the latest full year (B3-E-003). Re-centred on the checker's "
    "note (f6ab9ec): the newest data, not 2025, is the no-shock base.", "B17-019;B3-L-008;B17-016;B3-E-003")
add("tm.asml.svc_share", "share of revenue", "ASML: net service and field option sales over total net sales, 2025",
    comp({"svc": ("B3-E-008", 8193.0), "sys": ("B3-E-006", 24474.3)}, "", "round(svc / (svc + sys), 4)", ""),
    "2025 net service and field option sales over net system + service sales (B3-E-008, B3-E-006; A).", "B3-D-001;B3-E-008;B3-E-006")
add("tm.asml.svc_china_rel", "ratio", "ASML: China's share of the service line over China's share of all net sales",
    comp({"sl": ("B17-018", 0.11), "sc": ("B17-018", 0.18), "sh": ("B17-018", 0.2), "t": ("B3-E-004", 0.291)},
         "round(sl / t, 3)", "round(sc / t, 3)", "round(sh / t, 3)"),
    "China's share of installed base management (B17-018: 11-20%, 18% in 2025) over China's 29.1% of 2025 net sales (B3-E-004).",
    "B17-018;B3-E-004")
add("tm.asml.sys_rev", "EUR million a year", "ASML: net system sales 2025 (all customers; knock-on denominator)",
    (A, {}), "2025 net system sales (B3-E-006, A).", "B3-E-006")
add("tm.asml.w.litho", "share of China system sales", "ASML: ArF immersion share of its China system sales (the core's litho group)",
    comp({"ul": ("B17-021", 0.26), "uc": ("B17-021", 0.45), "uh": ("B17-021", 0.7), "arfi": ("B3-E-012", 10311.4),
          "c": ("B3-E-003", 9519.7), "svc": ("B17-017", 1420)},
         "round(ul * arfi / (c - svc), 3)", "round(uc * arfi / (c - svc), 3)", "round(uh * arfi / (c - svc), 3)"),
    "China's share of ASML's immersion units (B17-021: 26/45/70% across years) x 2025 ArFi system sales (B3-E-012) over China's "
    "2025 system sales (China net sales B3-E-003 less China service B17-017). Unit shares stand in for value shares (China buys no "
    "EUV, so its immersion tools are the high-value part of its purchases). The rest (dry ArF, KrF, i-line, metrology) is 'other'.",
    "B17-021;B3-E-012;B3-E-003;B17-017")
add("tm.asml.backlog_years", "years of system sales", "ASML: system backlog in years of system sales (displacement clock)",
    judge(1.0, 1.59, 2),
    "Central: system backlog at end 2025 over 2025 system sales, 38,797 / 24,474.3 = 1.59 (B3-E-017, B3-E-006). High: the 192 "
    "expert's ~2 years for immersion (B3-L-005-c1, C). Low: 1.0, as the backlog is mostly EUV and ASML adds 30% immersion capacity "
    "for 2027 (B3-E-020). Judgement on filing figures.", "B3-E-017;B3-E-006;B3-L-005-c1;B3-E-020")
add("tm.asml.displace_bl", "share", "ASML: share of lost China system sales re-sold to others while the backlog binds",
    judge(0.3, 0.8, 1.0),
    "The 192 expert (B3-L-005-c1, C): denied immersion tools ship to Korea etc., revenue goes up (near 1). ASML's own record runs the "
    "other way in time: China was filled at under 50% while demand exceeded supply (B3-W-025, B3-W-027) and took slots others "
    "deferred in 2023-24 (B3-W-026, B3-E-021, B3-E-022): slots move between customers when the market is tight. Low 0.3 for a "
    "slack immersion market (capacity +30% for 2027, B3-E-020). Judgement, grade C.",
    "B3-L-005-c1;B3-W-025;B3-W-026;B3-W-027;B3-E-021;B3-E-022;B3-E-020")

# ---------------------------------------------------------------------------------------------------------------- AMAT (USD m)
add("tm.amat.china_rev", "USD million a year", "AMAT: net revenue from China, no-shock base",
    comp({"y25": ("Q5-R3-023-c1", 8529), "y24": ("Q5-R3-023-c1", 10117), "y23": ("Q5-R3-023-c1", 7247)}, "y23", "y25", "y24"),
    "FY2023 / FY2025 / FY2024 China net revenue (Q5-R3-023-c1, A); central the latest full year.", "Q5-R3-023-c1")
add("tm.amat.svc_share", "share of revenue", "AMAT: Applied Global Services over net revenue, FY2025",
    comp({"ags": ("B3-L-002", 6385), "tot": ("RT7-036", 28368)}, "", "round(ags / tot, 4)", ""),
    "AGS (services, spares, factory automation software; B3-L-002) over FY2025 net revenue (RT7-036).", "B3-D-002;B3-L-002;RT7-036")
add("tm.amat.sys_rev", "USD million a year", "AMAT: Semiconductor Systems net revenue FY2025", (A, {}),
    "FY2025 Semiconductor Systems (B3-L-001, A).", "B3-L-001")
add("tm.amat.w.etch", "share of China system sales", "AMAT: etch share of its system sales (the core's etch group)",
    judge(0.12, 0.19, 0.25),
    "A record quarter above USD 1bn of etch (B3-L-004, B) is about 4bn a year, 0.19 of FY2025 system revenue (20,798, B3-L-001); "
    "range widened both ways (one record quarter; China's mix unknown). Judgement.", "B3-L-004;B3-L-001")
add("tm.amat.backlog_years", "years of system sales", "AMAT: Semiconductor Systems backlog over FY2025 system revenue",
    comp({"b": ("B3-L-003", 7105), "s": ("B3-L-001", 20798)}, "", "round(b / s, 2)", ""),
    "System backlog at 26 Oct 2025 over FY2025 system revenue (B3-L-003, B3-L-001; A).", "B3-D-008;B3-L-003;B3-L-001")
add("tm.amat.displace_bl", "share", "AMAT: share of lost China system sales re-sold while the backlog binds", judge(0, 0.2, 0.5),
    "Short backlog (0.34 years, B3-L-003). Lam's CEO: China spending lost to the 2022 rule was not re-spent elsewhere in 2023 "
    "(B3-W-014); KLA: tools can be re-allocated where supply is below demand (B3-W-019, B3-W-022). Judgement, D.",
    "B3-L-003;B3-W-014;B3-W-019;B3-W-022")

# ---------------------------------------------------------------------------------------------------------------- Lam (USD m)
add("tm.lam.china_rev", "USD million a year", "Lam: revenue from China (customer-facility location), no-shock base",
    comp({"y26": ("Q5-R3-024-c1", 7859811), "y25": ("Q5-R3-024-c1", 6205062)}, "round(y25 / 1000, 1)", "round(y26 / 1000, 1)",
         "round(y26 / 1000, 1)"),
    "FY2025 (low) and FY2026 (central = high: the latest and highest year) China revenue (Q5-R3-024-c1, A). FY2023 was 4,462.7 "
    "(B3-E-027), before the 2024-26 rise.", "Q5-R3-024-c1;B3-E-027")
add("tm.lam.svc_share", "share of revenue", "Lam: customer support-related revenue and other over revenue, FY2026",
    comp({"csr": ("B3-E-025", 8347202), "sys": ("B3-E-023", 14885488)}, "", "round(csr / (csr + sys), 4)", ""),
    "FY2026 customer support-related revenue and other (B3-E-025) over it plus systems revenue (B3-E-023). It includes Reliant "
    "(non-leading-edge) equipment as well as spares, upgrades and service, so it overstates the service line (B3-E-025 notes).",
    "B3-D-003;B3-E-025;B3-E-023")
add("tm.lam.sys_rev", "USD million a year", "Lam: systems revenue FY2026",
    comp({"sys": ("B3-E-023", 14885488)}, "", "round(sys / 1000, 1)", ""), "FY2026 systems revenue (B3-E-023, A).", "B3-E-023")
add("tm.lam.w.etch", "share of China system sales", "Lam: etch share of its system sales (the core's etch group)", judge(0.45, 0.6, 0.7),
    "Lam does not split etch from deposition (B3-E-023 notes). Etch is its larger line; YMTC's 2021 etch purchases were 46% Lam "
    "(c13-001). Judgement, D.", "c13-001;B3-E-023")
add("tm.lam.backlog_years", "years of system sales", "Lam: backlog in years of system sales", judge(0.1, 0.25, 0.5),
    "Lam reports no backlog; deferred revenue at end FY2026 is 2,434 against 14,885 of systems revenue (0.16; B3-E-029, B3-E-023). "
    "Judgement around it.", "B3-E-029;B3-E-023")
add("tm.lam.displace_bl", "share", "Lam: share of lost China system sales re-sold while the backlog binds", judge(0, 0.1, 0.4),
    "Lam's CEO: China spending lost to the Oct 2022 rule comes out of WFE, not re-spent by others in 2023 (B3-W-014, coded 0). "
    "Judgement, D.", "B3-W-014")

# ---------------------------------------------------------------------------------------------------------------- KLA (USD m)
add("tm.kla.china_rev", "USD million a year", "KLA: revenue from China (ship-to), no-shock base",
    comp({"y26": ("Q5-R3-025-c1", 4048358), "y25": ("Q5-R3-025-c1", 4042567), "y24": ("Q5-R3-025-c1", 4196727)},
         "round(y25 / 1000, 1)", "round(y26 / 1000, 1)", "round(y24 / 1000, 1)"),
    "FY2025 / FY2026 / FY2024 China revenue (Q5-R3-025-c1, A).", "Q5-R3-025-c1")
add("tm.kla.svc_share", "share of revenue", "KLA: service revenue over revenue, FY2026",
    comp({"svc": ("B3-E-033", 3125939), "prod": ("B3-E-031", 10453537)}, "", "round(svc / (svc + prod), 4)", ""),
    "FY2026 service over product + service revenue (B3-E-033, B3-E-031; A).", "B3-D-004;B3-E-033;B3-E-031")
add("tm.kla.sys_rev", "USD million a year", "KLA: product revenue FY2026",
    comp({"prod": ("B3-E-031", 10453537)}, "", "round(prod / 1000, 1)", ""), "FY2026 product revenue (B3-E-031, A).", "B3-E-031")
add("tm.kla.backlog_years", "years of system sales", "KLA: order backlog over product revenue",
    comp({"bl": ("B3-E-038", 12.57), "prod": ("B3-E-031", 10453537)}, "", "round(bl * 1000000 / prod, 2)", ""),
    "Backlog at 30 Jun 2026 (USD 12.57bn, B3-E-038, includes some service) over FY2026 product revenue (B3-E-031).",
    "B3-D-009;B3-E-038;B3-E-031")
add("tm.kla.displace_bl", "share", "KLA: share of lost China system sales re-sold while the backlog binds", judge(0.2, 0.5, 0.8),
    "KLA says its 2022 estimate ignores re-allocation to customers where supply is below demand (B3-W-019) and that it moved slots "
    "in 2025, though 'over the long term, that's lost business' (B3-W-022); backlog 1.2 years (B3-E-038). Judgement, C/D.",
    "B3-W-019;B3-W-022;B3-E-038")

# ---------------------------------------------------------------------------------------------------------------- TEL (JPY m)
add("tm.tel.china_rev", "JPY million a year", "TEL: net sales to China (customer location; incl. Field Solutions), no-shock base",
    comp({"y26": ("P1c-R04", 832555), "y25": ("P1c-R04", 1015060), "y24": ("B3-J-007", 813307)}, "y24", "y26", "y25"),
    "FY to Mar 2024 / Mar 2026 / Mar 2025 China net sales (B3-J-007, P1c-R04; A). TEL guides China to the low 30s% for the year "
    "to Mar 2027 (B3-J-018).", "P1c-R04;B3-J-007;B3-J-018")
add("tm.tel.svc_share", "share of revenue", "TEL: Field Solutions parts and services over net sales, FY to Mar 2026",
    comp({"ps": ("B3-J-009", 435.9), "fs": ("B3-J-002", 626282), "ne": ("B3-J-001", 1817250)}, "", "round(ps * 1000 / (fs + ne), 4)", ""),
    "Parts and services (JPY 435.9bn, B3-J-009) over new equipment + Field Solutions (B3-J-001, B3-J-002). Used equipment and "
    "modifications (190.0bn, B3-J-010) count as tools.", "B3-D-005;B3-J-009;B3-J-002;B3-J-001")
add("tm.tel.sys_rev", "JPY million a year", "TEL: new equipment + used equipment and modifications, FY to Mar 2026",
    comp({"ne": ("B3-J-001", 1817250), "um": ("B3-J-010", 190.0)}, "", "ne + um * 1000", ""),
    "New equipment (B3-J-001) plus used equipment and modifications (B3-J-010).", "B3-J-001;B3-J-010")
add("tm.tel.w.track", "share of China system sales", "TEL: coater/developer share of SPE new equipment (the core's track group)",
    comp({"l": ("B3-J-015", 0.27), "c": ("B3-J-012", 0.28)}, "l", "c", "c"),
    "Coater/developer share of SPE new-equipment sales, FY to Mar 2025 / 2026 (B3-J-015, B3-J-012; chart readings, B). China's "
    "own mix is not disclosed.", "B3-J-015;B3-J-012")
add("tm.tel.w.etch", "share of China system sales", "TEL: etch share of SPE new equipment (the core's etch group)",
    comp({"l": ("B3-J-016", 0.35), "c": ("B3-J-013", 0.36)}, "l", "c", "c"),
    "Etch share of SPE new-equipment sales, FY to Mar 2025 / 2026 (B3-J-016, B3-J-013; B).", "B3-J-016;B3-J-013")
add("tm.tel.backlog_years", "years of system sales", "TEL: backlog in years of system sales", judge(0.2, 0.4, 0.8),
    "TEL discloses no orders or backlog (B3-J gap); set between AMAT's 0.34 (B3-L-003) and KLA's 1.2 (B3-E-038). Judgement, D.",
    "B3-L-003;B3-E-038")
add("tm.tel.displace_bl", "share", "TEL: share of lost China system sales re-sold while the backlog binds", judge(0, 0.2, 0.5),
    "No TEL evidence (it saw 'no significant effects' of the Dec 2024 rules, B3-W-028); as AMAT. Judgement, D.", "B3-W-028;B3-W-014;B3-W-019")

# ---------------------------------------------------------------------------------------------------------------- SCREEN SPE (JPY m)
add("tm.screen.china_rev", "JPY million a year", "SCREEN SPE: segment sales to China, no-shock base",
    comp({"y26": ("B3-J-019", 193451), "y25": ("B3-J-022", 230681), "y24": ("B3-J-025", 180875)}, "y24", "y26", "y25"),
    "SPE sales to China, FY to Mar 2024 / 2026 / 2025 (B3-J-025, B3-J-019, B3-J-022; A).", "B3-J-019;B3-J-022;B3-J-025")
add("tm.screen.svc_share", "share of revenue", "SCREEN SPE: post-sales over segment sales, FY to Mar 2026",
    comp({"post": ("B3-J-028", 99092), "new": ("B3-J-027", 386252)}, "", "round(post / (post + new), 4)", ""),
    "Post-sales (parts, consumables, repair and modification, used tools; B3-J-028) over post-sales + new equipment (B3-J-027).",
    "B3-D-006;B3-J-028;B3-J-027")
add("tm.screen.sys_rev", "JPY million a year", "SCREEN SPE: new equipment sales FY to Mar 2026", (A, {}),
    "New equipment sales (B3-J-027, A).", "B3-J-027")
add("tm.screen.w.track", "share of China system sales", "SCREEN SPE: coater/developer share (the core's track group)",
    comp({"cd": ("B3-J-033", 0.05)}, "0", "round(cd / 2, 3)", "cd"),
    "Coater/developer, FLA and other together are 5% of SPE sales (B3-J-033, B); coater/developers are a part of it. Cleaners are 'other'.",
    "B3-J-033")
add("tm.screen.backlog_years", "years of system sales", "SCREEN: contract liabilities over SPE new equipment sales (backlog proxy)",
    comp({"cl": ("B3-J-034", 83145), "new": ("B3-J-027", 386252)}, "", "round(cl / new, 2)", ""),
    "SCREEN does not disclose orders; group contract liabilities at Mar 2026 (B3-J-034) over SPE new equipment sales (B3-J-027).",
    "B3-D-010;B3-J-034;B3-J-027")
add("tm.screen.displace_bl", "share", "SCREEN: share of lost China system sales re-sold while the backlog binds", judge(0, 0.2, 0.5),
    "No evidence; as AMAT. Judgement, D.", "B3-W-014;B3-W-019")

# ---------------------------------------------------------------------------------------------------------------- Kokusai (JPY m)
add("tm.kokusai.china_rev", "JPY million a year", "Kokusai: revenue by destination, China, no-shock base",
    comp({"y26": ("B3-J-035", 90597), "y25": ("B3-J-037", 111901), "y24": ("B3-J-039", 83282)}, "y24", "y26", "y25"),
    "China revenue by destination, FY to Mar 2024 / 2026 / 2025 (B3-J-039, B3-J-035, B3-J-037; A). By destination it includes "
    "foreign makers' fabs in China.", "B3-J-035;B3-J-037;B3-J-039")
add("tm.kokusai.svc_share", "share of revenue", "Kokusai: service share of revenue",
    comp({"ns": ("B3-J-044", 0.19), "old": ("B3-J-041", 95129), "prod": ("B3-J-040", 139950)}, "ns", "ns", "round(old / (old + prod), 4)"),
    "Low = central: parts + maintenance under the new definition (B3-J-044, B). High: the old service line (B3-J-041 over "
    "B3-J-040 + B3-J-041), which also holds DRAM upgrade modifications and legacy / used tools.", "B3-J-044;B3-J-041;B3-J-040")
add("tm.kokusai.sys_rev", "JPY million a year", "Kokusai: product (equipment) sales FY to Mar 2026", (A, {}),
    "Equipment sales (B3-J-040, A).", "B3-J-040")
add("tm.kokusai.backlog_years", "years of system sales", "Kokusai: order backlog over equipment sales",
    comp({"bl": ("B3-J-046", 165), "prod": ("B3-J-040", 139950)}, "", "round(bl * 1000 / prod, 2)", ""),
    "Backlog at Mar 2026 (JPY 165bn, B3-J-046) over FY to Mar 2026 equipment sales (B3-J-040).", "B3-D-011;B3-J-046;B3-J-040")
add("tm.kokusai.displace_bl", "share", "Kokusai: share of lost China system sales re-sold while the backlog binds", judge(0, 0.2, 0.5),
    "No evidence; as AMAT. Judgement, D.", "B3-W-014;B3-W-019")

# ---------------------------------------------------------------------------------------------------------------- ASM International (EUR m)
add("tm.asmi.china_rev", "EUR million a year", "ASM International: China revenue, no-shock base", judge(634.6, 952.0, 1269.3),
    "ASMI gives no China level. China equipment sales were 'more than 30%' of 2025 revenue (B3-E-045) of 3,173.2 (2,457.5 + 715.7, "
    "B3-E-041, B3-E-042): 952.0 (central, equipment only, a lower bound on China's total). Low: 20%, the low end of its start-of-2025 "
    "guidance (B3-E-046): 634.6. High: 40%: 1,269.3. Judgement on filing figures.", "B3-E-045;B3-E-046;B3-E-041;B3-E-042")
add("tm.asmi.svc_share", "share of revenue", "ASM International: spares & services over revenue, 2025",
    comp({"ss": ("B3-E-042", 715.7), "eq": ("B3-E-041", 2457.5)}, "", "round(ss / (ss + eq), 4)", ""),
    "2025 spares & services over equipment + spares & services (B3-E-042, B3-E-041; A).", "B3-D-007;B3-E-042;B3-E-041")
add("tm.asmi.sys_rev", "EUR million a year", "ASM International: equipment revenue 2025", (A, {}),
    "2025 equipment revenue (B3-E-041, A).", "B3-E-041")
add("tm.asmi.backlog_years", "years of system sales", "ASM International: backlog over equipment revenue",
    comp({"bl": ("B3-E-048", 1246.9), "eq": ("B3-E-041", 2457.5)}, "", "round(bl / eq, 2)", ""),
    "Backlog at end 2025 (B3-E-048) over 2025 equipment revenue (B3-E-041).", "B3-D-012;B3-E-048;B3-E-041")
add("tm.asmi.displace_bl", "share", "ASM International: share of lost China system sales re-sold while the backlog binds",
    judge(0, 0.2, 0.5), "Book-to-bill 0.9 in 2025 (B3-E-050): not supply-constrained. Judgement, D.", "B3-E-050;B3-W-014")

# ---------------------------------------------------------------------------------------------------------------- relative service share
for f in ("amat", "lam", "kla", "tel", "screen", "kokusai", "asmi"):
    add(f"tm.{f}.svc_china_rel", "ratio", f"{f}: China's share of the service line over China's share of all revenue",
        judge(0.4, 0.62, 1.0), REL_WHY, REL_EV)

# ---------------------------------------------------------------------------------------------------------------- shared
add("tm.displace_lr", "share", "Long-run share of lost China system sales re-sold elsewhere (after the backlog drains)",
    judge(0, 0.1, 0.3),
    "Lost China demand is not re-spent by others when the market is not supply-constrained (Lam's CEO, B3-W-014); KLA: 'over the "
    "long term, that's lost business' (B3-W-022). Some share of China's lost tools still lands elsewhere through faster fab "
    "build-outs elsewhere: up to 0.3. Judgement, D (D-B3-02).", "B3-W-014;B3-W-022;B3-W-019")
add("tm.price_uplift", "share of displaced revenue", "Revenue uplift on re-sold tools while the backlog binds (mix shift to a better tool, or a premium)", judge(0, 0.05, 0.15),
    "The 192 expert (B3-L-005-c1, C, transcript line 159): denied tools ship to Korea 'at [withheld: private interview quote] tool', "
    "i.e. mostly a mix shift to a higher-spec tool, not a premium on the same tool; read here as the revenue per re-sold slot over "
    "the China sale it replaces. No filing gives a number. Judgement, D.",
    "B3-L-005-c1")
add("tm.svc_parts_share", "share of service revenue", "Spare parts in the toolmakers' service lines (follow the parts cut, not the servicing cut)",
    judge(0.3, 0.5, 0.7),
    "The lines mix parts, labour, contracts and upgrades (AMAT AGS: services, spares and software, B3-L-002; TEL parts and services "
    "together, B3-J-009); no firm splits them. Judgement, D (D-B3-03).", "B3-L-002;B3-J-009")


def main() -> None:
    pr = ROOT / "evidence" / "tables" / "parameter_rows.csv"
    dv = ROOT / "evidence" / "tables" / "derivations.csv"
    prows = pd.read_csv(pr, dtype=str, keep_default_na=False)
    drows = pd.read_csv(dv, dtype=str, keep_default_na=False)
    prows = prows[~prows.param_id.str.startswith("tm.")]
    drows = drows[~drows.param_id.str.startswith("tm.")]
    newp, newd = [], []
    for i, (param, unit, note, (fn, args), reason, ev) in enumerate(ROWS, start=2):
        newp.append(dict(param_id=param, name=param, context="main", file=FILE, row=str(i), block="toolmaker_revenue", unit=unit,
                         placeholder="n", ledger_id="", note=note, yaml_token=""))
        method = {J: "judgement", C: "transformation", A: "transformation"}[fn]
        newd.append(dict(param_id=param, method=method, function=fn, evidence_ids=ev, args=json.dumps(args), reason="New row. " + reason + TAG))
    prows = pd.concat([prows, pd.DataFrame(newp)], ignore_index=True)
    drows = pd.concat([drows, pd.DataFrame(newd)], ignore_index=True)
    prows.to_csv(pr, index=False, quoting=csv.QUOTE_ALL, lineterminator="\n")
    drows.to_csv(dv, index=False, quoting=csv.QUOTE_ALL, lineterminator="\n")
    print(len(newp), "tm.* rows registered")


if __name__ == "__main__":
    main()
