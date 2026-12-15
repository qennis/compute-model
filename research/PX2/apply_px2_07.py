"""Lane PX2, D-RS-PX2-07: one-off text / citation edits of evidence/tables/derivations.csv on the adversary round's AC-03, AC-04, AC-06,
AC-07, AC-11 (no value changes). Run once from the repository root."""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
F = ROOT / "evidence/tables/derivations.csv"
rows = list(csv.DictReader(open(F, newline="")))
cols = list(rows[0].keys())
TAG = "[lane PX2, D-RS-PX2-07, 2026-12-05: "
CTSONLY = ("AC-03: the value is CTS's alone (this row reads CTS Table 25, or CTS's 2026Q1 11 + 47, and nothing else), so it is labelled "
           "cts_only_no_primary_found, as lane PX1 labels us_share / cn_sales; the lane's customs-route figures stay recorded as cross-checks "
           "that bracket it and enter no value.]")
INFER = {"2022": ("21", "17.0", "+24%"), "2023": ("56", "54.2", "+3%"), "2024": ("90", "85.3", "+5.5%")}
AC06 = ("AC-06: the class-specific reading reproduces without CTS: 90.3 immersion scanners to China in 2024 (ASML's 129 ArFi x the Select "
        "Committee's 70%, PT-P-112, PT-P-102, A) and 94.6 (71-118) in 2025 (lane PX2's customs route, PX2-D-2025-C2, B), both 'to China': no fall. "
        "CTS's Table 25 (90 -> 94, Chinese-owned) is now a cross-check, and its rows are grade C (D-RS-PT-04), not B as the text above said; "
        "this row and its sisters (ally.leak_floor_cb.NL, ally.leakage_ca.NL and their .leak_units variants) are all independent.]")
AC06_IDS = ["PT-P-112", "PT-P-102", "PX2-D-2025-C2"]
n = {}
for r in rows:
    p = r["param_id"]
    if p in ("litho_cn.vintage.2016", "litho_cn.vintage.2019", "litho_cn.vintage.2020", "litho_cn.vintage.2021", "litho_cn.vintage.2025", "litho_cn.vintage.2026"):
        r["reason"] += " " + TAG + CTSONLY
        n[p] = "AC-03"
    elif p in ("litho_cn.vintage.2022", "litho_cn.vintage.2023", "litho_cn.vintage.2024"):
        y = p[-4:]
        v, c, pc = INFER[y]
        r["reason"] += " " + TAG + (f"AC-04: the arithmetic (ASML units x the Select Committee's PRC share) is CTS-free, so the row stays independent; reading "
                                   f"'sold to the PRC' as Chinese-owned is CTS's inference (its note 144; see the grade cap), so cts_ifp_sets records the "
                                   f"definition ('interpretation'). Against the CTS-relayed Chinese-owned cross-check ({c}) the weight {v} is {pc} heavy.]")
        n[p] = "AC-04"
    elif p == "litho.N_W0":
        ids = r["evidence_ids"].split(";")
        assert "PX2-D-NW0-2" in ids
        r["evidence_ids"] = ";".join("PX2-D-NW0-3" if i == "PX2-D-NW0-2" else i for i in ids)
        r["reason"] += " " + TAG + ("AC-11: reads PX2-D-NW0-3, which supersedes PX2-D-NW0-2 at grade C: the bracket 328 | 377 | 444 embeds the lane's owner-share "
                                    "judgement by period, now named in the evidence row's derivation. Values and grade (C, a judgement) unchanged.]")
        n[p] = "AC-11"
    elif p in ("ally.leak_floor_cb.NL", "ally.leak_floor_cb.NL.leak_units", "ally.leakage_ca.NL", "ally.leakage_ca.NL.leak_units"):
        old = r["reason"]
        r["reason"] = (old.replace("(B14-015-q1, B14-016-q1, grade B)", "(B14-015-q1, B14-016-q1, grade C since D-RS-PT-04)")
                          .replace("(CTS, B)", "(CTS, C since D-RS-PT-04; reproduced without CTS, see below)")
                          .replace("(B14-015-q1/016-q1, B)", "(B14-015-q1/016-q1, C since D-RS-PT-04)"))
        r["evidence_ids"] = ";".join(dict.fromkeys(r["evidence_ids"].split(";") + AC06_IDS))
        r["reason"] += " " + TAG + AC06
        n[p] = "AC-06" + (" (grade-B text fixed)" if r["reason"] != old + " " + TAG + AC06 else "")
    elif p == "ally.leakage.window_q":
        a = json.loads(r["args"])
        assert a["covers"].pop("RS1-006-g1") == [1.34]
        r["args"] = json.dumps(a)
        ids = [i for i in r["evidence_ids"].split(";") if i != "RS1-006-g1"] + ["PX2-R-001", "PX2-R-002"]
        r["evidence_ids"] = ";".join(dict.fromkeys(ids))
        r["reason"] += " " + TAG + ("AC-07: the high end's legal date is now cited from the rule itself, not CTS's relay (RS1-006-g1, dropped from the ids "
                                    "and from covers, where RS1-002 already covers 1.34): BIS's rule of 17 Oct 2023 (88 FR 73424) extended the 3B001 licence "
                                    "requirement to Country Group D:5, China country-wide, with a 0% de minimis for the listed lithography class "
                                    "(PX2-R-002), effective 17 Nov 2023 (PX2-R-001); ASML delivered no covered system from 1 Jan 2024 (RS1-002). So the "
                                    "window's end coincides with the US rule and the high 4 stands on the same argument. Values unchanged.]")
        n[p] = "AC-07"
with open(F, "w", newline="") as fh:
    w = csv.DictWriter(fh, cols, quoting=csv.QUOTE_ALL, lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
for k, v in n.items():
    print(k, v)
