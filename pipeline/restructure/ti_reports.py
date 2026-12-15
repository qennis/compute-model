"""The Information reports (D-RS-TI-01 3, 5): report-only CSVs, read from the tables and config by code.
  validation/restructure/theinfo/TI_RRFIX.csv           the RRFIX on-basis test of "half of the raw speed" (QS-TI-021b) against the
                                                         per-chip 0.505 row (ROUT-003) and Epoch's chip table (Q4-4-001)
  validation/restructure/theinfo/TI_OUTPUT_RANGE.csv    whether each section-1 TI row is consistent with conv.output_mh100e_q's
                                                         in-force range (report only; the helper's 0.22-0.40 band is not a row)
  validation/restructure/theinfo/TI_CONFIG_COUNTRIES.csv the remote-access config (configs/toy.yaml lines 418-470) against the IFR's
                                                         five countries (IFR-17) and the leak's seven (QS-TI-013 / -l1)
  validation/restructure/theinfo/TI_KCS_PDF_CHECK.csv    QS-TI-K01 / K02 checked against the KCS release pdf (D-RS-TI-01b 6)
Usage: python -m pipeline.restructure.ti_reports [--store evidence/evkit/store]"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "validation" / "restructure" / "theinfo"
IFR5 = {"ID": "Indonesia", "MY": "Malaysia", "SG": "Singapore", "TH": "Thailand", "BR": "Brazil"}
LEAK = {"NO": "Norway", "ZA": "South Africa"}


def main() -> None:
    """Write the report-only CSVs."""
    E = pd.read_csv(ROOT / "evidence" / "tables" / "evidence.csv", dtype=str, keep_default_na=False).set_index("evidence_id")
    D = pd.read_csv(ROOT / "evidence" / "tables" / "derivations.csv", dtype=str, keep_default_na=False)
    # --- RRFIX: same quantity, same basis (precision, dense / sparse, H100 reference), a stated method
    rows = []
    ti = E.loc["QS-TI-021b"]
    for ref in ("ROUT-003", "Q4-4-001"):
        if ref not in E.index:
            continue
        r = E.loc[ref]
        # the 950-class figure each reference row states (Q4-4-001's own value is the 910C's 0.76; its 950PR figure is in the
        # quantity text: TI-R1-02)
        m = re.search(r"950(?:DT and 950)?PR\)?\s+(\d\.\d+)", r.quote if ref == "ROUT-003" else r.quantity)
        ref_val = m.group(1) if m else r.value
        basis = {
            "ROUT-003": ("ROUT-003 (IFP) is dense 8-bit: 950DT / 950PR 1 PFLOP/s dense FP8 / H100 1,979 TFLOP/s = 0.505"),
            "Q4-4-001": (
                "Q4-4-001 (Epoch's chip-types table) is 8-bit dense OP/s / 1,979 (H100 = 1); its 950-class entry is the"
                " 950PR 0.505 (the 950DT is not listed; the row's own value 0.76 is the 910C)"
            ),
        }[ref]
        rows.append(
            dict(
                ti_row="QS-TI-021b",
                ti_grade=ti.grade,
                ti_quote=ti.quote,
                ti_value=ti.value,
                reference_row=ref,
                reference_grade=r.grade,
                reference_value=ref_val,
                reference_basis=r.quantity[:200],
                same_quantity="yes (950-class per-chip speed relative to the H100)",
                same_basis=(
                    "no: the article states 'half of the raw speed' with no precision (FP8 / INT8 / FP16), no dense /"
                    " sparse, a round 'half', unattributed in the passage; " + basis
                ),
                independent_ab_source="no (grade C testimony; and not on basis)",
                verdict=(
                    "corroborating testimony: consistent with 0.505 (|0.5 - 0.505| = 0.005) but not a second A/B source"
                    " on the row's quantity; moves nothing (note 222 section 1)"
                ),
            )
        )
    pd.DataFrame(rows).to_csv(OUT / "TI_RRFIX.csv", index=False)
    # --- the output row's in-force range and the section-1 TI rows (qualitative: direction only)
    d = D[D.param_id == "conv.output_mh100e_q"].tail(1).iloc[0]
    a = json.loads(d.args)
    rng = f"{a['value_low']}|{a['value_central']}|{a['value_high']}"
    reading = {
        "QS-TI-001": "release 1Q27, no volume: timing only; consistent (release is not ramp)",
        "QS-TI-002": "960DT mostly to DeepSeek: early 960DT volume small; consistent with a 2027Q1 mostly 950-class, inside the range",
        "QS-TI-020": "960DT on Korean HBM, customers source memory: high end contingent on HBM supply; consistent with a wide high",
        "QS-TI-004": "950DT scale supply from the turn of the year, demand unmet: supply-constrained 2027Q1; consistent, no number",
        "QS-TI-003": "950DT supernodes shipping 'at high volume' (anonymous): more optimistic than Xu; no number; inside the range",
        "QS-TI-021a": "950DT price up on HBM cost: HBM binding; no number; consistent",
        "QS-TI-021b": "half of H100 raw speed: corroborates the 0.505 per-chip factor (TI_RRFIX.csv); does not move the row",
        "QS-TI-022": "960DT doubles HBM per chip: each 960DT draws more scarce HBM; no number; consistent",
        "QS-TI-005": "DeepSeek needs >10k 950DTs: demand, not output; not a bound on the row",
        "QS-TI-006": "Epoch relay B300 ~7x Ascend 950 (precision unstated, FP4-consistent): per-chip context; does not move the row",
    }
    pd.DataFrame(
        [
            dict(
                param="conv.output_mh100e_q",
                in_force_range=rng,
                method=d.method,
                row=k,
                grade=E.loc[k, "grade"],
                reading=v,
                consistent="yes (qualitative: no TI row states an output number)",
            )
            for k, v in reading.items()
        ]
    ).to_csv(OUT / "TI_OUTPUT_RANGE.csv", index=False)
    # --- the remote-access config: which countries it names
    lines = (ROOT / "configs" / "toy.yaml").read_text().splitlines()[417:470]
    block = "\n".join(lines)
    named = {c: n for c, n in {**IFR5, **LEAK}.items() if re.search(rf"\b{c}\b|{n}", block)}
    ifr = E.loc["IFR-17"]
    out = [
        dict(
            item="configs/toy.yaml lines 418-470 (rented_rule, rented_runoff, rented_wind_shape, ...)",
            countries_named=";".join(sorted(named)) or "(none)",
            finding=(
                "no country list: the rule enters as one share, nonfab.rented.rule_reach (0.2|0.55|0.9), applied to the rented"
                " stream and leased pool; country scope lives only in the evidence its derivation reads"
                if not named
                else "names: " + ", ".join(named.values())
            ),
            mismatch_with_ifr5="none (nothing to mismatch)" if not named else ";".join(sorted(set(named) - set(IFR5))) or "none",
        ),
        dict(item="IFR-17 (A, the published rule)", countries_named="ID;MY;SG;BR;TH", finding=ifr.quote, mismatch_with_ifr5="-"),
        dict(
            item="QS-TI-013 (C, 11 Nov leak) -> QS-TI-013-l1 (D)",
            countries_named="SG;MY;TH;BR;ID;NO;ZA",
            finding="superseded by IFR-17: NO and ZA are not in the published rule",
            mismatch_with_ifr5="NO;ZA (leak only)",
        ),
    ]
    rr = D[D.param_id == "nonfab.rented.rule_reach"].tail(1).iloc[0]
    out.append(
        dict(
            item="nonfab.rented.rule_reach derivation (in force)",
            countries_named="",
            finding="cites IFR-17: "
            + ("yes" if "IFR-17" in rr.evidence_ids.split(";") else "no")
            + "; cites RT11-019: "
            + ("yes" if "RT11-019" in rr.evidence_ids.split(";") else "no")
            + " (report only; main's call whether the five-country row should be cited)",
            mismatch_with_ifr5="",
        )
    )
    pd.DataFrame(out).to_csv(OUT / "TI_CONFIG_COUNTRIES.csv", index=False)
    print(pd.DataFrame(out)[["item", "countries_named", "mismatch_with_ifr5"]].to_string(index=False))
    print("output range", rng)
    kcs_pdf_check(E)


KCS_PDF, KCS_HWPX = "C-29e4925bcb74f6b4", "C-0ea2e360b0e08bb2"


def kcs_pdf_check(E: pd.DataFrame) -> None:
    """K01 / K02 against the release pdf (evkit's locator), plus what the pdf says about memory / HBM (nothing expected)."""
    from pipeline.evkit.capture import Store
    from pipeline.evkit.extract import extract
    from pipeline.evkit.locate import find_quote

    st = Store(ROOT / "evidence" / "evkit" / "store")
    if KCS_PDF not in st.index() or not st.has(KCS_PDF):
        return
    c = st.load(KCS_PDF)
    d = extract(st.payload(c), "application/pdf", c.final_url)
    txt = "\n".join(x.text for x in d.segments)
    rows = []
    for k in ("QS-TI-K01", "QS-TI-K02"):
        r = E.loc[k]
        m = find_quote(d, r.quote)
        rows.append(
            dict(
                row=k,
                value=r.value,
                unit=r.unit_text,
                quote=r.quote,
                pdf_capture=KCS_PDF,
                pdf_sha256=c.payload_sha256,
                located=m.status,
                value_in_pdf=f"{int(float(r.value)):,}" in txt,
                note=(
                    "pdf header: 보도자료, 배포 2026. 7. 6.(월) 09:00 (the board posted it 2026-07-09); same figure"
                    if f"{int(float(r.value)):,}" in txt
                    else "figure not found"
                ),
            )
        )
    mem = [w for w in ("HBM", "고대역", "메모리", "반도체 칩") if w in txt]
    rows.append(
        dict(
            row="(pdf text)",
            value="",
            unit="",
            quote="",
            pdf_capture=KCS_PDF,
            pdf_sha256=c.payload_sha256,
            located="",
            value_in_pdf="",
            note="memory / HBM terms in the release: " + (";".join(mem) or "none (not HBM-specific)"),
        )
    )
    pd.DataFrame(rows).to_csv(OUT / "TI_KCS_PDF_CHECK.csv", index=False)
    print(pd.DataFrame(rows)[["row", "located", "value_in_pdf", "note"]].to_string(index=False))


if __name__ == "__main__":
    main()
