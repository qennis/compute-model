"""D-RS-FADE-01 item 6: REPORT ONLY, no value changes.
Does any drift_q row's low end imply less drift per quarter than the measured service-intact, loop-off figures (FADE-205-*, 207-03)?
Basis: the drift_q rows are yield (or uptime) share lost per quarter, 'with the fab's own routine correction loops still running'
(row notes; research/Q1/drift_estimates.csv scenario (i)). The papers give nm of overlay / focus with the BaseLiner-type loop OFF and
service intact, i.e. the drift the loop removes. To put them in the rows' units the added error (RSS of loop-off over loop-on) is
mapped to yield units with Q2's curves (research/Q2/curves/cliff.csv, the model's own yield-vs-error fits; research/Q2/model_handoff.md:
D = ln2 * (delta / delta50)^beta), SMIC N+2 (AI-subfleet logic) and CXMT G4 (HBM), P50. A level reached within the paper's window W
months is shown as a first-window rate D * 3 / W per quarter (the papers show it bounded, not growing, after that).
D-RS-FADE-05 (review checks U-4, P-12, P-5c): each paper row is also compared with svc.scanner_q1.coupling.U's low end (by its own note
the drift the stability loop removes, per quarter: the quantity the loop-off papers measure), over the paper's window; FADE-207-03 is
marked loop-on in both arms (BaseLiner 1.0 vs BMMO: a matching spread, not a loop-off figure); and the drift_q low ends are not all 0:
svc.scanner_q1.table.drift_q has low 0.002. Report only: nothing is widened or narrowed.
Run from the repository root; writes validation/restructure/fadeev/DRIFT_Q_LOWEND_CHECK.csv."""

import csv
import io
import math
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
cliff = {
    r["node"]: r
    for r in csv.DictReader(
        io.StringIO(subprocess.run(["git", "show", "HEAD:research/Q2/curves/cliff.csv"], cwd=ROOT, capture_output=True, text=True, check=True).stdout)
    )
}
NODES = ("SMIC N+2", "CXMT G4")
# (evidence id, channel, loop-off nm, loop-on nm, window months, metric); FADE-207-03: both arms run a loop (not loop-off)
M = [
    ("FADE-205-01", "overlay", 13, 6, 1, "total variation, both chucks X/Y, XT:1950Hi"),
    ("FADE-205-03", "overlay", 4, 2, 113 / 30.4, "3 sigma exposure state, TSMC 28 nm"),
    ("FADE-205-10", "overlay", 8, 4, None, "cross-scanner, Samsung (not a time series)"),
    ("FADE-205-02", "focus", 29, 12, 3, "mean-focus range, XT:1950Hi"),
    ("FADE-205-05", "focus", 12, 4, 1, "mean focus stability, TSMC"),
    ("FADE-205-08", "focus", 15, 10, 14 * 7 / 30.4, "3 sigma mean focus (chuck 2), XT:1900Gi"),
    ("FADE-207-03", "focus", 50, 15, None, "fleet mean-focus spread, 9 NXT (matching, not a time series; LOOP ON in both arms: BaseLiner 1.0 vs BMMO)"),
]
COL = {"overlay": ("dOV50_rss_P50", "dOV50_rss_beta_P50"), "focus": ("dF50_P50", "dF50_beta_P50")}
params = {}
for f in ("params/china_fleet.csv", "params/china_phase6.csv"):
    for r in csv.DictReader(open(ROOT / f, encoding="utf-8")):
        if r["param"].endswith(".drift_q") or r["param"].startswith("svc.scanner_q1.coupling."):
            params[r["param"]] = r
# D-RS-FADE-05a (review re-check): FADE-205-01 at N+2 is off the curve's range; its verdict is kept
SATURATED = "saturated: total loss at N+2 (exponent beyond the curve's range; the 2010 XT:1950Hi's controlled 6 nm already exceeds N+2's Δ50)"
U = params["svc.scanner_q1.coupling.U"]
U_LOW = float(U["value_low"])
out = []
for eid, ch, off, on, w, metric in M:
    added = math.sqrt(off**2 - on**2)
    for node in NODES:
        n = next(k for k in cliff if k.startswith(node))
        d50, beta = float(cliff[n][COL[ch][0]]), float(cliff[n][COL[ch][1]])
        D = math.log(2) * (added / d50) ** beta
        out.append(
            dict(
                kind="paper",
                id=eid,
                channel=ch,
                metric=metric,
                loop_off_nm=off,
                loop_on_nm=on,
                added_rss_nm=round(added, 2),
                node=n,
                delta50_nm=d50,
                beta=beta,
                yield_units_level=round(D, 4),
                first_window_rate_per_q=round(D * 3 / w, 4) if w else "",
                window_months=round(w, 2) if w else "",
                coupling_U_low_over_window=round(U_LOW * w / 3, 4) if w else "",
                vs_coupling_U_low=(
                    "loop on in both arms: not compared"
                    if eid == "FADE-207-03"
                    else ("no window: not compared" if not w else ("above" if D * 3 / w > U_LOW else "below") + f" U low {U_LOW:g} per quarter")
                ),
                flag=SATURATED if (eid == "FADE-205-01" and n.startswith("SMIC N+2")) else "",
            )
        )
for p, r in params.items():
    ch = r["note"].split("Channel: ")[1].split(".")[0] if "Channel: " in r["note"] else ""
    out.append(
        dict(
            kind="row",
            id=p,
            channel=ch,
            metric=f"low|central|high {r['value_low']}|{r['value_central']}|{r['value_high']} {r['unit']}",
            loop_off_nm="",
            loop_on_nm="",
            added_rss_nm="",
            node="",
            delta50_nm="",
            beta="",
            yield_units_level="",
            first_window_rate_per_q="",
            window_months="",
            coupling_U_low_over_window="",
            vs_coupling_U_low=("low end > 0" if float(r["value_low"]) > 0 else ""),
            flag="",
        )
    )
with open(ROOT / "validation/restructure/fadeev/DRIFT_Q_LOWEND_CHECK.csv", "w", newline="") as f:
    w_ = csv.DictWriter(f, list(out[0]), lineterminator="\n")
    w_.writeheader()
    w_.writerows(out)
for o in out:
    if o["kind"] == "paper":
        print(o["id"], o["channel"], o["node"], o["added_rss_nm"], o["yield_units_level"], o["first_window_rate_per_q"], o["vs_coupling_U_low"])
