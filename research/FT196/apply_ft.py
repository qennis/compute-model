"""Lane FT196 (D-RS-FT-01): folds the FT of 19 Dec 2025 (claims FT196-001..011, capture C-73b5fd5adc8e217c) into
evidence/tables/derivations.csv. Evidence ids are appended (never first, so no method reads them) and one sentence is prepended to
each reason; method, function and args are untouched, so no value can change. Rows whose grade is "none" or whose method is a
scenario definition get the sentence only (an id would lift their grade on a row that does not inform the value).
Idempotent: a row whose reason already starts with the lane's tag is left alone. Run from the repository root."""
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DER = ROOT / "evidence/tables/derivations.csv"
TAG = "[FT196, D-RS-FT-01]"
CAV = ("ASML was then still allowed to service these customers' existing equipment (FT196-004), so the article is not a record of "
       "set-up restored with the OEM absent")
FT = ("FT 19 Dec 2025 (Olcott) read in full from the archive.ph snapshot Quinn supplied (capture C-73b5fd5adc8e217c; never signed "
      "in; grade C, unnamed people familiar)")

ROWS = {
    "service.scanner.cover": ("FT196-001;FT196-002;FT196-003;FT196-004;FT196-005",
        f"{FT}: Chinese fabs bought secondary-market stages, lenses and alignment sensors for ASML DUVs, sourced overseas, and "
        "third-party companies did the on-site upgrade engineering, with AI-chip output up after (FT196-001..003); ASML may service "
        "existing tools but not overlay upgrades or throughput gains above 1% (FT196-004/005). Our inference (D-RS-FT-02a): the tools are "
        "NXT:1980i-class and non-OEM engineers can do the hardest intervention class, so cover > 0 at the cut; "
        f"{CAV}; no fleet share, count or rate: values kept 0.02|0.1|0.3, grade C. The FT is now read "
        "directly, not through CTS note 134 or the relays."),
    "service.scanner.cover_growth_q": ("FT196-002",
        f"{FT}: third-party companies upgrade existing ASML DUV machines on site (FT196-002), so a non-OEM pool exists before any cut; no growth rate: "
        "values kept 0|0.04|0.15."),
    "service.scanner.cover_max": ("FT196-001;FT196-002;FT196-004;FT196-005;FT196-006",
        f"{FT}: third-party companies did the on-site engineering of stage, lens and alignment-sensor upgrades (FT196-001/002), which ASML "
        "itself may not do beyond the permitted limits (FT196-004..006); that they also re-did the set-up is our inference (D-RS-FT-02a), "
        f"and {CAV}. It supports a ceiling well above zero; no share: values kept "
        "0.3|0.7|0.95, grade C. The FT is now read directly, not through CTS note 134 or the relays (W3-061 kept)."),
    "svc.scanner_q1.setup.p_low": ("FT196-001;FT196-002;FT196-003", None),
    "svc.scanner_q1.setup.p_central": ("FT196-001;FT196-002;FT196-003", None),
    "svc.scanner_q1.setup.p_high": ("FT196-001;FT196-002;FT196-003", None),
    "svc.scanner_q1.setup.p_one": ("",
        f"{FT}: third-party companies provided on-site engineering to upgrade existing DUV machines, with output up after "
        "(FT196-002/003). Our inference (D-RS-FT-02a): they swapped stages and alignment sensors and re-did the set-up without ASML, "
        f"which argues against p = 1 as a reading; but {CAV}, the state p describes; kept as the gate_fails bound check, never a reading."),
    "svc.severity.scanner": ("FT196-002;FT196-003",
        f"{FT}: the retrofit reports RMK-036/037 relay it (third-party upgrades of ASML DUVs, output up; FT196-002/003); it gives no "
        "drift rate for an unserviced NXT: values kept 0|1|3.3, grade C."),
    "scenario.cut_effectiveness.part": ("FT196-001;FT196-002",
        f"{FT}: the upgrade route runs on secondary-market stage, lens and sensor modules sourced overseas and shipped to China outside "
        "ASML (FT196-001/002), a parts channel off the OEM's books (our reading, D-RS-FT-02a). Consistent with the row's allowance for what customs cannot see "
        "(0.2 of the 0.3 below 1); no volume, and the modules' origin (presumably ASML's own supply chain; our inference) is not the US-origin flow the "
        "mirror test measures: values kept 0.1|0.7|1, grade C. The row does not assume parts move only through OEM channels."),
}
SETUP = (f"{FT}: third-party companies provided on-site engineering to upgrade existing DUV machines with secondary-market stages, "
         "lenses and alignment sensors, with output up after (FT196-001..003). Our inference (D-RS-FT-02a): they re-did the set-up "
         f"after these major interventions without ASML, which argues against p = 1; but {CAV}, the state p describes, "
         "so it is not a direct record of it (svc.scanner_q1.setup.p_one, kept as the gate_fails bound check). No rate; it does "
         "not choose among the slices: values and slices kept, grade C.")
D50 = (f"{FT}, cited in this reason only (FT196-001, FT196-009; not an evidence id, so the grade stays as it is): China's newest "
       "lines run ASML's 2050i and 2100i, which incorporate an upgraded stage mechanism, and fabs obtained an upgraded stage and "
       "alignment sensors on the secondary market. Our inference (D-RS-FT-02a), not the FT's: upgraded older tools move toward the "
       "2050i class; consistent with "
       "SMIC's defect-limited operating point (model.smic_op defect, OPO 2-2.75 nm). No overlay figure: values kept.")
for p in ("curve.n2.overlay_rss_defect.d50", "curve.n2.overlay_lin_defect.d50", "curve.n3.overlay_rss_defect.d50",
          "curve.n3.overlay_lin_defect.d50"):
    ROWS[p] = ("", D50)


def main():
    with DER.open(newline="") as f:
        rows = list(csv.DictReader(f))
    cols = list(rows[0].keys())
    seen = set()
    for r in rows:
        p = r["param_id"]
        if p not in ROWS or r["reason"].startswith(TAG):
            continue
        ids, text = ROWS[p]
        text = text or SETUP
        if ids:
            have = [i for i in r["evidence_ids"].split(";") if i]
            r["evidence_ids"] = ";".join(have + [i for i in ids.split(";") if i not in have])
        r["reason"] = f"{TAG} {text} {r['reason']}"
        seen.add(p)
    missing = set(ROWS) - seen - {r["param_id"] for r in rows if r["reason"].startswith(TAG)}
    if missing:
        sys.exit(f"rows not found: {sorted(missing)}")
    with DER.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, quoting=csv.QUOTE_ALL, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(f"{len(seen)} rows updated")


if __name__ == "__main__":
    main()
