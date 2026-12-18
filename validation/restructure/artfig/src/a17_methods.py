"""A17: methods schematic, plus the model-scale facts for the methods box (numbers_methods.csv).

The schematic shows the model's structure (no estimates). The facts are counted from this checkout:
  parameter rows   grid/build.py setup(): the combined parameter table the canonical grid samples (rows; rows with low < high)
  grades           evidence/tables/parameter_grades.csv, context main ("none" = scenario definitions and ungraded rows)
  evidence         evidence/tables/evidence.csv rows by grade; evidence/tables/sources.csv rows
  draws            grid/build.py SEEDS x N_PER_SEED
  tests            'def test_' functions under tests/
  decisions        analysis_plan/decisions.yaml and deviations.yaml entries

usage: python validation/restructure/artfig/src/a17_methods.py OUT_DIR"""

from __future__ import annotations

import glob
import re
import os
import subprocess
import sys
from pathlib import Path

LANE = Path(__file__).resolve().parents[1]
REPO = LANE.parents[2]
sys.path[:0] = [str(LANE / "src"), str(REPO), str(REPO / "grid")]
import pandas as pd  # noqa: E402
import packenv  # noqa: E402
from datetime import datetime  # noqa: E402

COUNT_DATE = datetime.strptime(packenv.PACK_DATE, "%d %b %Y").strftime("%Y-%m-%d")  # the counts are of this tree, as of the pack date
from artstyle import C, finish, frame  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402


def facts():
    """The model-scale facts for the methods box (rows of numbers_methods.csv) and the build they were counted at."""
    import pandas as pd
    import build as B

    _, t, _, _ = B.setup()
    lo, hi = pd.to_numeric(t.value_low, errors="coerce"), pd.to_numeric(t.value_high, errors="coerce")
    pg = pd.read_csv(REPO / "evidence/tables/parameter_grades.csv")
    g = pg[pg.context == "main"].drop_duplicates("name").set_index("name").grade.reindex(t.index).fillna("none")
    ev = pd.read_csv(REPO / "evidence/tables/evidence.csv", dtype=str, low_memory=False)
    src = pd.read_csv(REPO / "evidence/tables/sources.csv", dtype=str)
    tests = sum(len(re.findall(r"^\s*def test_", Path(f).read_text(), re.M)) for f in glob.glob(str(REPO / "tests/**/*.py"), recursive=True))
    dec = len(re.findall(r"^- id:", (REPO / "analysis_plan/decisions.yaml").read_text(), re.M))
    dev = len(re.findall(r"^- id:", (REPO / "analysis_plan/deviations.yaml").read_text(), re.M))
    # the model build = the last commit that touched anything outside the figure scripts (figure commits add only figure code)
    label = os.environ.get("MATCH_A17_LABEL")  # names the tree (e.g. "compute-model 1.1.0") when it is not a figure-branch checkout
    head = label or subprocess.run(
        ["git", "-C", str(REPO), "log", "-1", "--format=%h", "--abbrev=8", "--", ".", ":(exclude)validation/restructure/artfig"], capture_output=True, text=True
    ).stdout.strip()
    dirty = subprocess.run(
        ["git", "-C", str(REPO), "status", "--porcelain", "--untracked-files=no", "--", ".", ":(exclude)validation/restructure/artfig"],
        capture_output=True,
        text=True,
    ).stdout.strip()
    assert not dirty or os.environ.get("MATCH_A17_ALLOW_DIRTY"), f"model files differ from {head}: {dirty[:200]}"
    rows = [
        ("param_rows_total", "parameter rows in the canonical table", len(t)),
        ("param_rows_ranged", "parameter rows with a range (low < high)", int((hi > lo).sum())),
    ]
    rows += [(f"param_rows_grade_{k}", f"parameter rows graded {k}", int(v)) for k, v in g.value_counts().items()]
    rows += [(f"param_rows_ranged_grade_{k}", f"ranged parameter rows graded {k}", int(v)) for k, v in g[hi > lo].value_counts().items()]
    rows += [("evidence_claims_total", "evidence claims (rows)", len(ev))]
    rows += [(f"evidence_claims_grade_{k}", f"evidence claims graded {k}", int(v)) for k, v in ev.grade.value_counts().items()]
    rows += [
        ("sources_total", "sources", len(src)),
        ("draws_canonical", "draws per scenario in the canonical grid", len(B.SEEDS) * B.N_PER_SEED),
        ("tests_total", "test functions", tests),
        ("decisions_total", "registered decisions", dec),
        ("deviations_total", "registered deviations", dev),
    ]
    return [
        dict(
            key=k,
            quantity=q,
            scenario_state="model build",
            date=COUNT_DATE,
            unit="count",
            p50=v,
            n_draws="",
            run_id=f"checkout {head}",
            source_column="a17_methods.py facts()",
        )
        for k, q, v in rows
    ], head


def box(a, x, y, w, h, title, body, edge, fill=None):
    """Draw one rounded schematic box with a bold title and body text."""
    a.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.006,rounding_size=0.012", lw=1.8, ec=edge, fc=fill or C.CREAM, zorder=2))
    a.text(x + 0.012, y + h - 0.028, title, ha="left", va="top", fontsize=12.5, fontweight="bold", color=edge, zorder=3)
    a.text(x + 0.012, y + h - 0.085, body, ha="left", va="top", fontsize=10, color=C.GRAPHITE, zorder=3, linespacing=1.3)


def arrow(a, p, q, color=C.INK, ls="-", rad=0.0):
    """Draw one schematic arrow from p to q."""
    a.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=16, lw=1.8, color=color, ls=ls, zorder=1, connectionstyle=f"arc3,rad={rad}"))


def main(out: Path, article: str = "", facts_csv: str = ""):
    """Render A17 and write numbers_methods.csv to `out`. article "ndaa": no retaliation row (D-RS-NORETAL-01); facts_csv: the
    model-scale counts from an earlier A17_data.csv (x, p50) in place of recounting this checkout."""
    if facts_csv:  # the counts as published (no recount of this checkout)
        P_ = pd.read_csv(facts_csv)
        head = f"pinned from {Path(facts_csv).name}"
        nums = [dict(key=r.x, quantity=r.x_label, scenario_state="model build", date=COUNT_DATE, unit="count", p50=int(r.p50), n_draws="",
                     run_id=head, source_column="a17_methods.py --facts") for r in P_.itertuples()]
    else:
        nums, head = facts()
    F = {n["key"]: n["p50"] for n in nums}
    title = "How the model works: tools make wafers, wafers make chips, chips become compute"
    sub = (
        f"{F['param_rows_ranged']:,} of {F['param_rows_total']:,} inputs carry a range; each scenario runs 10,000 times.\n"
        + ("Red: China's supply chain; black: US policies; blue: the US." if article == "ndaa" else "Red: China's supply chain; black: US policies; blue: the West.")
    )
    fig, (a,) = frame(title, sub, "ChinaTalk compute model; code and parameter tables in caption", left=0.075, right=0.965, top=0.72, title_max=80)
    a.set_xlim(-0.006, 1.006)
    a.set_ylim(0, 1)
    a.axis("off")
    R, K, B = C.RED, C.INK, C.BLUE
    y0, h, w = 0.40, 0.26, 0.205
    xs = [0.0, 0.265, 0.53, 0.795]
    box(a, xs[0], y0, w, h, "1. Tools", "Lithography, etch, deposition\nand other tool groups; the\nWestern fleet fades without\nservicing and spare parts", R)
    box(a, xs[1], y0, w, h, "2. Wafers", "Advanced-node wafer starts\nfrom the tools that still run", R)
    box(a, xs[2], y0, w, h, "3. AI chips", "Logic dies per wafer, HBM\nmemory and packaging;\nwhichever binds first sets\noutput", R)
    box(
        a,
        xs[3],
        y0,
        w,
        h,
        "4. China's compute",
        "Installed AI compute in\nH100-equivalents, by quarter\nto end-2030; plus chips\nimported, smuggled or rented",
        R,
    )
    for i in range(3):
        arrow(a, (xs[i] + w + 0.006, y0 + h / 2), (xs[i + 1] - 0.006, y0 + h / 2), R)
    py, ph = 0.76, 0.20
    box(a, 0.0, py, 0.335, ph, "Sec. 10323 (MATCH)", "Allied tools, parts and servicing\nto covered Chinese fabs", K)
    box(a, 0.36, py, 0.30, ph, "Sec. 10321 (AI OVERWATCH)", "Chip licences and denials;\nremote access (1758A(e))", K)
    box(a, 0.685, py, 0.315, ph, "Secs. 10301-06, 10322", "Chip security (location checks),\npenalties: smuggling", K)
    arrow(a, (0.10, py - 0.005), (0.10, y0 + h + 0.008), K)
    arrow(a, (0.64, py - 0.005), (xs[3] + 0.03, y0 + h + 0.008), K)
    arrow(a, (0.84, py - 0.005), (0.86, y0 + h + 0.008), K)
    by, bh = 0.02, 0.25
    if article == "ndaa":  # D-RS-NORETAL-01: no retaliation; the US path is the comparison only (the package does not act on it)
        box(a, 0.70, by, 0.30, bh, "US compute", "Installed AI compute in\nH100-equivalents; compared with\nChina's on the same axis", B)
    else:
        # China's response acts on Western systems, which set US and allied compute (no arrow from China's compute)
        box(
            a, 0.0, by, 0.30, bh, "China's response", "In reply to US controls:\nmineral and magnet export\ncontrols (the truce packages)", R
        )  # China's controls in red
        box(a, 0.35, by, 0.30, bh, "Western systems", "Industry's inputs and value\nadded, by industry and economy\n(US$); fabs and data centres", B)
        box(a, 0.70, by, 0.30, bh, "US and allied compute", "Installed AI compute in\nH100-equivalents; compared with\nChina's on the same axis", B)
        arrow(a, (0.30 + 0.006, by + bh / 2), (0.35 - 0.006, by + bh / 2), B)
        arrow(a, (0.65 + 0.006, by + bh / 2), (0.70 - 0.006, by + bh / 2), B)
    a.text(
        0.5,
        by + bh + 0.045,
        f"Model size: {F['param_rows_total']:,} parameter rows ({F['param_rows_ranged']:,} with ranges), "
        f"{F['evidence_claims_total']:,} evidence claims, {F['tests_total']:,} tests",
        ha="center",
        va="center",
        fontsize=10,
        color=C.GRAPHITE,
        zorder=3,
        bbox=dict(fc=C.CREAM, ec="none", pad=2),
    )
    finish(fig, [a], out / "figures", "A17")
    pd.DataFrame(nums).to_csv(out / "numbers_methods.csv", index=False)
    pd.DataFrame(
        [
            dict(
                figure="A17",
                panel="",
                series="model-scale fact",
                x=n["key"],
                x_label=n["quantity"],
                unit="count",
                p50=n["p50"],
                plotted=n["key"] in ("param_rows_total", "param_rows_ranged", "evidence_claims_total", "tests_total"),
                status="ok",
                source=f"{n['run_id']} facts()",
            )
            for n in nums
        ]
    ).to_csv(out / "figures" / "A17_data.csv", index=False)
    print({k: F[k] for k in ("param_rows_total", "param_rows_ranged", "evidence_claims_total", "tests_total", "decisions_total")}, head)


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--article", default="")
    ap.add_argument("--facts", default="")
    a_ = ap.parse_args()
    main(Path(a_.out), a_.article, a_.facts)
