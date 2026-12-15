"""A24: licence approvals for blacklisted firms' suppliers vs the model's assumed denial shares. Two different
metrics side by side, labelled "not comparable as plotted".

Left (hollow, sourced): BIS licensing data for 9 Nov 2020 - 20 Apr 2021 as released by the House Foreign Affairs Committee on
21 Oct 2021, read from captures in ~/match_data/captures_2026-12-09_artfig/ (sha256 checked against manifest.csv):
    Huawei suppliers: 113 licences approved of 169 applications (2 denied, 48 returned without action), Foley Hoag via JD Supra;
        reported as "approximately 69%" / "69%" (Foley Hoag; Reuters); 113/169 = 67% by our count. Both shown.
    SMIC suppliers: "more than 91%" (Foley Hoag) / "more than 9 out of 10" (Reuters) approved; no application count captured.
Right (model inputs, read from the current parameter tables, not the brief):
    params/scenario.csv scenario.cut_effectiveness.{tool,part,service}; library/params/a1_policies.csv ndaa10323.service_denial.
    Servicing denied = ndaa10323.service_denial alone (the model applies the case-by-case denial share as the bite).
    Covered facilities: prohibited, no licence route (Sec. 10323), shown as a text row.

usage: python validation/restructure/artfig/src/a24_approvals.py OUT_DIR"""

from __future__ import annotations

import csv
import hashlib
import sys
from pathlib import Path

LANE = Path(__file__).resolve().parents[1]
REPO = LANE.parents[2]
sys.path[:0] = [str(LANE / "src"), str(REPO)]
from artstyle import C, finish, frame, nolabel, whisker, write  # noqa: E402

from pipeline.paths import data_dir  # noqa: E402

CAP = data_dir() / "captures_2026-12-09_artfig"
SRC = [
    (
        "a24_jdsupra_foleyhoag.html",
        "a24_jdsupra_foleyhoag.txt",
        [
            "BIS approved 113 export licenses involving Huawei out of 169 applications received",
            "approximately 69%",
            "more than 91%",
            "Only 2 of 169 Huawei-related applications were denied outright with another 48 returned without action",
        ],
    ),
    (
        "a24_reuters_yahoo_2021-10.html",
        "a24_reuters_yahoo_2021-10.txt",
        ["more than 9 out of 10 license applications were granted to SMIC suppliers", "69% of requests to ship to Huawei"],
    ),
]


def param(path, name):
    """(central, low, high) of parameter `name` in the CSV at `path`."""
    with open(REPO / path, newline="") as f:
        for r in csv.DictReader(f):
            if r["param"] == name:
                return float(r["value_central"]), float(r["value_low"]), float(r["value_high"])
    raise KeyError(name)


def main(out: Path):
    """Check the captures, render A24 and write its data file to `out`."""
    with open(CAP / "manifest.csv", newline="") as f:
        man = {r["file"]: r for r in csv.DictReader(f)}
    for fil, txt, phrases in SRC:
        assert hashlib.sha256((CAP / fil).read_bytes()).hexdigest() == man[fil]["sha256"], fil
        t = (CAP / txt).read_text(errors="ignore")
        for p in phrases:
            assert p in t, (fil, p)
    tool = param("params/scenario.csv", "scenario.cut_effectiveness.tool")
    part = param("params/scenario.csv", "scenario.cut_effectiveness.part")
    den = param("library/params/a1_policies.csv", "ndaa10323.service_denial")
    hw = 113 / 169
    left = [
        ("Huawei's suppliers", hw, "113 of 169 applications approved (67%, by our count);\nreported as 69%. 2 denied, 48 returned"),
        ("SMIC's suppliers", 0.91, "more than 91% of applications approved\n(no application count released)"),
    ]
    right = [
        ("Tools", tool, f"cut binds: {tool[0]:.1f} (assumed range {tool[1]:.1f}-{tool[2]:.0f})"),
        ("Spare parts", part, f"cut binds: {part[0]:.1f} (assumed range {part[1]:.1f}-{part[2]:.0f})"),
        # under Sec. 10323 servicing is US-controlled, so the bite is the case-by-case denial share itself
        # (model/china.py: with service:US the row is the bite; cut_effectiveness.service is not applied)
        ("Servicing", den, f"case-by-case denial share {den[0]:.1f}\n(assumed range {den[1]:.1f}-{den[2]:.0f})"),
    ]
    # like with like on one shared axis. The model's inputs are shown as the approval rate they imply,
    # 1 - (share of the cut that binds); the sourced rates are approval rates. Model bars light so the whiskers show.
    fig, axes = frame(
        "Past licence approval rates vs the approval rates the model implies",
        "Grey: share of licence applications approved for suppliers to Entity-Listed firms, Nov 2020-Apr 2021.\n"
        "Blue: the model's implied approval rate under Sec. 10323, 1 minus the assumed share of each cut that binds.",
        "BIS licensing data via the House Foreign Affairs Committee (Foley Hoag; Reuters); ChinaTalk compute model inputs",
        left=0.29,
        right=0.68,
    )
    a = axes[0]
    rows = []
    LB = "#8FA0E0"
    items = [(lab, (v,), note, "sourced") for lab, v, note in left]
    for lab, v, note in right:
        imp = (1 - v[0],) if len(v) == 1 else (1 - v[0], 1 - v[2], 1 - v[1])
        items.append((f"Model: {lab.lower()}", imp, note.replace("cut binds", "share of cut that binds"), "model input"))
    items.append(("Model: covered facilities", (0.0,), "prohibited outright (no licence route)", "model input"))
    n = len(items)
    for i, (lab, v, note, kind) in enumerate(items):
        y = n - 1 - i
        if kind == "sourced":
            a.barh(y, v[0], height=0.55, facecolor="#D8D0C4", edgecolor=C.GRAPHITE, lw=1.2, zorder=3)
        else:
            a.barh(y, v[0], height=0.55, color=LB, zorder=3)
            if len(v) == 3:
                whisker(a, y, v[1], v[2], C.INK, lw=1.4, cap=0.14, zorder=4)
        a.text(v[0] + 0.012, y + (0.30 if len(v) == 3 else 0), f"{v[0]:.0%}", va="center", fontsize=11, fontweight="bold", color=C.INK, zorder=5)
        a.text(1.03, y, note, va="center", fontsize=9.5, linespacing=1.2, color=C.GRAPHITE, transform=a.transData, clip_on=False)
        rows.append(
            dict(
                figure="A24",
                panel="approval rate, one axis",
                series=lab,
                x=lab,
                x_label=note.replace("\n", " "),
                unit="share of applications approved" if kind == "sourced" else "implied approval rate = 1 - share of the cut that binds",
                p05=v[1] if len(v) == 3 else "",
                p50=v[0],
                p95=v[2] if len(v) == 3 else "",
                plotted="bar (sourced)" if kind == "sourced" else "bar = central; whisker = assumed range",
                status=kind,
                source="; ".join(f"{man[f]['url']} sha256 {man[f]['sha256']}" for f, _, _ in SRC)
                if kind == "sourced"
                else "params/scenario.csv; library/params/a1_policies.csv",
            )
        )
    a.set_yticks(range(n), [it[0] for it in items][::-1], fontsize=11)
    nolabel(a, "y")
    a.set_xlim(0, 1.0)
    a.set_ylim(-0.6, n - 0.4)
    a.set_xlabel("Share of applications approved (sourced) or implied approval rate (model), %")
    a.xaxis.set_major_formatter(__import__("matplotlib").ticker.PercentFormatter(1.0, decimals=0))
    a.grid(axis="y", visible=False)
    finish(fig, axes, out / "figures", "A24")
    write(rows, out / "figures" / "A24_data.csv")
    print(tool, part, den)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
