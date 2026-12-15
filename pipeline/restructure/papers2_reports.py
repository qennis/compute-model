"""Reports on the institutional papers (D-RS-PAP2-01 5-6): reports only, nothing changes.

Writes, under validation/restructure/papers2/:
  PAP2_KOPP_CENSUS.csv   every derivation (any parameter, lambda_q / MTTR / setup included) and its cited evidence, tested for resting on
                         an SMT2020 row (directly, through an in-force successor, or through depends_on, transitively): the census test
  PAP2_LAMGHARI.csv      Lamghari-Idrissi's availability loss without emergency shipments against svc.scanner_q1.repair_down
  PAP2_LIGHTSRC.csv      chamber life by laser generation (QS-PAP2 / QS-PM rows) as years at QS-PM-017's pulse rate,
                         against litho.light_src.mean_yr
  PAP2_TIER_S.csv        the tier-S test on every row of research/FADEEV2/tier_map.csv (read only)
Usage: python -m pipeline.restructure.papers2_reports
"""

from __future__ import annotations

import csv
import json
import re
from pathlib import Path

import pandas as pd

from pipeline.evidence.inforce import resolve, steps

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "validation" / "restructure" / "papers2"
SMT = ("QS-FR-030", "QS-FR-031", "FADE-213-27", "FADE-213-27-c1") + tuple(f"QS-PAP2-{n:03d}" for n in range(15, 23))
CENTRALS = re.compile(r"^svc\.|^fade\.|lambda|repair|setup|mttr|mtbf|uptime", re.I)


def params() -> pd.DataFrame:
    """Every params row (low, central, high, file), the last file's row winning."""
    frames = []
    for f in sorted(ROOT.glob("params*/*.csv")):
        d = pd.read_csv(f, dtype=str, keep_default_na=False)
        if {"param", "value_low", "value_central", "value_high"} <= set(d.columns):
            d = d.rename(columns={"value_low": "low", "value_central": "central", "value_high": "high"})
            frames.append(d.assign(file=str(f.relative_to(ROOT))))
    return pd.concat(frames, ignore_index=True).drop_duplicates("param", keep="last").set_index("param")


def kopp_census(E: pd.DataFrame) -> pd.DataFrame:
    """The in-force rows that rest, directly or through derivations, on the SMT 2020 / LogiFabSim evidence."""
    Ei = E.set_index("evidence_id")
    smt = set(SMT) | {
        i for i in Ei.index if re.search(r"SMT ?2020|LogiFabSim|S-2b411e1b3a", Ei.at[i, "source_title"] + Ei.at[i, "url"] + Ei.at[i, "source_id"])
    }
    step = steps(E)
    D = pd.read_csv(ROOT / "evidence" / "tables" / "derivations.csv", dtype=str, keep_default_na=False)

    def reach(i: str, seen: set) -> set:
        """i, its in-force successors and everything they depend on (transitively)."""
        out = set()
        stack = [i]
        while stack:
            x = stack.pop()
            if x in seen:
                continue
            seen.add(x)
            out.add(x)
            for y in resolve(x, step) if x in Ei.index else []:
                stack.append(y)
            if x in Ei.index:
                stack += [d for d in Ei.at[x, "depends_on"].split(";") if d.strip()]
        return out

    rows = []
    for r in D.itertuples():
        ids = [x for x in re.split(r"[;,\s]+", r.evidence_ids) if x]
        hit = sorted(set().union(*[reach(x, set()) for x in ids]) & smt) if ids else []
        txt = re.search(r"SMT ?2020|Kopp|LogiFabSim|downcal", r.reason + r.args, re.I)
        if hit or txt or CENTRALS.search(r.param_id) and r.param_id.startswith("svc.scanner_q1"):
            rows.append(
                dict(
                    param_id=r.param_id,
                    method=r.method,
                    evidence_ids=r.evidence_ids,
                    rests_on_smt2020=bool(hit),
                    smt2020_rows_reached=";".join(hit),
                    named_in_reason=bool(txt),
                    census_test=(
                        "rests on SMT2020: recompute / regrade by the census rule (for main)"
                        if hit
                        else "not on SMT2020: nothing carries (census rule item 1-4 need a derivation that reads the row)"
                    ),
                )
            )
    return pd.DataFrame(rows)


def lamghari(E: pd.DataFrame, P: pd.DataFrame) -> pd.DataFrame:
    """The scanner repair-down range against the papers' with/without-maintenance figures."""
    Ei = E.set_index("evidence_id")
    no_em = (float(Ei.at["QS-PAP2-008", "low"]), float(Ei.at["QS-PAP2-008", "high"]))
    em = (float(Ei.at["QS-PAP2-009", "low"]), float(Ei.at["QS-PAP2-009", "high"]))
    rd = P.loc["svc.scanner_q1.repair_down"]
    lo, c, hi = (float(rd[k]) for k in ("low", "central", "high"))
    loss_lo, loss_hi = (em[0] - no_em[1]) / 100, (em[1] - no_em[0]) / 100
    rel_lo, rel_hi = 1 - no_em[1] / em[0], 1 - no_em[0] / em[1]
    return pd.DataFrame(
        [
            dict(
                quantity="availability loss without emergency shipments (Table V, p.7)",
                with_emergency=f"{em[0]}-{em[1]}%",
                without_emergency=f"{no_em[0]}-{no_em[1]}%",
                loss_points=f"{loss_lo * 100:.1f}-{loss_hi * 100:.1f}",
                loss_share_absolute=f"{loss_lo:.3f}-{loss_hi:.3f}",
                loss_share_relative=f"{rel_lo:.3f}-{rel_hi:.3f}",
                repair_down=f"{lo}|{c}|{hi}",
                inside_range=lo <= loss_lo and loss_hi <= hi,
                position=(
                    f"the span {loss_lo:.3f}-{loss_hi:.3f} lies inside {lo}|{hi}; the central {c} sits in its lower part (the span's"
                    f" midpoint {(loss_lo + loss_hi) / 2:.3f}); the paper's high {loss_hi:.3f} is under the row's high {hi}"
                ),
                reading=(
                    "consistent, inside the high (main's read). A lower bound for a full cutoff (the no-emergency case keeps a normal"
                    " resupply pipeline), so it argues against narrowing the high, not for moving the central; model output from a"
                    " vendor-authored model (QS-PAP2-008/009, C): cannot move the row alone"
                ),
                evidence="QS-PAP2-008;QS-PAP2-009",
            )
        ]
    )


def lightsrc(E: pd.DataFrame, P: pd.DataFrame) -> pd.DataFrame:
    """The light-source generations' figures against the params rows they bear on."""
    Ei = E.set_index("evidence_id")
    v = lambda i: float(Ei.at[i, "value"] or Ei.at[i, "low"])  # noqa: E731
    rate = (float(Ei.at["QS-PM-017", "value"]) / 5, float(Ei.at["QS-PM-017", "value"]) / 4)  # 200 Bp in 4-5 years
    gens = [
        ("GT40A (2006)", "QS-PAP2-061", "QS-PAP2-062"),
        ("GT60A (2007)", "QS-PAP2-064", "QS-PAP2-066"),
        ("GT61A (2007)", "QS-PAP2-065", "QS-PAP2-067"),
        ("GT series (2009, Tsushima)", "QS-PAP2-073", "QS-PAP2-073"),
        ("conventional chamber (2019 baseline)", "QS-PM-015a", "QS-PM-016a"),
        ("GT65A (2019)", "QS-PM-015b", "QS-PM-016b"),
    ]
    mean = P.loc["litho.light_src.mean_yr"]
    out = []
    for name, o, a in gens:
        osc = v(o) if o != "QS-PAP2-073" else float(Ei.at[o, "low"])
        amp = v(a) if a != "QS-PAP2-073" else float(Ei.at[a, "high"])
        two = 80 / osc + 80 / amp  # chambers replaced per 80 Bp, no slot swap (Tsushima's count: 6 at 20/40)
        out.append(
            dict(
                generation=name,
                osc_bp=osc,
                amp_bp=amp,
                evidence=f"{o};{a}",
                osc_years=f"{osc / rate[1]:.2f}-{osc / rate[0]:.2f}",
                amp_years=f"{amp / rate[1]:.2f}-{amp / rate[0]:.2f}",
                chambers_per_80bp=round(two, 1),
                years_per_chamber_any=f"{80 / two / rate[1]:.2f}-{80 / two / rate[0]:.2f}",
                mean_yr_row=f"{mean['low']}|{mean['central']}|{mean['high']}",
                pulse_rate_bp_yr=f"{rate[0]:.0f}-{rate[1]:.0f} (QS-PM-017)",
            )
        )
    return pd.DataFrame(out)


TIER_S = {
    # the second-model check (D-RS-PAP2-01c): PP-R1-01 (dose), PP-R1-04 (matching), PP-R1-05 (lens)
    "matching": (
        "PASS the letter, for main",
        "QS-PAP2-041;QS-PAP2-042;QS-PAP2-040;QS-PAP2-037",
        "Passes the letter of the S test (fab runs it, on ASML software); caveats CD-not-overlay and transfer-not-recurring;"
        " main to rule. He 2013 (Micron, fab practitioner testimony): the fab runs scanner matching (step 1 by hand against"
        " vendor specs, p.5) on ASML CDPQ, OPM / PMFC (ASML/Zeiss proprietary optical models) and ASML's Lithoserver (OTAS)"
        " (p.6); 'In our current implementation' (p.7). Caveat 1: He's matching is CD matching (illumination pupil and"
        " optical pattern matching, CD-SEM checked); the model's matching row is on overlay. Caveat 2 (Fable PP-R1-04): He"
        " describes tool-to-tool pattern matching at process transfer (an XT:1900i matched to an NXT:1950i reference in"
        " R&D, a 'proposed' four-step procedure, Fig. 3 ending in escalation to the OPC team and scanner vendor), not a"
        " recurring calibration that removes drift. Listed in PAP2_FOR_MAIN.csv.",
    ),
    "matching_up": (
        "PASS the letter, for main",
        "QS-PAP2-041;QS-PAP2-042;QS-PAP2-040",
        "The downtime of the matching row: the same fab-run matching on ASML software (He 2013, p.5-6). Passes the"
        " letter of the S test (fab runs it, on ASML software); caveats CD-not-overlay and transfer-not-recurring; main to"
        " rule.",
    ),
    "dose": (
        "FAIL (matching offset, not the dose calibration), for main",
        "QS-PAP2-038;QS-PAP2-078",
        "F stays on the hewa.cn ad (FADE-212-10-c2: the fab calibrates exposure energy); no captured source says that calibration"
        " runs on ASML software or models. He 2013 does list dose as an OPM matching knob (Fig. 4, p.7: 'Knob = NA, sigma_i,"
        " sigma_o, R_x, ellip, dose, PixelIntensity', and Delta dose in the sub-recipe for the TBM scanner; QS-PAP2-078, read"
        " from the rendered page) besides a source of CD mismatch (Table 1, p.2). But dose there is a tool-to-tool matching"
        " offset in OPM, not the exposure-energy calibration that removes dose drift, so on the strict test dose stays out of"
        " S. For main (PAP2_FOR_MAIN.csv).",
    ),
    "lens_ageing": (
        "FAIL (who runs it not stated)",
        "QS-PAP2-029;QS-PAP2-030;QS-PAP2-032;QS-PAP2-040",
        "van de Kerkhof 2004 (ASML): lens set-up in the tool with ILIAS (p.4); drift 'controlled using ILIAS' by regular ILIAS"
        " measurements in a PM programme, no wafers (p.6). It covers the correction, but never says the fab runs it."
        " He 2013 p.5 (QS-PAP2-040): the fab's own step-1 check covers cold lens aberration (ILIAS), a measurement against"
        " vendor specification only, not a correction; the row still fails.",
    ),
    "lens_heating": (
        "FAIL (who runs it not stated)",
        "QS-PAP2-030;QS-PAP2-040",
        "As lens_ageing; lens heating is not the cold-lens ILIAS check. QS-PAP2-040: the fab's ILIAS check is a measurement only.",
    ),
    "lens_heating_up": (
        "FAIL (who runs it not stated)",
        "QS-PAP2-030;QS-PAP2-040",
        "As lens_ageing (QS-PAP2-040: the fab's ILIAS check is a measurement only).",
    ),
}


def tier_s() -> pd.DataFrame:
    """Each tier-map row's reading from the papers (TIER_S), with its evidence ids."""
    T = pd.read_csv(ROOT / "research" / "FADEEV2" / "tier_map.csv", dtype=str, keep_default_na=False)
    E = pd.read_csv(ROOT / "evidence" / "tables" / "evidence.csv", dtype=str, keep_default_na=False).set_index("evidence_id")
    out = []
    for row in dict.fromkeys(T.row):
        cur = T[T.row == row].iloc[0]
        res, ids, why = TIER_S.get(
            row,
            (
                "FAIL (no capture on a fab-run, ASML-software calibration of this row)",
                "",
                "No captured source in this batch or the tier map ties this row's calibration to ASML software run by the fab.",
            ),
        )
        caps, pages, quotes = [], [], []
        for i in [x for x in ids.split(";") if x]:
            lf = json.loads(E.at[i, "legacy_fields"])
            caps.append(lf.get("capture_id") or lf.get("capture_id_hand_attached") or "")
            pages.append(E.at[i, "locator"])
            quotes.append(E.at[i, "quote"])
        out.append(
            dict(
                row=row,
                channel=cur.channel,
                tier_now=cur.tier,
                tier_s_test=res,
                evidence_ids=ids,
                captures=" | ".join(caps),
                pages=" | ".join(pages),
                quotes=" | ".join(quotes),
                status=" | ".join(E.at[i, "verification_status"] for i in ids.split(";") if i),
                reason=why,
            )
        )
    out.append(
        dict(
            row="(van den Brink 1989 / 1993)",
            channel="",
            tier_now="",
            tier_s_test="analogy only",
            evidence_ids="QS-PAP2-043..050;QS-PAP2-052..059",
            captures="C-6ec9ea14a9aba83a | C-e3f4a01b7e6fd2c4",
            pages="",
            quotes="",
            status="1993 verified (locator or token check); 1989 flagged NO_CAPTURE",
            reason=(
                "PAS-stepper era: re-matching by software machine constants, fab-made reference wafers stable +/-30 nm a year,"
                " stage-servo / alignment faults to service. Analogy for NXT: corroborates rows already in F; cannot alone move"
                " an NXT row (note 221). Who runs the matching is not stated."
            ),
        )
    )
    return pd.DataFrame(out)


def main() -> None:
    """Write the four report CSVs."""
    E = pd.read_csv(ROOT / "evidence" / "tables" / "evidence.csv", dtype=str, keep_default_na=False)
    P = params()
    for name, df in (
        ("PAP2_KOPP_CENSUS.csv", kopp_census(E)),
        ("PAP2_LAMGHARI.csv", lamghari(E, P)),
        ("PAP2_LIGHTSRC.csv", lightsrc(E, P)),
        ("PAP2_TIER_S.csv", tier_s()),
    ):
        df.to_csv(OUT / name, index=False, quoting=csv.QUOTE_MINIMAL)
        print(f"--- {name}\n{df.to_string(max_colwidth=70)}")


if __name__ == "__main__":
    main()
