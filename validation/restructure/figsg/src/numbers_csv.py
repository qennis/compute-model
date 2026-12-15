"""NUMBERS.csv: every number in out/G*_data.csv in long form (one row per statistic), flagged plotted / data file only, with its source."""

import csv
import glob
from pathlib import Path

from pipeline.paths import release_dir

HERE = Path(__file__).resolve().parents[1]
rows = []
for f in sorted(glob.glob(str(HERE / "out" / "G*_data.csv"))):
    for i, r in enumerate(csv.DictReader(open(f)), start=2):
        plotted = "data file only" not in (r.get("extra") or "") and "not plotted" not in r["series"]
        for st in ("p05", "p10", "p50", "p90", "p95"):
            if r[st] not in ("", None):
                rows.append(
                    dict(
                        figure=r["figure"],
                        panel=r["panel"],
                        series=r["series"],
                        combo=r["combo"],
                        date=r["date"],
                        unit=r["unit"],
                        stat=st,
                        value=r[st],
                        plotted=("yes" if plotted and st in ("p10", "p50", "p90") else ("yes (whisker)" if plotted and r["figure"] == "G6" else "csv only")),
                        n_draws=r["n_draws"],
                        source=r["source"],
                        data_file=f"out/{Path(f).name}:{i}",
                    )
                )
for f in sorted(glob.glob(str(HERE / "out" / "G*_derived.csv"))):
    for i, r in enumerate(csv.DictReader(open(f)), start=2):
        rows.append(
            dict(
                figure=r["figure"],
                panel="title / caption",
                series=r["quantity"],
                combo="",
                date="",
                unit="",
                stat="derived",
                value=r["value"],
                plotted="title or caption",
                n_draws="",
                source=r["derivation"],
                data_file=f"out/{Path(f).name}:{i}",
            )
        )
hl = release_dir() / "cts_pack" / "headline.csv"
if hl.exists() and "run" in open(hl).readline():
    for i, r in enumerate(csv.DictReader(open(hl)), start=2):
        for st in ("p05", "p10", "p50", "p90", "p95"):
            if r.get(st) not in ("", None):
                rows.append(
                    dict(
                        figure="headline.csv",
                        panel=r["quantity"],
                        series=r["scenario"],
                        combo=r["combo"],
                        date=r["date"],
                        unit=r["unit"],
                        stat=st,
                        value=r[st],
                        plotted="headline table",
                        n_draws=r["n_draws"],
                        source=f"[{r['run']}] {r['source']}",
                        data_file=f"cts_pack/headline.csv:{i}",
                    )
                )
with open(HERE / "NUMBERS.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
print(len(rows), "rows")
