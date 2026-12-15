"""Lane PX2b (D-RS-PX2-09..13): one-off edits of evidence/tables/derivations.csv. litho_cn.vintage.2021-24 put on the Chinese-owned
convention (the committee's 'to the PRC' totals less the multinational fabs by CTS's province rule, PX2-D-OWN-<y>); litho.N_W0's central
390 -> 375 by the same census correction carried into CTS's 343 (PX2-D-NW0-CTSFIX); text-only notes on the other rows of the lane.
Run once from the repository root, after ingesting research/PX2/claims_px2b.csv."""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
F = ROOT / "evidence/tables/derivations.csv"
rows = list(csv.DictReader(open(F, newline="")))
cols = list(rows[0].keys())
ev = {r["evidence_id"]: r for r in csv.DictReader(open(ROOT / "evidence/tables/evidence.csv", newline=""))}
D = {"2021": "D-RS-PX2-09", "2022": "D-RS-PX2-10", "2023": "D-RS-PX2-11", "2024": "D-RS-PX2-12"}
SCOPE = ["PX2-SC-SCOPE-1", "PX2-SC-SCOPE-2", "PX2-SC-SCOPE-3"]
PROV = ["PX3-R-001", "PX3-R-002", "PX3-R-003", "PX3-R-004"]
done = {}
for r in rows:
    p = r["param_id"]
    y = p[-4:]
    if p in {f"litho_cn.vintage.{y_}" for y_ in D}:
        e = ev[f"PX2-D-OWN-{y}"]
        n = float(e["value"])
        a = json.loads(r["args"])
        old = a.get("value_central") or ""
        if not old:      # 2021 was table_value (CTS Table 25)
            old = "16"
        new = f"{round(n, 1):g}"
        r["function"] = "pipeline.derivations.methods:computed"
        r["method"] = "transformation"
        r["args"] = json.dumps({"inputs": {"n": [e["evidence_id"], e["value"]]}, "formula": {"central": "round(n, 1)"},
                                "value_low": "", "value_central": new, "value_high": "", "prior": ["", old, ""],
                                "move_basis": {"evidence_ids": [e["evidence_id"]] + e["depends_on"].split(";"),
                                               "rule": ("census correction (CONVENTIONS section 2, item 3): the cited A/B totals support 'to the PRC', "
                                                        "all fabs in China (PX2-SC-SCOPE-1..3), not the Chinese-owned fleet the row defines; the "
                                                        "central moves to what the corrected evidence supports, note 198")},
                                "grade_cap": {"grade": "C", "reason": ("the multinational subtraction is CTS's province rule on CTS-relayed GACC "
                                                                       "province values (PX3-R-001..004, C)")}})
        ids = r["evidence_ids"].split(";") + [e["evidence_id"]] + PROV + SCOPE
        r["evidence_ids"] = ";".join(dict.fromkeys(ids))
        r["reason"] += (f" [lane PX2b, {D[y]}, 2026-12-06: {old} -> {new}, one convention (Chinese-owned) for the family. The committee's series "
                        f"is all of China: its own words are 'sales to PRC-based semiconductor facilities' (PX2-SC-SCOPE-1), its 36% of ASML's 2024 "
                        f"revenue is ASML's own China region (PX2-SC-SCOPE-2 against W2-002, our reading), and the numerator is ASML's 'sales specific "
                        f"to China' (PX2-SC-SCOPE-3); CTS's note 144 only says it 'appears to exclude' multinational fabs. So {old} was a to-China "
                        f"figure in a Chinese-owned row. Chinese-owned = {e['derivation'].split(' = ')[0]} x CTS's province share = "
                        f"{n:.2f} ({float(e['low']):.2f}-{float(e['high']):.2f}) (PX2-D-OWN-{y}, C). The mixed-convention open item (D-RS-PX2-05 4, "
                        f"D-RS-PX2-06 2) is closed by this and its sister rows.]")
        done[p] = (old, new)
    elif p == "litho.N_W0":
        a = json.loads(r["args"])
        assert (a["value_low"], a["value_central"], a["value_high"]) == ("325", "390", "445"), a
        a["value_central"] = "375"
        r["args"] = json.dumps(a)
        ids = r["evidence_ids"].split(";") + ["PX2-D-NW0-CTSFIX", "PX2-D-OWN-2021", "PX2-D-OWN-2022", "PX2-D-OWN-2023", "PX2-D-OWN-2024"] + SCOPE
        r["evidence_ids"] = ";".join(dict.fromkeys(ids))
        c = ev["PX2-D-NW0-CTSFIX"]
        r["reason"] += (" [lane PX2b, D-RS-PX2-13, 2026-12-06: central 390 -> 375 (census correction carried from litho_cn.vintage.2021-24): "
                        "390 was CTS's 343 at 2026Q1 + 47, and CTS's 343 enters 2021-24 as Table 38's 184 'to the PRC' with no multinational "
                        f"subtraction (its note 144); on its own Chinese-owned convention it is 343 - {343 + 47 - float(c['value']):.1f} "
                        f"({c['low']}-{c['high']} with j), so the central is {c['value']} -> 375 (PX2-D-NW0-CTSFIX, C). Ends 325 | 445 kept "
                        "(width kept, CONVENTIONS section 2 item 3); the lane's own bracket 328 | 377 | 444 (PX2-D-NW0-3) still lies inside. Grade C.]")
        done[p] = ("325|390|445", "325|375|445")
    elif p in ("litho_cn.vintage.2016", "litho_cn.vintage.2019", "litho_cn.vintage.2020"):
        # the Huxiu rows are named in the text only: listing the D row would lower the grade, which note 198 leaves to the snapshot
        r["reason"] += (" [lane PX2b, D-RS-PX2-14, 2026-12-06: value kept; CTS's count is already Chinese-owned, so the family now has one convention. "
                        "CTS's pre-2021 split (NXT:1980i vs older) rests on one anonymous insider's 'no more than 80' NXT:1980Di (PX2-HX-001, D; the "
                        "same insider's 'no more than 5' 2000i-and-later is contradicted by the Select Committee's Table 7, PX2-HX-002). Shen Bo's ~1,400 "
                        "ASML lithography tools of all types in China at end-2023 (PX2-HX-003, C) is a ceiling on all wavelengths and all fabs, never a "
                        "DUVi central; our to-China immersion count through 2023 (about 220) is far inside it. No grade change (note 198: section 2(b) "
                        "only through the eligibility snapshot).]")
        done[p] = ("kept", "kept")
    elif p in ("litho_cn.vintage.2025", "litho_cn.vintage.2026"):
        r["reason"] += (" [lane PX2b, D-RS-PX2-14, 2026-12-06: value kept, Chinese-owned like the rest of the family now. Reconciled: A3's 116 "
                        "(2025, all fabs) prices the customs value at $75M / $12M, CTS's own calibration ($6,853M / 90); at ASML's own 2025 ArFi "
                        "price (USD 88.9m) the same customs value gives 94.6 (71-118) to China, x CTS's province share 0.97 = 92 Chinese-owned "
                        "(PX2-D-2025-C2; fleet_derivation.csv). CTS's 94 is inside the route's +/-25% single-year error, so it stays; the lane's "
                        "route is a second input, not a replacement (cts_as_one_of_several). 2026 (58 = CTS's 2026Q1 11 + 47): ours 55.7 (37-80) to "
                        "China at ASML's 2026 quarterly prices.]") if p.endswith("2025") else (
                        " [lane PX2b, D-RS-PX2-14, 2026-12-06: value kept (58 = CTS's 2026Q1 11 + 47); ours 55.7 (37-80) to China at ASML's 2026 "
                        "quarterly prices x the province share 0.968 = 53.9, inside; Chinese-owned like the rest of the family now.]")
        done[p] = ("kept", "kept")
with open(F, "w", newline="") as fh:
    w = csv.DictWriter(fh, cols, quoting=csv.QUOTE_ALL, lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
for k, v in done.items():
    print(k, v)
