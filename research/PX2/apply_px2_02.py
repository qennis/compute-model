"""Lane PX2, D-RS-PX2-02: re-points and re-values four derivations in evidence/tables/derivations.csv (one-off; run once from the
repository root): litho_cn.vintage.2025 94 -> 95, litho_cn.vintage.2026 58 -> 63, litho.vintage.2026 47 -> 49 (computed from the lane's
PX2-D rows), litho.N_W0 high 420 -> 440 (judgement, widened to the lane's bracket PX2-D-NW0). Other rows untouched; the file is
rewritten with the same quoting (csv.QUOTE_ALL)."""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
F = ROOT / "evidence/tables/derivations.csv"
rows = list(csv.DictReader(open(F, newline="")))
cols = list(rows[0].keys())
TAG = "[lane PX2, D-RS-PX2-02, 2026-12-05: "
CAP = {"grade": "C", "reason": "the lane's customs split at ASML's average prices (k calibrated on 2022-24) and 'to China', which includes the multinational fabs: an upper bound for Chinese-owned fabs, as 2022-24"}
NEW = {
    "litho_cn.vintage.2025": dict(method="transformation", function="pipeline.derivations.methods:computed", ids=["PX2-D-2025-C", "PX2-CU-NL-2025-U", "PX2-CU-NL-2025-V", "PX2-A-AI-2025", "PX2-A-AE-2025", "PX2-A-DU-2025", "PX2-A-DE-2025", "PX2-FX-2025", "B14-016-q1-g1", "PT-CTS-101"],
        args={"inputs": {"n": ["PX2-D-2025-C", 94.5796]}, "formula": {"central": "round(n)"}, "value_low": "", "value_central": "95", "value_high": "", "prior": ["", "94", ""],
              "move_basis": {"evidence_ids": ["PX2-CU-NL-2025-U", "PX2-CU-NL-2025-V", "PX2-A-AI-2025", "PX2-A-AE-2025", "PX2-A-DU-2025", "PX2-A-DE-2025", "PX2-FX-2025"], "independent": "China's customs (units and value) and ASML's 20-F (prices by technology): two bases, neither CTS"},
              "grade_cap": CAP},
        why="94 -> 95, computed: China's customs, Dutch-origin lithography 2025 (207 units, USD 9,821m) split into immersion and dry at ASML's own 2025 average prices (ArFi EUR 78.7m, dry EUR 11.7m, x ECB 1.130) = 93.5, x k 1.0114 (the Select Committee route over the customs route, 2022-24) = 94.6 (PX2-D-2025-C). 'To China', the definition of 2022-24's computed values; CTS's 94 (its Monte Carlo, Chinese-owned) is a cross-check only."),
    "litho_cn.vintage.2026": dict(method="transformation", function="pipeline.derivations.methods:computed", ids=["PX2-D-2026-FY", "PX2-CU-NL-2026Q1-U", "PX2-CU-NL-2026Q1-V", "PX2-CU-NL-2026Q2-U", "PX2-CU-NL-2026Q2-V", "PX2-CU-NL-2026Q3-U", "PX2-CU-NL-2026Q3-V", "PX2-Q-001", "B14-017-q1-g1", "PT-CTS-101"],
        args={"inputs": {"n": ["PX2-D-2026-FY", 62.996]}, "formula": {"central": "round(n)"}, "value_low": "", "value_central": "63", "value_high": "", "prior": ["", "58", ""],
              "move_basis": {"evidence_ids": ["PX2-CU-NL-2026Q1-U", "PX2-CU-NL-2026Q1-V", "PX2-CU-NL-2026Q2-U", "PX2-CU-NL-2026Q2-V", "PX2-CU-NL-2026Q3-U", "PX2-CU-NL-2026Q3-V", "PX2-A-AE-2025", "PX2-A-AI-2025"], "independent": "China's customs (GACC, 2026 Jan-Sep) and ASML's 20-F prices; Q4 at the Q1-Q3 mean is the lane's judgement"},
              "grade_cap": CAP},
        why="58 -> 63, computed: 2026 imports to China by the customs route, Q1 13.7, Q2 9.9, Q3 23.7 (GACC, Dutch origin, at ASML's 2025 prices, x k), and Q4 at their mean 15.8 = 63.0 (57-71; PX2-D-2026-FY). Was CTS's 2026Q1 (11, its model) plus a judgement (47); no CTS input now. ASML guides China to about 20% of its 2026 revenue (PX2-Q-001), consistent with a lower pace than 2025."),
    "litho.vintage.2026": dict(method="transformation", function="pipeline.derivations.methods:computed", ids=["PX2-D-2026Q2Q4", "PX2-CU-NL-2026Q2-U", "PX2-CU-NL-2026Q2-V", "PX2-CU-NL-2026Q3-U", "PX2-CU-NL-2026Q3-V", "TRADE-A3-008"],
        args={"inputs": {"n": ["PX2-D-2026Q2Q4", 49.3197]}, "formula": {"central": "round(n)"}, "value_low": "", "value_central": "49", "value_high": "", "prior": ["", "47", ""],
              "move_basis": {"evidence_ids": ["PX2-CU-NL-2026Q2-U", "PX2-CU-NL-2026Q2-V", "PX2-CU-NL-2026Q3-U", "PX2-CU-NL-2026Q3-V"], "independent": "China's customs (GACC 2026) and ASML's prices; Q4 a judgement"},
              "grade_cap": CAP},
        why="47 -> 49, computed: 2026Q2-Q4 imports to China (all fabs, this row's definition), Q2 9.9 + Q3 23.7 by the customs route + Q4 at the Q1-Q3 mean 15.8 = 49.3 (PX2-D-2026Q2Q4). Was 0.75 x 62/yr, a judgement. Read only with model.foreign_fix off."),
}
for r in rows:
    p = r["param_id"]
    if p in NEW:
        n = NEW[p]
        r["method"], r["function"] = n["method"], n["function"]
        r["evidence_ids"] = ";".join(n["ids"])
        r["args"] = json.dumps(n["args"])
        r["reason"] = r["reason"] + " " + TAG + n["why"] + "]"
    elif p == "litho.N_W0":
        a = json.loads(r["args"])
        assert a == {"value_low": "330", "value_central": "390", "value_high": "420"}, a
        r["args"] = json.dumps({"value_low": "330", "value_central": "390", "value_high": "440"})
        r["evidence_ids"] = r["evidence_ids"] + ";PX2-D-NW0;PX2-D-2026-FY;PX2-D-2025-C;PX2-F-001;PX2-F-002"
        r["reason"] = r["reason"] + " " + TAG + ("high 420 -> 440, widened to the lane's primary-based bracket (PX2-D-NW0): imports to China by year from ASML's 20-F "
            "units and prices, the Select Committee's shares (2022-24) and China's customs (2012-2026Q3), 87 before 2019, 58 in 2019-21, 168 in 2022-24, 95 in 2025, 63 in 2026 "
            "(Q4 at the Q1-Q3 pace), times a Chinese-owned share by period (0.25-0.55 before 2019, 0.55-0.90 in 2019-21, 0.90-1.00 from 2022; a judgement bounded by the "
            "multinational fabs' records: TSMC Nanjing PX2-F-002, BIS's no-expansion policy PX2-F-001): 338 | 384 | 441 (401 with 2022-26 at 'to China'). Low 330 and "
            "central 390 kept (the central lies between the two conventions, and the own share is a judgement, which cannot move it); the high widens to cover the bracket. "
            "CTS's 343 at 2026Q1 plus our 2026Q2-Q4 49 is 392: a cross-check that agrees.]")
with open(F, "w", newline="") as fh:
    w = csv.DictWriter(fh, cols, quoting=csv.QUOTE_ALL, lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
