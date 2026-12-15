"""Lane FT196 (D-RS-FT-01): writes research/PX3/indep_svc_ft196.csv, the six lane-PX3 rows whose CTS link was CTS's relay of the
FT of 19 Dec 2025, re-run under the status rule (D-RS-PX3-01 item 4(ii)) with the article read directly (FT196-001..011, capture
C-73b5fd5adc8e217c). The file sorts after indep_svc.csv, so research/PX3/make_independence.py keeps these rows (keep="last") and
lane PX3's own rows stay untouched. Values are copied from the current rows; only status, evidence ids and reasons change.
Run from the repository root, then: python research/PX3/make_independence.py research/PX3/lane_rows.csv"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "research/PX3/indep_svc.csv"
OUT = ROOT / "research/PX3/indep_svc_ft196.csv"
FT = ("D-RS-FT-01 (lane FT196): the FT of 19 Dec 2025 (Olcott) is now read in full from the archive.ph snapshot Quinn supplied "
      "(capture C-73b5fd5adc8e217c; never signed in; grade C, unnamed people familiar). It reports Chinese fabs buying secondary-market "
      "stages, lenses and alignment sensors overseas and third-party companies doing the on-site engineering to upgrade existing DUV "
      "machines, with AI-chip output up after (FT196-001..003); ASML may service existing tools but not overlay upgrades or throughput gains above "
      "1% (FT196-004..006). No share, count or rate. That the tools are NXT:1980i-class and that the third parties re-did the set-up "
      "without ASML is our inference (D-RS-FT-02a); ASML was then still allowed to service these customers' existing equipment, so "
      "the article is not a record of set-up restored with the OEM absent.")
NEW = {
    "service.scanner.cover": ("independent", "FT196-001;FT196-002;FT196-003;FT196-004;FT196-005",
        "Status cts_only_no_primary_found -> independent: the row's only CTS link was CTS note 134's relay of this article, now read "
        "directly; the values are B13b's judgement (B13b-001-c1) on the FT and the OEM-staff record (W3-067-q1, RFL-016), CTS at most a "
        "cross-check. Our inference from the FT: non-OEM cover of the hardest intervention class exists (cover > 0 at the cut); it gives "
        "no fleet share: values kept 0.02|0.1|0.3, grade C, basis own_judgement."),
    "service.scanner.cover_max": ("independent", "FT196-001;FT196-002;FT196-004;FT196-005;FT196-006",
        "Status cts_as_one_of_several -> independent: CTS's only role was relaying the FT (note 134), which is now read directly; "
        "the ceiling rests on the trained-pool record (W3-110, W3-067-q1, RFL-016, B13b-006) and the FT. It supports a ceiling well above "
        "zero, no share: values kept 0.3|0.7|0.95, grade C, basis own_judgement."),
    "svc.severity.scanner": ("independent", "FT196-002;FT196-003",
        "Status cts_as_one_of_several -> independent: CTS was one relay of the FT beside RMK-036/037; the FT is now read directly and "
        "the row rests on the Russian record (RMK-001/004/023/024) and B13c-025. The FT gives no drift rate for an unserviced NXT: "
        "values kept 0|1|3.3, grade C, basis own_judgement."),
}
SETUP = ("Status cts_only_no_primary_found -> independent: the figure is B13b's own reasoning (1 - china_recal), whose only outside "
         "anchor was this FT read through CTS note 134; the FT is now read directly, so CTS is at most a cross-check. By our inference "
         "(D-RS-FT-02a) third parties re-did the set-up after stage / alignment-sensor swaps without ASML, which argues against "
         "p = 1, though not a direct record of it (svc.scanner_q1.setup.p_one stays as the gate_fails bound check, which the record now contradicts as a reading), and "
         "consistent with B13b's 'upper half' of china_recal. No rate; it does not choose among the slices: value kept, grade C, "
         "basis own_judgement.")
for s in ("low", "central", "high"):
    NEW[f"svc.scanner_q1.setup.p_{s}"] = ("independent", "FT196-001;FT196-002;FT196-003", SETUP)


def main():
    d = pd.read_csv(SRC)
    out = d[d.param_id.isin(NEW)].copy()
    assert len(out) == len(NEW), sorted(set(NEW) - set(out.param_id))
    for i, r in out.iterrows():
        status, ids, why = NEW[r.param_id]
        out.at[i, "status"] = status
        out.at[i, "primary_evidence_ids"] = f"{r.primary_evidence_ids};{ids}"
        out.at[i, "grade_before"] = r.grade_after
        out.at[i, "diff_and_why"] = (f"{why} {FT} Earlier reason (D-RS-PX3-02 / -05), superseded where it says the FT could not be "
                                     f"read: {r.diff_and_why}")
    out.to_csv(OUT, index=False)
    print(OUT, len(out))


if __name__ == "__main__":
    main()
