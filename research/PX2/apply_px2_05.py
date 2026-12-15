"""Lane PX2, D-RS-PX2-05 (Fable's check of PX2): one-off edit of evidence/tables/derivations.csv, run once from the repository root.
litho_cn.vintage.2025, litho_cn.vintage.2026 and litho.vintage.2026 go back to their derivations at 77a0c153 (94, 58, 47; the reason keeps
its history and gains this decision's note); every litho_cn.vintage row's reason states the family's mixed convention; litho.M0 covers
the lane's 2026 quarters; litho.N_W0 widens to the re-checked bracket 325 | 390 | 445 and reads the superseding PX2-D rows."""
import csv
import json
import subprocess
from io import StringIO
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
F = ROOT / "evidence/tables/derivations.csv"
rows = list(csv.DictReader(open(F, newline="")))
cols = list(rows[0].keys())
base = {r["param_id"]: r for r in csv.DictReader(StringIO(subprocess.run(["git", "show", "77a0c153:evidence/tables/derivations.csv"],
                                                                          capture_output=True, text=True, cwd=ROOT, check=True).stdout))}
TAG = "[lane PX2, D-RS-PX2-05, 2026-12-05: "
MIX = ("The family mixes two conventions: 2016 and 2019-21 are CTS's Chinese-owned counts (Table 25), 2022-26 are all immersion imports to China, "
       "multinational fabs included (an upper bound for Chinese-owned fabs). At the lane's owner shares (0.95, 0.90-1.00 from 2023; 0.95, 0.77-1.00 in 2022) "
       "the 2022-26 weights are about 5% too heavy against 2016-21 (0-11% in 2023-26, up to 30% in 2022), which tilts the age profile slightly "
       "toward younger tools; tolerated as weights are normalised and the tilt is inside their error; an open item for a single-convention fix.")
REV = {
    "litho_cn.vintage.2025": "95 -> 94 (reverted to CTS Table 25's count): the lane's customs route gives 94.6 to China, but a single year carries +/-25% method error "
                             "(71-118, PX2-D-2025-C2, superseding PX2-D-2025-C), so a move of 1 is not supported (Fable's check, FAIL 1). The lane's value is a cross-check that agrees.",
    "litho_cn.vintage.2026": "63 -> 58 (reverted to the judgement of 77a0c153, CTS's 2026Q1 11 + 47). At ASML's own 2026 quarterly prices (Form 6-K slides and "
                             "press releases, PX2-A26-*; the 2026 immersion price USD 94-99m against 2025's 89m) the customs route gives Q1 11.6, Q2 8.2, Q3 22.0, "
                             "2026 = 55.7 with Q4 at the Q1-Q3 mean (37-80 with Q4 at the min / max quarter and +/-25% method error; PX2-D-2026-FY2, superseding "
                             "PX2-D-2026-FY, whose 63 used 2025 prices). 58 lies inside; a move of 2 inside that error is not supported. The price assumption is now named: ASML's 2026 quarters.",
    "litho.vintage.2026": "49 -> 47 (reverted to the judgement of 77a0c153). The lane's 2026Q2-Q4 to China at ASML's 2026 prices is 44.1 (29-65; PX2-D-2026Q2Q4-2, "
                          "superseding PX2-D-2026Q2Q4); 47 lies inside, so no move.",
}
for r in rows:
    p = r["param_id"]
    if p in REV:
        b = base[p]
        r["method"], r["function"], r["args"] = b["method"], b["function"], b["args"]
        ids = b["evidence_ids"].split(";")
        if p != "litho_cn.vintage.2025":      # judgements: informed by the lane's rows
            ids += ["PX2-D-2026-FY2" if p.startswith("litho_cn") else "PX2-D-2026Q2Q4-2"]
        r["evidence_ids"] = ";".join(dict.fromkeys(ids))
        r["reason"] += " " + TAG + REV[p] + "]"
    if p.startswith("litho_cn.vintage."):
        r["reason"] += " " + TAG + MIX + "]"
    if p == "litho.M0":
        a = json.loads(r["args"])
        assert (a["value_low"], a["value_central"], a["value_high"]) == ("8", "16", "30"), a
        a["covers"].update({"PX2-D-2026Q1-P": [11.6], "PX2-D-2026Q2-P": [8.2], "PX2-D-2026Q3-P": [22.0]})
        r["args"] = json.dumps(a)
        ids = [i.replace("PX2-D-2026-FY", "PX2-D-2026-FY2") if i == "PX2-D-2026-FY" else i for i in r["evidence_ids"].split(";")]
        r["evidence_ids"] = ";".join(dict.fromkeys(ids + ["PX2-D-2026Q1-P", "PX2-D-2026Q2-P", "PX2-D-2026Q3-P"]))
        r["reason"] += " " + TAG + ("values 8 | 16 | 30 kept; the range now also covers the lane's 2026 quarters to China at ASML's 2026 quarterly prices, "
                                    "11.6, 8.2, 22.0 (PX2-D-2026Q1..Q3-P; mean 13.9, +/-25% each). The central 16 is not the lane's (its D-RS-PX2-03 basis, "
                                    "the Q1-Q3 mean 15.8 at 2025 prices, became 13.9 at 2026 prices): it stays the 2026 trade pace x CTS's 0.84, inside the quarters' error, "
                                    "and the row is labelled one of several with CTS setting the central.]")
    if p == "litho.N_W0":
        a = json.loads(r["args"])
        assert a == {"value_low": "330", "value_central": "390", "value_high": "440"}, a
        r["args"] = json.dumps({"value_low": "325", "value_central": "390", "value_high": "445"})
        sub = {"PX2-D-NW0": "PX2-D-NW0-2", "PX2-D-2026-FY": "PX2-D-2026-FY2", "PX2-D-2025-C": "PX2-D-2025-C2"}
        r["evidence_ids"] = ";".join(dict.fromkeys(sub.get(i, i) for i in r["evidence_ids"].split(";")))
        r["reason"] += " " + TAG + ("330 | 390 | 440 -> 325 | 390 | 445, widened to the re-checked bracket 328 | 377 | 444 (PX2-D-NW0-2, superseding PX2-D-NW0): "
                                    "2026 at ASML's 2026 prices (55.7, 37-80 with method error, against 63, 57-71) and the owner shares widened to the CTS-relayed "
                                    "cross-check's spread (before 2019 0.25-0.65, was 0.55 high; 2022 0.77-1.00, was 0.90 low). Central 390 kept: CTS's 343 at 2026Q1 "
                                    "+ 47 (the row is one of several, CTS setting the central); the lane's 377 lies inside.]")
with open(F, "w", newline="") as fh:
    w = csv.DictWriter(fh, cols, quoting=csv.QUOTE_ALL, lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
