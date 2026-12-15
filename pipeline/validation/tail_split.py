"""What sets the high tail of the headline's rows (D274). Diagnosis, results seen: it never sets a default and never enters the
gate; the brief reads one sentence for each row from it where the file names the run.

The top of the no-reprioritisation row (M) is expected to be one mechanism, the AI subfleet's scanners losing throughput through
unrepaired parts (the light source, the resist supply) times the service fade, and the top of the full-priority row (M-full) the
groups full priority cannot help (an HBM back-end group whose parts no donor holds, or a small drawn reach of the moved scanners).
The knock-outs of pipeline.validation.sb_decomposition switch off the fade and the parts the histories exercise, which do not
include the light source, so they do not show this split. This step measures it on the run itself.

Method: the run's lead slice (p central, SMIC defect-limited), US holds (TC), relative delay in installed compute at 16 quarters
(outputs/draws.parquet); for M and for M-full, the draws at or above the row's `--top` quantile (0.9: the top tenth). Each draw is
re-run from the run's own config.yaml, params_used.csv and outputs/draw_parameters.parquet (china.simulate, the baseline and the
row's scenario), and its relative delay recomputed (phase2.series on the pair): `repro_diff` is its distance from the parquet's
value (the step stops above `TOL`). At the draw's 16th quarter after the cut:

    scanner_uptime        the Western scanners running over those installed, scenario over baseline (U/N of group litho, W)
    fade_ai               the service fade's multiplier on the AI subfleet's scanners (1: no fade)
    parts_loss, fade_loss 1 - scanner_uptime, 1 - fade_ai
    litho_limit           the part that limits the scanners where they are short
    bind, bind_hbm        the binding group, and whether it is on the HBM chain
    r_keep, part_eff,     litho.light_src.r_keep, scenario.cut_effectiveness.part, realloc.tools.reach (the draw's values)
    tools_reach

Writes validation/results/tail_split.csv: one row per (row, draw), with `run`, `top` and the label "diagnosis (results seen)".

Usage: python -m pipeline.validation.tail_split --run runs/<id> [--top 0.9]
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "validation" / "results" / "tail_split.csv"
LABEL = "diagnosis (results seen)"
ROWS = ("M", "M-full")
LEAD = "p-central_op-defect"
TOL = 0.05  # months: the parquet stores the run's values; a re-run that misses by more is not the run's draw


def lead_values(run_dir: Path, allied: str, q: int = 16) -> pd.Series:
    """The run's relative delay at q quarters, US holds, by draw (the lead slice)."""
    x = pd.read_parquet(
        run_dir / "outputs" / "draws.parquet",
        columns=["slice", "draw", "allied", "retaliation", "series", "q_since_cut", "value"],
        filters=[("series", "==", "relative_installed"), ("q_since_cut", "==", q), ("allied", "==", allied), ("retaliation", "==", "TC")],
    )
    return x[x.slice == LEAD].set_index("draw").value.sort_index()


def setup(run_dir: Path):
    """(cfg with the run's scenario block as phase2, table, grid, draw parameters by draw) from the run's own files."""
    from model import phase2
    from model.core import make_grid, ranged

    cfg = yaml.safe_load(open(run_dir / "config.yaml"))
    cfg = dict(cfg, phase2=cfg[cfg.get("phase8b", {}).get("block", "phase6")])
    table = pd.read_csv(run_dir / "params_used.csv", dtype=str, keep_default_na=False).set_index("param")
    grid = make_grid(cfg["horizon"])
    phase2._CUT_HIGH["v"] = ranged(table).get("scenario.cut_start_q", (0, 0, float(table.value_central["scenario.cut_start_q"])))[2]
    X = pd.read_parquet(run_dir / "outputs" / "draw_parameters.parquet")
    if "slice" in X.columns:
        X = X[X.slice == LEAD] if (X.slice == LEAD).any() else X
    X = X.set_index("draw").drop(columns=["run_id", "slice"], errors="ignore")
    return cfg, table, grid, X


def one(cfg, table, grid, X, draw: int, allied: str, q: int = 16) -> dict:
    """The split at q quarters for one draw of one row."""
    from model import china, phase2
    from model.core import derived, values

    p = values(table, {k: float(v) for k, v in X.loc[draw].items()})
    out, _ = phase2.series(p, cfg, grid, [(allied, "TC")])
    rel = float(out[(allied, "TC")]["relative_installed"][q])
    p = derived(p, cfg)
    base = china.simulate(p, cfg, grid)
    z = china.simulate(p, cfg, grid, phase2.specs(cfg)[0][allied], base=base)
    t = grid.cut_step(p) + q * grid.spq
    un = lambda r: r["U"]["litho"]["W"][t] / max(r["N"]["litho"]["W"][t], 1e-12)  # noqa: E731
    up = un(z) / max(un(base), 1e-12)
    fade = float(z["fade"]["ai"][t]) if "fade" in z else 1.0
    bind = z["bind"][t]
    return dict(
        draw=draw,
        value=rel,
        scanner_uptime=float(up),
        fade_ai=fade,
        parts_loss=float(1 - up),
        fade_loss=float(1 - fade),
        litho_limit=z["limit"]["litho"][t],
        bind=bind,
        bind_hbm=cfg["china"]["groups"][bind]["chain"] == "hbm",
        r_keep=float(p.get("litho.light_src.r_keep", np.nan)),
        part_eff=float(p.get("scenario.cut_effectiveness.part", np.nan)),
        tools_reach=float(p.get("realloc.tools.reach", np.nan)),
    )


def compute(run_dir: Path, top: float = 0.9) -> pd.DataFrame:
    """Rerun each row's top-tail draws (above the `top` quantile) to see which mechanism sets them."""
    cfg, table, grid, X = setup(run_dir)
    rows = []
    for a in ROWS:
        v = lead_values(run_dir, a)
        sel = v[v >= v.quantile(top)]
        for d, val in sel.items():
            r = one(cfg, table, grid, X, int(d), a)
            r.update(row=a, repro_diff=abs(r["value"] - float(val)), value=float(val))
            if not r["repro_diff"] <= TOL:
                raise SystemExit(f"draw {d} of {a} does not reproduce {run_dir.name} (difference {r['repro_diff']:g} months)")
            rows.append(r)
        print(f"{a}: {len(sel)} draws at or above the {top:g} quantile ({v.quantile(top):.2f} months)", flush=True)
    t = pd.DataFrame(rows)
    t.insert(0, "row", t.pop("row"))
    return t.assign(run=run_dir.name, top=top, status=LABEL)


def main(argv: list[str] | None = None) -> None:
    """Command line: the tail split table."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--run", required=True, help="the canonical run's folder, runs/<id>")
    ap.add_argument("--top", type=float, default=0.9)
    ap.add_argument("--out", default=str(OUT))
    a = ap.parse_args(argv)
    run_dir = Path(a.run) if Path(a.run).is_absolute() else ROOT / a.run
    t = compute(run_dir, a.top)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    t.to_csv(a.out, index=False, float_format="%.4f")
    g = t.groupby("row")
    print(g[["value", "scanner_uptime", "fade_ai", "parts_loss", "fade_loss", "bind_hbm"]].median().to_string())


if __name__ == "__main__":
    main()
