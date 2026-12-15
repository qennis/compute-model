"""The v2 usd lines into grid rows (D-RS-A2-05): python -m econ.west_econ.grid_part --draws <npz> --out <csv> --run-id <id>

--draws is econ/tests/check_a2_v2_repro.py's --draws-out: per entry '<entry>|<line>/<window>/<country or ALL>' -> per-draw array on
the 5 x 2,000 index (seed-major, draws.draw_ids() order). Every v2 example entry gets, on the west side, axis usd, level diff:
output_va (ok), gross_output and supplier_va (provisional), in total and by country, for 2027 (year_1) and 2028 (year_2), grade D;
delayed_capex not_built (total, both years). Combo = the entry (no response or paired shock in it; neither-renewed's C0 term is
inside the entry). Written through grid.GridWriter (validated).
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np

from econ.west_econ import ENGINE_SHA256

YEAR = {"year_1": "2027", "year_2": "2028"}
STATUS = {"output_va": "ok", "gross_output": "provisional", "supplier_va": "provisional"}
GRADE = "D"


def rows(draws: dict, run_id: str, module_sha: str = ENGINE_SHA256):
    """A GridWriter holding every v2 entry's west usd cells (and delayed_capex not_built)."""
    import draws as D
    from grid import GridWriter

    n = len(D.draw_ids())
    w = GridWriter(run_id, module_sha, n_draws=n)
    entries = sorted({k.split("|", 1)[0] for k in draws})
    for e in entries:
        for k in sorted(x.split("|", 1)[1] for x in draws if x.startswith(e + "|")):
            line, win, cty = k.split("/")
            if line not in STATUS:
                continue
            w.add(e, e, "west", "usd", line, YEAR[win], np.asarray(draws[f"{e}|{k}"]), grade=GRADE, status=STATUS[line], country="" if cty == "ALL" else cty)
        for y in YEAR.values():
            w.not_built(e, e, "west", "usd", "delayed_capex", y)
    return w


# Cell notes (D-RS-INT-03): the grid has no note column, so the cells' caveats go to a sidecar (grid/notes/<part>.csv,
# keyed on entry, line, country). Lower bound: C0's antimony other_uses line (US, use_share 0.45) has no industry row, so it is in
# output_va but left out of gross_output and supplier_va (45.5% of C0_S4_policed's Tc0 year-1 VA, 42.3% of relabel_ev's, 17.3% of
# C0 origin's); the neither-renewed entries carry it through their C0 term (7.8% of neither strict). Two-code US lines (S4_policed,
# S0q_squeezed): autos_336111_336112, auto_parts_3363A0_336320 and sensors_336320_336390 take the second industry's ratios for both
# codes (US gross_output +1.3% to -0.4%, supplier_va +1.9% to -0.6% against gross-output-weighted ratios; other countries within
# 0.5%, S0q within 0.9%).
LOWER_BOUND = ("rv2_C0_", "rv2_neither_")
TWO_CODE = ("rv2_S4_policed_", "rv2_S0q_squeezed_")


def notes(grid_rows) -> list[dict]:
    """[{entry, line, country, note}] for the cells with a caveat (see above), from the grid part's rows (entry, line, country)."""
    out = []
    keys = sorted({(r["entry"], r["line"], r["country"]) for r in grid_rows if r["line"] in ("gross_output", "supplier_va")})
    for e, line, cty in keys:
        if e.startswith(LOWER_BOUND) and cty in ("", "US"):
            out.append(
                dict(
                    entry=e,
                    line=line,
                    country=cty,
                    note="lower bound: C0's antimony other_uses line (US) has no industry "
                    "row and is left out of gross_output and supplier_va (CHECK_a2; D-RS-A2-05, D-RS-INT-03)",
                )
            )
        if e.startswith(TWO_CODE) and cty in ("", "US"):
            out.append(
                dict(
                    entry=e,
                    line=line,
                    country=cty,
                    note="two-code US lines (autos, auto parts, sensors) take the second "
                    "industry's ratios: US gross_output +1.3% to -0.4%, supplier_va +1.9% to -0.6% (CHECK_a2; D-RS-INT-03)",
                )
            )
    return out


def write_notes(part: Path, out: Path) -> int:
    """Write the cell notes of a written grid part to out; returns the number of notes."""
    import pandas as pd

    g = pd.read_csv(part, dtype=str, keep_default_na=False)
    n = pd.DataFrame(notes(g.to_dict("records")), columns=["entry", "line", "country", "note"])
    out.parent.mkdir(parents=True, exist_ok=True)
    n.to_csv(out, index=False)
    return len(n)


def main(argv=None) -> int:
    """Command line: write the grid part (or, with --notes-from, its cell notes)."""
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--draws")
    ap.add_argument("--out")
    ap.add_argument("--run-id")
    ap.add_argument("--notes-from", help="a written grid part: write its cell notes to --notes-out and stop")
    ap.add_argument("--notes-out", default="grid/notes/a2_west_econ.csv")
    a = ap.parse_args(argv)
    if a.notes_from:
        print(f"{write_notes(Path(a.notes_from), Path(a.notes_out))} notes -> {a.notes_out}")
        return 0
    if not (a.draws and a.out and a.run_id):
        ap.error("--draws, --out and --run-id are required (or --notes-from)")
    z = np.load(a.draws)
    w = rows({k: z[k] for k in z.files}, a.run_id)
    p = w.write(Path(a.out))
    print(f"{len(w.rows)} rows -> {p}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
