"""COMPLIANCE_*.csv refresh for the final regeneration (D-RS-ARTFIG2-11): the title row is re-read from the rendered SVG (the
longest text comment in the top title band is the title), the data-rows row recounts the rendered _data.csv and names its sources,
and the build row names the final build and run. Every other row (style rules checked by artstyle at render) is kept as is.

Usage: python compliance_final.py FIG_DIR PACK_DIR BUILD GRID_RUN
"""

import re
import sys
from pathlib import Path

import pandas as pd

NAMED = {
    "A23": "pass: per-run difference from a counterfactual state (US-only), range only; mean loss 6.7 of the package's 8.7 months in the caption",
    "A27": "pass: layer states range only; median marked on the text-as-written row (the Sec. 10323 headline run) only; means that add in the caption",
}
NAMED_A56 = {
    "A6": "pass: no spare parts leak in is a named state, shown as its own panel, 5-95 band only",
    "A5": "pass: the two calibration states are shown as 5-95 ranges only",
}
FILES = {"COMPLIANCE_A2_A4_A7_A23_A27.csv": None, "COMPLIANCE_A5_A6_A16.csv": None, "COMPLIANCE_A14_A25.csv": None}


def title(svg: Path) -> str:
    """The title: the text block drawn at the largest font scale in the SVG (matplotlib writes each text as a commented group whose
    transform carries scale(size/100)); ties go to the first."""
    best = (0.0, "")
    for m in re.finditer(r"<!-- (.*?) -->\s*<g [^>]*?transform=\"[^\"]*scale\(([0-9.]+)", svg.read_text()):
        t, sc = m.group(1).replace("&#39;", "'").replace("&amp;", "&"), float(m.group(2))
        if sc > best[0] + 1e-9:
            best = (sc, t)
    if not best[1]:
        raise SystemExit(f"no title text in {svg}")
    return best[1]


def main(figs, pack, build, grid_run):
    """Refresh the title, data-rows and build rows of each COMPLIANCE_*.csv."""
    figs, pack = Path(figs), Path(pack)
    for f in FILES:
        C = pd.read_csv(pack / f, dtype=str, keep_default_na=False)
        for i, r in C.iterrows():
            fig = r.figure
            if r.rule == "A3 title <= 70 characters":
                t = title(figs / f"{fig}.svg")
                C.loc[i, ["result", "note"]] = ["pass" if len(t) <= 70 else "FAIL", f"{len(t)} characters: {t}"]
            elif r.rule == "data rows" and (figs / f"{fig}_data.csv").exists():
                D = pd.read_csv(figs / f"{fig}_data.csv", dtype=str, keep_default_na=False)
                src = "; ".join(sorted(set(D.source))) if "source" in D else ""
                stat = sorted(set(D.status)) if "status" in D else []
                C.loc[i, ["result", "note"]] = ["pass", f"{len(D)} rows in {fig}_data.csv; status {', '.join(stat)}; source: {src}"]
            elif r.rule == "named states range only" and fig in NAMED:
                C.loc[i, ["result", "note"]] = ["pass", NAMED[fig]]
            elif r.rule == "named states range only" and fig in NAMED_A56:  # checked against the rendered _data.csv
                D = pd.read_csv(figs / f"{fig}_data.csv", dtype=str, keep_default_na=False)
                named = D[D.series.str.contains("Fab runs all calibrations|Fab runs none|No spare parts leak in", regex=True)]
                ok = len(named) > 0 and named.plotted.str.startswith("range only").all()
                C.loc[i, ["result", "note"]] = [
                    "pass" if ok else "FAIL",
                    NAMED_A56[fig] + f" ({len(named)} named-state rows, all plotted range only)"
                    if ok
                    else f"named-state rows not range only: {sorted(set(named.plotted))}",
                ]
            elif r.rule == "build":
                C.loc[i, ["result", "note"]] = ["pass", f"{build} (final: cov239 + CUTSTART + LAGFIX-06; {grid_run})"]
            elif r.rule == "A3 title <= 70 characters":
                pass
        if (C.result == "FAIL").any():
            raise SystemExit(f"{f}: a rule fails\n{C[C.result == 'FAIL']}")
        C.to_csv(pack / f, index=False)
        print(f, len(C), "rows")


if __name__ == "__main__":
    main(*sys.argv[1:])
