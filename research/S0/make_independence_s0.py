"""Writes validation/restructure/stock0/CTS_INDEPENDENCE_stock0.csv (lane S0, D-RS-S0-02 item 4): the three levels.stock0_share rows
in the PX lanes' columns plus status_before / status_after, and prints the status counts counted from the file."""
import csv
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import s0  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "validation/restructure/stock0/CTS_INDEPENDENCE_stock0.csv"
D = {r["param_id"]: r for r in csv.DictReader((ROOT / "evidence/tables/derivations.csv").open())}
G = {r["param_id"]: r for r in csv.DictReader((ROOT / "evidence/tables/parameter_grades.csv").open())}
COLS = ["param_id", "who", "status", "status_before", "status_after", "our_low", "our_central", "our_high", "cts_ifp_value", "old_low",
        "old_central", "old_high", "primary_evidence_ids", "method", "diff_and_why", "grade_before", "grade_after", "basis", "cts_ifp_sets"]
PRIMARY = "D1E-P-004;S0-P-001;F2-005;RDR-009;ROUT-009;S0-P-002;Q4-1-015;D1E-P-001;D1E-P-002;D1E-P-003;D1E-EPO-001;PX1-P-022;RC-031;RDR-033;S0-D-004;S0-P-003"
rows = []
for k in s0.ROWS:
    p = f"levels.stock0_share.{k}"
    a = json.loads(D[p]["args"])
    lo, c, hi = (float(a[x]) for x in ("value_low", "value_central", "value_high"))
    sl, fl = s0.end_support(k, "low")
    sh, fh = s0.end_support(k, "high")
    sets = [e for e, s in (("low", sl), ("high", sh)) if s.startswith("only_")]
    who = sorted({w for s in (sl, sh) if s.startswith("only_") for w in s[5:].split("+")})
    after = "cts_as_one_of_several" if sets else "independent"
    cts, ifp = s0.CTS_IFP[k]["CTS"], s0.CTS_IFP[k]["IFP"]
    rows.append(dict(
        param_id=p, who="CTS+IFP", status=after, status_before="cts_as_one_of_several", status_after=after,
        our_low=lo, our_central=c, our_high=hi,
        cts_ifp_value=f"CTS {cts[0]}|{cts[1]}|{cts[2]}; IFP {ifp[0]}|{ifp[1]}|{ifp[2]} (mapped shares, research/D1E/split.csv)",
        old_low=s0.OLD[k][0], old_central=s0.OLD[k][1], old_high=s0.OLD[k][2], primary_evidence_ids=PRIMARY,
        method=("Q4's vintage composition (Q4-D-001-c1; Epoch, designers' filings, IDC relays, NVIDIA / AMD filings; no CTS / IFP; "
                "research/S0/cts_free_trace_s0.py); the filed quarters (S0-D-001..004) as context; ends the union of the lane's ranges."),
        diff_and_why=(f"Central kept at {c} (Q4's {s0.old_c[k]:.4f}; D-RS-S0-02f, branch 2, widen only, no move_basis). Context: with "
                      f"NVIDIA's filed H200 dollars and Cambricon's Q3 the split is {s0.new_c[k]:.4f} at Epoch's price, "
                      f"{s0.new_c_reuters[k]:.4f} at Reuters' (RDR-033 = S0-D-004, one source, so not two independent sources: no move). "
                      + (f"Low widened {s0.OLD[k][0]} -> {lo} on Q4's domestic leg with the filed quarters ({fl:.3f}; Q4's legs alone "
                         f"{s0.oaat_old[k][0]:.3f}); {s0.OLD[k][0]} was CTS's mapped low rounded down (D-RS-S0-02d / -02e). "
                         if k == "domestic" else "") + "Low "
                      f"{lo}: {sl} ({fl:.3f} without CTS / IFP); high {hi}: {sh} ({fh:.3f} without). CTS / IFP map domestic 0.53-0.54 "
                      "(their TrendForce base); cross-checks only. D-RS-S0-02 .. -02f."),
        grade_before=G.get(p, {}).get("grade", "") and "D", grade_after=G[p]["grade"],
        basis="mixed", cts_ifp_sets=";".join(sets) if sets else "none"))
OUT.parent.mkdir(parents=True, exist_ok=True)
with OUT.open("w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=COLS)
    w.writeheader()
    w.writerows(rows)
back = list(csv.DictReader(OUT.open()))
print("before", dict(Counter(r["status_before"] for r in back)), "after", dict(Counter(r["status_after"] for r in back)),
      "sets", dict(Counter(r["cts_ifp_sets"] for r in back)))
