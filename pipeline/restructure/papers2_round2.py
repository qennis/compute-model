"""The institutional papers' second pass (D-RS-PAP2-01c): the second-model check's findings PP-R1-01..05
(validation/restructure/papers2/CHECK_PAPERS2_FABLE.csv).

  claims    one new row QS-PAP2-078: He 2013 Fig. 4 (PDF p.7), the OPM knob list and the TBM sub-recipe (dose / Delta dose among
            them); placed in capture C-5ed3dcbcd736efe4 by evkit's locator, else the number-exact token check, else flagged
            NO_CAPTURE with the reason. Writes evidence/provenance/restructure/STG/claims_qs_pap2_r2.csv and
            validation/restructure/papers2/PAP2_R2_ROWS.csv (then run pipeline.evidence.ingest on the claims file).
  index     validation/restructure/papers2/PAP2_INDEX_APPEND.csv against restructure/integration's index (chain verified).
  reports   validation/restructure/papers2/PAP2_REPORTS.csv (items 1(a), 1(b), 4(a)-(c), the toy.yaml overlap) and
            PAP2_FOR_MAIN.csv (the rulings left open). Text only; no value is computed or moved here.

Usage: python -m pipeline.restructure.papers2_round2 {claims --store DIR | index | reports}
"""

from __future__ import annotations

import argparse
import csv
import json
import subprocess
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "validation" / "restructure" / "papers2"
CLAIMS_R1 = ROOT / "evidence" / "provenance" / "restructure" / "STG" / "claims_qs_pap2.csv"
CLAIMS_OUT = ROOT / "evidence" / "provenance" / "restructure" / "STG" / "claims_qs_pap2_r2.csv"
INTEGRATION = "restructure/integration"
D = "D-RS-PAP2-01c"
HE_CAP = "C-5ed3dcbcd736efe4"
HE_FILE = "PAPER_he2013.pdf"

FIG4 = dict(
    claim_id="QS-PAP2-078",
    quantity="OPM scanner pattern matching: dose is one of the matching knobs; the TBM sub-recipe carries a dose offset",
    item="matching.opm_knobs",
    unit="qualitative",
    uncertainty_type="qualitative",
    value="",
    low="",
    high="",
    page_or_figure="PDF p. 7, Figure 4",
    quote=(
        "Knob = NA, σi, σo, Rx, ellip, dose, PixelIntensity ... Knob sensitivity ... ΔNA, Δσi, Δσo, ΔRx, Δellip, Δdose FreeForm"
        " Pupil ... Sub-recipe for TBM scanner ... Figure 4. Scanner pattern matching based on OPM"
    ),
)
FIG4_NOTE = (
    "He 2013 Fig. 4 (lane PAPERS2, {d}; Fable PP-R1-01): the OPM (LithoTuner) knob list includes dose and the sub-recipe"
    " for the to-be-matched scanner includes Delta dose. Read from the rendered page (the figure's text is in the PDF as"
    " garbled vector-text runs). A tool-to-tool matching offset in OPM, not the exposure-energy calibration that removes"
    " dose drift (PAP2_TIER_S.csv, dose). Fab practitioner testimony (note 221): Micron first author with ASML / Zeiss"
    " co-authors; source key he2013-micron (evidence/tables/testimony_sources.csv). No value."
)
FIG4_FLAG = (
    "the figure's labels are vector text that extracts garbled (evkit p.7: 'K aob= NA, aao,', '412,d ,enrp,Adose',"
    " caption 'patttern matchinng based on OPPM'), so neither evkit's locator nor the number-exact token check can place it;"
    " read from the rendered page by the lane and by Fable (PP-R1-01); a candidate for main's hand-attach rule"
)


def claims(store: Path) -> None:
    """Write the superseding and new claims for the review's findings (D-RS-PAP2-01c)."""
    from pipeline.evidence.schema import NO_CAPTURE
    from pipeline.evkit.extract import extract
    from pipeline.restructure.stg_round2 import Builder, token_check

    B = Builder(store)
    if FIG4["claim_id"] in set(B.E.evidence_id):
        raise SystemExit(f"{FIG4['claim_id']} is taken")
    R1 = pd.read_csv(CLAIMS_R1, dtype=str, keep_default_na=False)
    tpl = R1[R1.claim_id == "QS-PAP2-041"].iloc[0].to_dict()  # a He 2013 row: source, url, date, provenance, grade
    cap = B.store.load(HE_CAP)
    texts = [(s.locator, s.text) for s in extract(B.store.payload(cap), cap.content_type, cap.final_url).segments]
    row = {k: tpl[k] for k in R1.columns}
    row.update(
        FIG4,
        derivation="",
        depends_on="",
        verifier_status="unverified",
        verifier_notes="",
        supersedes="",
        stg_id="",
        stg_file="",
        labels_from="",
        capture_id="",
        capture_id_hand_attached="",
        quote_en="",
    )
    st = B.locate(HE_CAP, row["quote"])
    ok, where = token_check(texts, row["quote"])
    note = FIG4_NOTE.format(d=D)
    if not st:
        row["capture_id"], verified, flag = HE_CAP, "verified (evkit locator)", ""
    elif ok:
        row["capture_id_hand_attached"], verified, flag = HE_CAP, "verified by hand (token check)", ""
        note += f" Verified by hand: token check placed it ({where}); capture {HE_CAP} in capture_id_hand_attached."
    else:
        verified, flag = "UNVERIFIED (NO_CAPTURE)", FIG4_FLAG + "; evkit locator: " + st
        row["verifier_status"] = NO_CAPTURE
        note = f"Unverified: no capture in which the quote was placed by tool ({flag}); cannot move values ({D} 1). " + note
    row["notes"] = note
    pd.DataFrame([row])[list(R1.columns)].to_csv(CLAIMS_OUT, index=False, quoting=csv.QUOTE_NONNUMERIC)
    pd.DataFrame(
        [
            dict(
                house_id=row["claim_id"],
                action="new",
                paper=HE_FILE,
                capture_id=row["capture_id"] or row["capture_id_hand_attached"],
                evkit_locator=st or "located",
                token_check="PASS" if ok else "FAIL",
                where=where,
                verified=verified,
                provenance=row["provenance"],
                grade=row["grade"],
                flag_reason=flag,
            )
        ]
    ).to_csv(OUT / "PAP2_R2_ROWS.csv", index=False)
    print(verified, "|", st, "|", where)


def index() -> None:
    """Write the evkit index lines appended since the integration commit."""
    from pipeline.evkit.capture import Store

    old = subprocess.run(
        ["git", "show", f"{INTEGRATION}:evidence/evkit/store/index.jsonl"], cwd=ROOT, capture_output=True, text=True, check=True
    ).stdout.splitlines()
    path = ROOT / "evidence" / "evkit" / "store" / "index.jsonl"
    if path.stat().st_nlink != 1:
        raise SystemExit("index.jsonl is hard-linked")
    now = path.read_text().splitlines()
    if now[: len(old)] != old:
        raise SystemExit("integration's chain is not a prefix of this worktree's index")
    store = Store(ROOT / "evidence" / "evkit" / "store")
    ids = store.index()  # raises if the chain does not verify
    C = pd.read_csv(OUT / "PAP2_CAPTURES.csv", dtype=str, keep_default_na=False).set_index("capture_id")
    out = []
    for i, x in enumerate(now[len(old) :], 1):
        r = json.loads(x)
        out.append(
            dict(
                order=i,
                worktree_line=len(old) + i,
                cid=r["cid"],
                sha=r["sha"],
                url=r["url"],
                t=r["t"],
                prev=r["prev"],
                h=r["h"],
                verify="intact" if r["cid"] in ids else "missing",
                file=C.at[r["cid"], "file"],
                private=C.at[r["cid"], "private"],
                integration_lines=len(old),
                action_at_merge="re-append via Store._index_append; copy payload dir (private, gitignored)",
            )
        )
    pd.DataFrame(out).to_csv(OUT / "PAP2_INDEX_APPEND.csv", index=False)
    print(f"integration {len(old)} lines; worktree {len(now)}; appended {len(out)}")


REPORTS = [
    (
        "1(a)",
        "Lamghari-Idrissi 2020: is the loss without emergency shipments consistent with svc.scanner_q1.repair_down?",
        "Yes. Table V availability 95.0-95.6% with emergency shipments, 89.2-94.0% without: across budgets the loss is 1.0-6.4 points"
        " (0.010-0.064); paired by budget (Fable PP-R1-12) it is 1.6-5.8 points (5.8, 1.7, 1.6). Both lie inside repair_down"
        " 0|0.018|0.10; the central 0.018 sits in the lower part. The paper is vendor model output (grade C), so it corroborates the"
        " range and moves nothing (note 221).",
        "QS-PAP2-008, -009 (Table V, p.7); PAP2_LAMGHARI.csv; params/fade_reach.csv svc.scanner_q1.repair_down (params_resp/ when answered); CHECK_PAPERS2_FABLE"
        " PP-R1-12",
    ),
    (
        "1(b)",
        "Does the model have a repair-time tail that grows as local stock depletes (parts-layer cover run-down)?",
        "No. repair_down is a constant factor (1 - repair_down x the litho parts clock, the legal cut on the ASML-origin parts, from the"
        " step after the clock's first step; D-RS-FADE-07d / 07i; when answered: (1 - repair_down) on kept litho uptime from the cut) under"
        " fade_form reach only; it reads no stock or cover. The parts layer (china._parts / _step_cohort) runs down an aggregate pool S sized by"
        " cover_months and carries a backlog of down tools (b_np, b_p) once dedicated spares D and the pool run out: a count of tools"
        " waiting, in quarter steps, with no SKU depth and no repair-time distribution, and no link to repair_down. So the stock effect"
        " is a cliff when the pool empties, not a tail that lengthens as it thins. What it would take: (i) SKU-depth classes from"
        " Lamghari Table III (stock depth per part class, so some parts run out before the aggregate does); (ii) a mixture of repair"
        " times by where the part comes from: local stock (~1 h), emergency shipment (48 h, log-normal), the normal pipeline (up to"
        " 2,400-2,900 h); (iii) repair_down made a function of the remaining cover (the share of failures served from the slow"
        " branches), with the backlog's downtime taken out so the two do not count the same loss twice. That touches the fade"
        " (svc.scanner_q1.repair_down, model.fade_form reach) and the parts layer: main's call; not done.",
        "model/china.py: reach_spec / reach_kept (~714-790), _kept0 (~1308), _parts (1369), pool_per_slot = cover_months (1417),"
        " _step_cohort (1438-1472, b_np / b_p / D / S); model/core.py cover_months; QS-PAP2-004..007 (Lamghari model inputs, Table III), -010, -011 (Table V repair times)",
    ),
    (
        "4(a)",
        "Does litho.light_src.mean_yr 0.5|0.9|2.7 match the China fleet's laser generations?",
        "In words: at 40-50 billion pulses a year (QS-PM-017) the oscillator chamber, the shorter-lived part, lasts 0.26-0.33 y on the"
        " 2006-07 GT40A / GT60A, 0.40-0.50 y on the GT61A and the 2009 GT series, 0.60-0.75 y on the 2019 conventional chamber and"
        " 1.0-1.25 y on the GT65A. The low 0.5 matches the GT61A and the 2009 GT series (the GT40A / GT60A fall below it); the central 0.9 sits"
        " between the 2019 conventional chamber and the GT65A, i.e. a newer fleet; the high 2.7 is above every chamber in these papers"
        " at that pulse rate (it needs ~110-135 Bp per chamber or a lower duty). No evidence row gives the China fleet's laser"
        " generation mix, so which generation the central should rest on is open.",
        "PAP2_LIGHTSRC.csv; QS-PAP2-060..077 (Tanaka 2006, Watanabe 2007, Tsushima 2009); QS-PM-015a/b, -016a/b, -017;"
        " params/china_litho.csv litho.light_src.mean_yr",
    ),
    (
        "4(b)",
        "Is there a slot-swapping lever (swap oscillator / amplifier chambers to stretch life)?",
        "No. The litho.light_src rows are a mean life in years (and its spread); nothing models chamber slots or a swap. The nearest"
        " levers are the parts layer's r / r_keep (repair and keep shares), cover_scale and pi (the poolable share). Tsushima 2009's"
        " GRYCOS moves an oscillator chamber at end of life to the amplifier position (QS-PAP2-074) and cuts chamber replacements per"
        " 80 Bp from the conventional 6 to 4 (QS-PAP2-075): 6 / 4 = 1.5, so about mean_yr x 1.5 in chamber life. Not added (light_src rows are the fade"
        " lane's).",
        "PAP2_LIGHTSRC.csv chambers_per_80bp; QS-PAP2-073..075 (Tsushima 2009); params/china_litho.csv litho.light_src.*; model/china.py"
        " _parts (1380-1419: n, pi, r, r_keep, cover_scale)",
    ),
    (
        "4(c)",
        "Is laser gas (neon / fluorine mix) in the parts layer?",
        "No. The China parts layer has no gas consumable; neon appears only on the West side (west.neon.stock_months / .reroute in the"
        " retal_v2 ranges). A cut-off of excimer gas would act on the light source through the fleet's gas stock, which the model does"
        " not carry. Tsushima 2009 reports the gas refill interval stretched from 3 to 15 days (QS-PAP2-077), a consumable"
        " the parts layer would need as its own part to carry.",
        "QS-PAP2-077; model/core.py:388-389 (RETAL_V2_RANGES west.neon.*); model/china.py _parts (no gas part); configs/toy.yaml subsystems",
    ),
    (
        "toy.yaml",
        "Does configs/toy.yaml ~418-470 (the remote-access config) carry a scanner software / licence channel?",
        "No. 418-470 is the non-fab compute block: licensed_cap / licensed_cap_rise (the licensed-compute cap) and the US remote-access"
        " rule on rented compute (rented_rule, rented_runoff, RASA measures). The scanner licence lock is the brick scenario: line 1459"
        " ('The licence lock is not a drift: it is the brick scenario'), Q1's licence row left out (~1469), groups.litho brick: true"
        " (1446). The brick therefore overlaps a tier-S software channel only where reach_S is none: a software / licence channel for"
        " tier S would need its own row, not the remote-access config.",
        "configs/toy.yaml 408-470, 796-799 (teardown: brick), 1445-1469",
    ),
]

FOR_MAIN = [
    (
        "FADE-213-12-c1;FADE-213-13-c1;FADE-213-14-c1",
        "Lamghari-Idrissi 2020 rows still independent / B (S-b0784fd419, the TU/e copy)",
        "Left as they are (main's call, PP-R1-02). The same paper is vendor / C in QS-FR-016-l2, -017-l1, -018-l1 and QS-PAP2-001..014"
        " (one source key lamghari-idrissi-2020). svc.scanner_q1.repair_down cites FADE-213-12-c1; its central (3.2 x 48 h / 8760 ="
        " 0.018) rests on the paper's 48 h model input with Timmermans's rate; superseding them to vendor / C may move"
        " parameter_grades for repair_down (a fade row). sources.csv S-b0784fd419 provenance_type is still independent.",
        "supersede to vendor / C, or record why they stay",
    ),
    (
        "tier S: dose",
        "Does an OPM dose matching offset (He 2013 Fig. 4, QS-PAP2-078) meet the S test?",
        "Lane and Fable read no: a tool-to-tool matching offset, not the exposure-energy calibration that removes dose drift.",
        "rule; the row stays out of S meanwhile",
    ),
    (
        "tier S: matching;matching_up",
        "Do He 2013's fab-run, ASML-software matching rows put matching / matching_up in S?",
        "Passes the letter of the S test (fab runs it, on ASML software); caveats CD-not-overlay and transfer-not-recurring.",
        "rule (lane fadedefault builds tier S)",
    ),
]


def reports() -> None:
    """Write the report rows and the open questions."""
    pd.DataFrame(REPORTS, columns=["item", "question", "answer", "evidence_code_refs"]).to_csv(OUT / "PAP2_REPORTS.csv", index=False)
    pd.DataFrame(FOR_MAIN, columns=["rows", "question", "state", "for_main"]).to_csv(OUT / "PAP2_FOR_MAIN.csv", index=False)
    print(len(REPORTS), "report rows;", len(FOR_MAIN), "for-main rows")


def main() -> None:
    """Dispatch the step."""
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["claims", "index", "reports"])
    ap.add_argument("--store")
    a = ap.parse_args()
    if a.what == "claims":
        claims(Path(a.store).resolve())
    elif a.what == "index":
        index()
    else:
        reports()


if __name__ == "__main__":
    main()
