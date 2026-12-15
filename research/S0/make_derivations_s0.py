"""Lane S0 (D-RS-S0-01 .. -02f): rewrites the three levels.stock0_share.* rows of evidence/tables/derivations.csv and their notes in
evidence/tables/parameter_rows.csv from research/S0/s0.py. Under D-RS-S0-02f (branch 2, widen only) the centrals are the pre-lane ones
(Q4's composition), each range the union of every range the lane has had, no move_basis; the filed-quarter split is context.
Re-runnable on its own output; then `python -m pipeline.derivations.generate --write`."""
import csv
import io
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import s0  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
DER = ROOT / "evidence/tables/derivations.csv"
PR = ROOT / "evidence/tables/parameter_rows.csv"
NEW_IDS = ["S0-D-003", "S0-D-001", "S0-D-002", "S0-P-001", "S0-P-002", "RDR-009", "F2-005", "RTT-013", "Q6-2-003", "PX1-P-022", "RC-031",
           "ROUT-009", "Q4-1-007", "RDR-033", "S0-D-004", "RENF-030", "S0-P-003"]
CAP = ("Central is Q4's composition (Q4-D-001-c1, grade D); the largest legs without a primary, Huawei's 2026H2 and 2026 smuggling, are "
       "Q4's projections (D); the filed H200 and Cambricon quarters (S0-D-001..004) are one price source on the row's basis and move "
       "nothing (D-RS-S0-02f); CTS and IFP (shared TrendForce base) map domestic 7-8 points lower (D-RS-S0-01, after D-RS-D1E-06)")
TRACE = ROOT / "validation/restructure/stock0/cts_free_trace_s0.csv"
_tr = list(csv.DictReader(TRACE.open()))
assert not [r for r in _tr if r["flag"].startswith("source")]
N_TRACED = sum(r["in_evidence"] == "yes" for r in _tr)
N_VINTAGE = sum(r["in_evidence"] == "yes" and "vintage row" in r["used_by"] for r in _tr)


def fmt(c):
    return " / ".join(f"{c[x]:.4f}" for x in s0.ROWS)


def reason(k: str) -> str:
    lo, c, hi = s0.NEW[k]
    ol, oc_, oh = s0.OLD[k]
    sup = {"cts_ifp_free": "reached without CTS / IFP (Q4's legs, with the filed quarters as context, one stream at its low or high: "
                           "{:.3f})", "prior": "D-RS-D1-05's prior (Q4's legs one at a time give {:.3f})",
           "only_IFP": "IFP's mapped range alone (without CTS / IFP the legs give {:.3f}); kept, a widening needs no grade and only a "
                       "primary narrows"}
    sl, fl = s0.end_support(k, "low")
    sh, fh = s0.end_support(k, "high")
    return (
        f"Re-derived by lane S0 (D-RS-S0-01 .. -02f), {k} share. The share of {k} chips in the in-China base stock at end-2026 (shipped, "
        "8-bit H100e, ex-RTX-class cards, ex-rented abroad), the split of the model's starting stock by source in pipeline/levels/china.py "
        f"(output-only: the model never reads it). Pre-lane: {ol}|{oc_}|{oh} (args prior, D-RS-D1E-04/-06). Central {c}: Q4's composition "
        f"(Q4-D-001-c1; {fmt(s0.old_c)}, domestic / smuggled / licensed), kept (D-RS-S0-02f, branch 2: widen only, args without "
        "move_basis). Traced (CTS appendix A, Tables A26-A28 / A40 footnotes): CTS's domestic is TrendForce's Huawei + Cambricon "
        "(purchased, paywalled) x 1.35 on IDC via Reuters (C), Enflame's prospectus (S0-P-002, A) and MetaX's annual report (Q4-1-015, A); "
        "its licensed and smuggled legs are Epoch's (B) and NVIDIA's / AMD's filings (A); IFP's domestic is Epoch's to end-2025 plus a "
        "TrendForce-tied 2026 (D1E-IFP-010, -011). Q4's composition uses neither CTS nor IFP: its domestic, smuggled and licensed vintage "
        f"rows rest on {N_VINTAGE} evidence ids, none from CTS, IFP or TrendForce ({N_TRACED} with the S0 rows; research/S0/"
        "cts_free_trace_s0.py). "
        f"Context, moving nothing: with the filed quarters in place of two of Q4's projections the split is {fmt(s0.new_c)} (S0-D-003): "
        f"licensed H200s in 2026 {s0.h200_old[1]:,.0f} -> {s0.h200_new[1]:,.0f} H100e (S0-D-001: NVIDIA's USD 2.4bn of Data Center Hopper "
        "shipments to China in Aug-Oct 2026, D1E-P-004, A, at Epoch's 22k-30k, PX1-P-022, B) and Cambricon's 2026H2 "
        f"{s0.cam_old[1]:,.0f} -> {s0.cam_new[1]:,.0f} H100e (S0-D-002: Q3 revenue, ROUT-009, A). At Reuters' 'around $27,000' per H200 "
        f"(RDR-033, B) the split is {fmt(s0.new_c_reuters)} (S0-D-004). S0-D-004 rests on RDR-033 (one source), and with Epoch's price "
        "that is not two independent sources on the row's basis (main's ruling after lane RRFIX's basis check): the central does not move. "
        "NVIDIA's 10-Q says it bears the 25% US tariff on licensed H200s (S0-P-003, A), so a customer's price is its revenue per chip; "
        f"the licensed share would round to 0.15 below about USD {s0.FLIP_PRICE:,.0f} per chip in Aug-Oct. "
        f"Ends: the union of every range the lane has had (D-RS-S0-02f); low {lo} " + sup[sl].format(fl) + f"; high {hi} "
        + sup[sh].format(fh) + ". "
        + (f"Domestic's low {ol} -> {lo} (D-RS-S0-02d / -02e, main's ruling on S0-F04): Q4's domestic leg at its low, "
           f"{s0.new_legs['domestic'][0]:,.0f} H100e against smuggled {s0.new_legs['smuggled'][1]:,.0f} and licensed "
           f"{s0.new_legs['licensed'][1]:,.0f} central, = {s0.oaat_new['domestic'][0]:.3f}, rounded down (Q4's legs alone: "
           f"{s0.oaat_old['domestic'][0]:.3f}, so this end leans on the filed-quarter legs, none from CTS / IFP); {ol} had been CTS's mapped low (0.4594) rounded down. " if k == "domestic" else "")
        + "Open (D-RS-S0-02d): the 36Kr relay of Enflame's prospectus (Q4-1-022, C), listed in Q4's vintage rows 24 and 27, differs from the "
        "captured prospectus (S0-P-002, A) most in 2024 (21,789 vs 38,045 cards sold; at most about 4k H100e), not superseded. "
        "CTS's and IFP's mapped shares (research/D1E/split.csv) are cross-checks only. Would move the central: a second price or unit "
        "source for the 2026 H200s independent of Epoch and Reuters; Huawei's, the other designers' and Cambricon's Q4 2026 shipments in "
        "filings; NVIDIA's Nov-Dec 2026 China shipments (its Q4 FY2027 filing); a measured 2026 smuggling volume."
    )


rows = list(csv.DictReader(DER.open(newline="")))
fields = list(rows[0].keys())
done = 0
for r in rows:
    if not r["param_id"].startswith("levels.stock0_share."):
        continue
    k = r["param_id"].rsplit(".", 1)[1]
    a = json.loads(r["args"])
    cur = [float(x) for x in (a["value_low"], a["value_central"], a["value_high"])]
    assert all(min(h[k][0] for h in s0.HAD) <= v <= max(h[k][2] for h in s0.HAD) for v in cur), (k, a)   # one of the lane's rows
    lo, c, hi = s0.NEW[k]
    a.pop("move_basis", None)                                    # D-RS-S0-02f: widen only, the central equals the prior's
    a.update(value_low=str(lo), value_central=str(c), value_high=str(hi), prior=[str(x) for x in s0.OLD[k]],
             grade_cap={"grade": "D", "reason": CAP})
    r["args"] = json.dumps(a)
    ids = r["evidence_ids"].split(";")
    r["evidence_ids"] = ";".join(ids + [i for i in NEW_IDS if i not in ids])
    r["reason"] = reason(k)
    done += 1
assert done == 3
buf = io.StringIO()
w = csv.DictWriter(buf, fieldnames=fields, quoting=csv.QUOTE_ALL, lineterminator="\n")
w.writeheader()
w.writerows(rows)
DER.write_text(buf.getvalue())

prs = list(csv.DictReader(PR.open(newline="")))
pf = list(prs[0].keys())
n = 0
for r in prs:
    if r["param_id"].startswith("levels.stock0_share."):
        k = r["param_id"].rsplit(".", 1)[1]
        r["note"] = (
            "Restructure lane D1 (pipeline/levels/china.py). Read only by pipeline/levels/china.py (params_levels/ is not read by the model). "
            f"Share of {k} chips in China's in-China AI chip stock at end-2026 (shipped, 8-bit H100e), the split of the model's starting stock "
            "by source (under stock_def fu weighted by each stream's FU share as drawn). Central: Q4's composition (Q4-D-001-c1), 61 / 27 / 12; "
            "the filed H200 and Cambricon quarters (60 / 26 / 14, S0-D-003) are context only (D-RS-S0-02f). Range widened on CTS, IFP and "
            "Epoch kept (research/D1E/split.py, research/S0/s0.py; D-RS-D1E-02, -04)"
            + (", its low widened 0.45 -> 0.39 on Q4's own domestic leg (D-RS-S0-02d)" if k == "domestic" else "") + ". Drawn per draw on its own module "
            "stream, the three scaled to sum to 1 (D-RS-D1-05).")
        n += 1
assert n == 3
buf = io.StringIO()
w = csv.DictWriter(buf, fieldnames=pf, quoting=csv.QUOTE_ALL, lineterminator="\n")
w.writeheader()
w.writerows(prs)
PR.write_text(buf.getvalue())
print("rewrote 3 derivations and 3 parameter-row notes")
