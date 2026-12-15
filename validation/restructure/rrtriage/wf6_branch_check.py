"""Triage of the flagged in-force rows (D-RS-RRTRIAGE-04 item 2): the WF6 branch test, in code.

1. D340's definition of west.wf6.china_share, quoted verbatim from analysis_plan/deviations.yaml.
2. The 640 t/yr (Jan-Sep 2026 exports, RWFI-004 Jan-Jul + RRTL-006 Aug and Sep) and 9,000-10,000 t (NFG-017) figures: each input row's
   in-force set, capture id (and that the capture is in the evkit store index), the NO_CAPTURE flag reached through depends_on, the
   quote check status, grade and verification status. Also the other WF6 rows the candidates use.
3. The candidate centrals with their arithmetic, and the current range.
Writes WF6_BRANCH_CHECK.csv (kind = definition | evidence | candidate | range | branch). Usage (repository root): python .../wf6_branch_check.py
"""

import json
import sys
from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from pipeline.evidence import inforce  # noqa: E402

out = []
dev = (
    {d["id"]: d for d in yaml.safe_load(open(ROOT / "analysis_plan/deviations.yaml"))["deviations"]}
    if isinstance(yaml.safe_load(open(ROOT / "analysis_plan/deviations.yaml")), dict)
    else {d["id"]: d for d in yaml.safe_load(open(ROOT / "analysis_plan/deviations.yaml"))}
)
for k in ("D340", "D340a"):
    for f in ("change", "reason", "decided_by"):
        out.append(dict(kind="definition", id=k, field=f, text=dev[k][f]))

E = pd.read_csv(ROOT / "evidence/tables/evidence.csv", dtype=str, keep_default_na=False)
st = inforce.steps(E)
status = dict(zip(E.evidence_id, E.verification_status))
depends = dict(zip(E.evidence_id, E.depends_on))
store = {json.loads(line)["cid"] for line in open(ROOT / "evidence/evkit/store/index.jsonl") if line.strip()}
Q = pd.read_parquet(ROOT / "evidence/parquet/quote_checks.parquet").drop_duplicates("evidence_id").set_index("evidence_id")
ROLE = {
    "RWFI-004": "640 t/yr: Jan-Jul 2026 exports 335.6 t",
    "RRTL-006": "640 t/yr: Aug 45 t and Sep 100.7 t",
    "NFG-017": "9,000-10,000 t world demand 2025",
    "RWFI-005": "Jan-Feb 2026 by destination",
    "NFG-011": "China share of world capacity",
    "NFG-014": "China domestic self-sufficiency",
    "B18-027": "node.JP.wf6.share (in D340a's reason)",
}
ROLE.update({f"RT6-06{i}": "HS 282619 China share of a country's imports (broader basket)" for i in range(5)})
B = E.set_index("evidence_id")
for i, role in ROLE.items():
    for j in inforce.resolve(i, st):
        r = B.loc[j]
        cid = json.loads(r.legacy_fields or "{}").get("capture_id", "")
        out.append(
            dict(
                kind="evidence",
                id=j,
                field=role,
                grade=r.grade,
                verification_status=r.verification_status,
                capture_id=cid,
                capture_in_store=cid in store,
                in_force=j == i,
                no_capture_flag=";".join(inforce.flagged(j, status, depends, st, "NO_CAPTURE")),
                quote_check=Q.status.get(j, "not checked"),
                value=r.value,
                low=r.low,
                high=r.high,
                unit=r.unit,
                text=r.quote,
                url=r.url,
            )
        )

ex = 335.6 + 45 + 100.7  # Jan-Sep 2026 t (RWFI-004 + RRTL-006)
yr = ex * 12 / 9
lo, hi = yr / 10000, yr / 9000
sep = 100.7 * 12
C = [
    (
        "A: exports / world demand (224 branch A)",
        (lo + hi) / 2,
        f"{ex:.1f} t x 12/9 = {yr:.1f} t/yr over 9,000-10,000 t = {lo:.4f}-{hi:.4f}; midpoint. Denominator WORLD demand, not the West's fabs' use (D340).",
    ),
    (
        "B: x 1.5 non-Chinese denominator (the 0.10 of D340/D340a)",
        1.5 * (lo + hi) / 2,
        "A x 1.5, 'IF China is a third of world demand (our assumption, no source)'; D340's reason: 'on a non-Chinese denominator about half again higher'.",
    ),
    ("C: September run-rate / world demand", sep / 9500, f"100.7 t x 12 = {sep:.0f} t/yr over 9,500 t (D340: '12-13% on September's run-rate')"),
    (
        "D: September run-rate, non-Chinese denominator (D340a verifier)",
        0.245,
        "D340a: 'September 2026's export rate over TrendForce's lower "
        "world-demand figure (7,000-8,000 t), on the non-Chinese denominator ... is 23-26%' (midpoint; TrendForce figure from D340a's text)",
    ),
    (
        "E: HS 282619 import shares (A, broader basket)",
        float(pd.Series([0.55, 0.597, 0.323, 0.182, 0.571]).median()),
        "RT6-060..064 highs, US .55 JP .597 NL .323 KR .182 TW .571 (lows .214 .541 .210 .182 .301): China's share of each country's "
        "imports of fluorides other than of aluminium, WF6 among them; imports only, a basket, by value",
    ),
    (
        "F: strict (c) 0.6 (the S3/S4 placeholder)",
        0.6,
        "D340: 'written for China's share of world supply'; at 9,500 t it means China "
        "supplies about 0.6 x (world - China's own use) to the West: with China a third of demand about 0.6 x 6,333 = 3,800 t, against "
        f"{yr:.0f} t exported (main 226: 'about 89% of world WF6' is not supported)",
    ),
]
for name, v, how in C:
    out.append(dict(kind="candidate", id=name, value=round(v, 4), text=how))
P = pd.read_csv(ROOT / "params/west_retal.csv", dtype=str, keep_default_na=False).set_index("param")
rng = "|".join(P.loc["west.wf6.china_share", ["value_low", "value_central", "value_high"]])
out.append(
    dict(
        kind="range",
        id="west.wf6.china_share",
        value=rng,
        text="in force in this lane (D-RS-RRTRIAGE-01e C); integration: 0.05|0.10|0.30; "
        "covers 0.064-0.10: " + str(float(rng.split("|")[0]) <= 0.064 and float(rng.split("|")[2]) >= 0.10),
    )
)
R = pd.read_csv(ROOT / "params_retal/retal_cost.csv", dtype=str, keep_default_na=False)
for r in R[R.iloc[:, 0].str.startswith("rc.share.wf6")].itertuples(index=False):
    out.append(dict(kind="range", id=r[0], value="|".join([r.value_low, r.value_central, r.value_high]), text="dollar side"))
out.append(
    dict(
        kind="branch",
        id="B",
        text="D340 defines the row as China's DIRECT role in the WF6 the WEST'S FABS use; its reason puts the "
        "export share on a non-Chinese denominator 'about half again higher'. The 6.4-7.1% is over WORLD demand: the denominators "
        "differ, so branch A's condition fails -> branch B (226): rows left as they stand; main's debate sets central and width.",
    )
)
pd.DataFrame(out).to_csv(ROOT / "validation/restructure/rrtriage/WF6_BRANCH_CHECK.csv", index=False, float_format="%.6g")
print(
    pd.DataFrame(out)[
        ["kind", "id", "field", "grade", "verification_status", "capture_id", "capture_in_store", "no_capture_flag", "quote_check", "value"]
    ].to_string()
)
