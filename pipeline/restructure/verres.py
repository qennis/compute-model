"""D-RS-VR-01: census of the verifier's three residual reading classes (en dash, shared scale, number words), counted from the
tables by code, and the re-run of the registered verifier over those rows only.

  python -m pipeline.restructure.verres census --tag before|after      -> validation/restructure/verres/VR_ROWS_<tag>.csv
  python -m pipeline.restructure.verres compare                         -> VR_CLASSES.csv, VR_READING_CHANGES.csv
  python -m pipeline.restructure.verres rerun [--append]               -> VR_RERUN.csv (+ results lines, decision D-RS-VR-01)

A row is in a class when its quote has the class's mark (regexes below); the census covers every in-force evidence row with a
quote (not a bracketed note) and a number. 'fails' = the verifier's value reading finds no reading and the row declares no
derivation (the (c) check fails)."""

from __future__ import annotations

import argparse
import re
from pathlib import Path

import pandas as pd

from pipeline.evidence.verify import DEFAULT_RAW_ROOTS, ROOT, Copies, Verifier, _vals, append_results, in_force_mask, load_evidence, load_results

OUT = ROOT / "validation" / "restructure" / "verres"
DECISION = "D-RS-VR-01b"  # the re-run of D-RS-VR-01b 5 (8af41410's lines: D-RS-VR-01)
_SC = r"(?:thousands?|millions?|billions?|trillions?|bn|mn|mln|bln)\b|[万亿億萬千]"
CLASSES = {
    "en dash": re.compile("[–—−]"),
    # a scale written after the last of two or more numbers joined by a comma / and / or / to / a dash
    "shared scale": re.compile(r"\d[\d.,]*\s*(?:,\s*(?:and|or)?|and|or|to|[-–—~])\s*[$€£¥]?\d[\d.,]*\s?(?:" + _SC + ")", re.I),
    "number words": re.compile(
        r"\b(?:one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|twenty|thirty|forty|fifty|"
        r"hundred|half|halves|thirds?|quarters?|fifths?|tenths?|fourths?|dozen|twice)\b",
        re.I,
    ),
}


def census() -> pd.DataFrame:
    """One row per in-force quoted evidence row: its status, value reading and failure classes."""
    from pipeline.evidence.inforce import status_in_force
    from pipeline.evidence.verify import value_reading
    from pipeline.evkit.value_check import declared_inputs

    E = load_evidence()
    st = status_in_force(E, load_results())
    Q = E[in_force_mask(E) & (E.quote != "") & ~E.quote.str.startswith("[")]
    rows = []
    for _, r in Q.iterrows():
        vs = _vals(r)
        if not vs:
            continue
        cls = [k for k, rx in CLASSES.items() if rx.search(r.quote)]
        if not cls:
            continue
        how = value_reading(r.quote, vs, r.unit_text)
        rows.append(
            dict(
                evidence_id=r.evidence_id,
                classes=";".join(cls),
                own_status=r.verification_status,
                status_in_force=st.get(r.evidence_id, ""),
                derived=declared_inputs(r),
                reading=how,
                fails=not how and not declared_inputs(r),
            )
        )
    return pd.DataFrame(rows)


def compare() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Before vs after counts per failure class, and the rows that changed."""
    b = pd.read_csv(OUT / "VR_ROWS_before.csv", dtype=str, keep_default_na=False)
    a = pd.read_csv(OUT / "VR_ROWS_after.csv", dtype=str, keep_default_na=False)
    m = b.merge(a[["evidence_id", "reading", "fails"]], on="evidence_id", suffixes=("_before", "_after"))
    out = []
    for k in CLASSES:
        g = m[m.classes.str.split(";").map(lambda c: k in c)]  # noqa: B023 (called within the same iteration)
        u = g[g.own_status == "unverified"]
        out.append(
            dict(
                klass=k,
                n_rows=len(g),
                fails_before=(g.fails_before == "True").sum(),
                fails_after=(g.fails_after == "True").sum(),
                own_unverified=len(u),
                own_unverified_fails_before=(u.fails_before == "True").sum(),
                own_unverified_fails_after=(u.fails_after == "True").sum(),
                fail_to_pass=((g.fails_before == "True") & (g.fails_after == "False")).sum(),
                pass_to_fail=((g.fails_before == "False") & (g.fails_after == "True")).sum(),
            )
        )
    changed = m[m.reading_before != m.reading_after]
    return pd.DataFrame(out), changed


def reading_changes_all() -> pd.DataFrame:
    """Every in-force row with a quote and a number whose value reading changes (before = VR_ALL_before.csv)."""
    from pipeline.evidence.verify import value_reading

    E = load_evidence()
    Q = E[in_force_mask(E) & (E.quote != "") & ~E.quote.str.startswith("[")]
    return pd.DataFrame([dict(evidence_id=r.evidence_id, reading=value_reading(r.quote, vs, r.unit_text)) for _, r in Q.iterrows() if (vs := _vals(r))])


BOUND = re.compile(
    r"(?:(?:less|fewer|more)\s+than|over|under|up\s+to|at\s+(?:least|most)|below|above|nearly|almost)\s+"
    r"(?:about\s+|around\s+)?[$€£¥]?$",
    re.I,
)


def bound_phrases() -> pd.DataFrame:
    """D-RS-VR-01c 1 (open item): in-force rows whose recorded central (value field) passes the value reading only through a
    number (digits or words) written right after a bound phrase (less / more than, over, under, up to, at least / most,
    below, above, nearly, almost)."""
    from pipeline.evidence.inforce import status_in_force
    from pipeline.evidence.verify import quote_readings, value_reading
    from pipeline.evkit.locate import pre

    E = load_evidence()
    st = status_in_force(E, load_results())
    Q = E[in_force_mask(E) & (E.quote != "") & ~E.quote.str.startswith("[")]
    same = lambda x, v: x == v or abs(x - v) <= 1e-9 * max(abs(x), abs(v))  # noqa: E731
    rows = []
    for _, r in Q.iterrows():
        try:
            v = float(r.value)
        except ValueError:
            continue
        vs = _vals(r)
        if not vs or not value_reading(r.quote, vs, r.unit_text):
            continue
        hows = [h for x, h in quote_readings(r.quote, r.unit_text) if same(x, v)]
        if not hows:
            continue
        low = pre(r.quote).lower()
        kinds = []
        for h in hows:
            m = re.match(r"'(.+?)%?'", h)
            tok = (m.group(1) if m else "").lower().lstrip("-")
            at = [a.start() for a in re.finditer(r"(?<![\w.,])" + re.escape(tok) + r"(?![\w])", low)] if tok else []
            kinds.append("words" if "(words)" in h else "digits" if at and all(BOUND.search(low[:a]) for a in at) else "")
            if kinds[-1] == "words" and not (at and all(BOUND.search(low[:a]) for a in at)):
                kinds[-1] = ""
        if kinds and all(kinds):
            rows.append(
                dict(
                    evidence_id=r.evidence_id,
                    kind="/".join(sorted(set(kinds))),
                    own_status=r.verification_status,
                    status_in_force=st.get(r.evidence_id, ""),
                    value=r.value,
                    unit=r.unit_text[:60],
                    quote=r.quote[:160],
                )
            )
    return pd.DataFrame(rows)


def rerun(ids: list[str], store: Path, append: bool) -> pd.DataFrame:
    """Run the registered verifier on the given rows, optionally appending its lines."""
    E = load_evidence()
    T = E[E.evidence_id.isin(ids)]
    v = Verifier(Copies(store, [ROOT] + [p for p in DEFAULT_RAW_ROOTS if "integration" not in str(p)]), decision=DECISION)
    res = [v.check(r) for _, r in T.iterrows()]
    if append:
        append_results(res)
    return pd.DataFrame(res)


def main(argv: list[str] | None = None) -> int:
    """Dispatch the subcommand."""
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cmd", choices=["census", "all", "compare", "rerun", "bounds"])
    ap.add_argument("--tag", default="before")
    ap.add_argument("--ids", default="")
    ap.add_argument("--store", default=str(ROOT / "evidence" / "evkit" / "store"))
    ap.add_argument("--append", action="store_true")
    a = ap.parse_args(argv)
    OUT.mkdir(parents=True, exist_ok=True)
    if a.cmd == "census":
        C = census()
        C.to_csv(OUT / f"VR_ROWS_{a.tag}.csv", index=False)
        print(len(C), "rows;", C.groupby("classes").fails.sum().to_dict())
    elif a.cmd == "all":
        reading_changes_all().to_csv(Path(f"{a.tag}"), index=False)
    elif a.cmd == "compare":
        S, ch = compare()
        S.to_csv(OUT / "VR_CLASSES.csv", index=False)
        ch.to_csv(OUT / "VR_READING_CHANGES.csv", index=False)
        print(S.to_string(index=False))
        print(len(ch), "rows whose reading changed")
    elif a.cmd == "bounds":
        B = bound_phrases()
        vc = B.status_in_force.isin(["verified", "corrected"])
        head = pd.DataFrame(
            [
                dict(
                    evidence_id="SUMMARY",
                    kind=f"digits {int((B.kind == 'digits').sum())}; words {int(B.kind.str.contains('words').sum())}",
                    own_status="",
                    status_in_force=f"{int(vc.sum())} of {len(B)} verified or corrected in force",
                    value="",
                    unit="",
                    quote="OPEN ITEM (D-RS-VR-01c 1): a central read from a number after a bound phrase "
                    "passes (c) for digits and words alike; whether it should is an evidence-policy question "
                    "proposed as a separate post-freeze lane with an advocate / skeptic debate; digits and "
                    "words to be treated alike",
                )
            ]
        )
        pd.concat([head, B], ignore_index=True).to_csv(OUT / "VR_OPEN_BOUND_PHRASES.csv", index=False)
        print(head.iloc[0].to_dict())
    else:
        R = rerun([x for x in a.ids.split(";") if x], Path(a.store), a.append)
        R.to_csv(OUT / "VR_RERUN.csv", index=False)
        print(R[["evidence_id", "result", "status", "check_b", "check_c", "reason"]].to_string(index=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
