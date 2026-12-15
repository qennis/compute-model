"""A22: concessions timeline, 2025. Each Chinese control paired with the US concession that followed, with
the days between them. Sourced only; no model data.

Every event points at a capture in ~/match_data/captures_2026-12-09_artfig/ (manifest.csv: url, file, sha256, http, retrieved);
the script checks each file's sha256 against the manifest and that the captured text holds the phrase the event relies on.
Days elapsed are computed here (calendar days, by our count).

usage: python validation/restructure/artfig/src/a22_concessions.py OUT_DIR"""

from __future__ import annotations

import csv
import hashlib
import sys
from datetime import date
from pathlib import Path

LANE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(LANE / "src"), str(LANE.parents[2])]
from artstyle import C, finish, frame, write  # noqa: E402

from pipeline.paths import data_dir  # noqa: E402

CAP = data_dir() / "captures_2026-12-09_artfig"

# (id, side, date, label, capture html/pdf, capture text, phrase in text, kind)
EVENTS = [
    (
        "C1",
        "China",
        date(2025, 4, 4),
        "MOFCOM/GAC 2025 No. 18: licences for\nseven rare earths and their magnets",
        "a22_mofcom_2025_18_tid.pdf",
        "a22_mofcom_2025_18_tid.txt",
        "含镝的钕铁硼永磁材料",
        "primary (MOFCOM text as reproduced by HK TID circular)",
    ),
    (
        "U1a",
        "US",
        date(2025, 7, 2),
        "BIS rescinds the EDA\nlicence letters (Synopsys)",
        "a22_synopsys_2025-07-02.html",
        "a22_synopsys_2025-07-02.txt",
        "have now been rescinded",
        "primary (company statement)",
    ),
    (
        "U1b",
        "US",
        date(2025, 7, 14),
        "H20 licences to be granted\n(Nvidia)",
        "a22_nvidia_h20_2025-07-14.html",
        "a22_nvidia_h20_2025-07-14.txt",
        "assured NVIDIA that licenses will be granted",
        "primary (company statement)",
    ),
    (
        "U1c",
        "US",
        date(2025, 7, 15),
        "Lutnick on CNBC: chip sales part\nof the magnets agreement",
        "a22_lutnick_investinglive_2025-07-15.html",
        "a22_lutnick_investinglive_2025-07-15.txt",
        "China chip sales were part of rare earth magnets agreement",
        "secondary (paraphrase of the CNBC interview; no verbatim transcript captured)",
    ),
    (
        "C2",
        "China",
        date(2025, 10, 9),
        "MOFCOM 2025 No. 61 and the\nOctober rare-earth package",
        "a22_mofcom_2025_61.html",
        "a22_mofcom_2025_61.txt",
        "0.1%及以上",
        "primary (MOFCOM)",
    ),
    (
        "U2a",
        "US",
        date(2025, 11, 1),
        "White House fact sheet (Busan):\ntariff cuts; Affiliates rule paused",
        "a22_whitehouse_factsheet_2025-11-01.html",
        "a22_whitehouse_factsheet_2025-11-01.txt",
        "suspend for one year, starting on November 10, 2025",
        "primary (White House)",
    ),
    (
        "U2b",
        "US",
        date(2025, 11, 12),
        "BIS rule: Affiliates rule\nstayed one year (90 FR 50857)",
        "a22_fr_2025-19846.html",
        "a22_fr_2025-19846.txt",
        "One Year Suspension of Expansion of End-User Controls",
        "primary (Federal Register)",
    ),
]
PAIRS = {"U1a": "C1", "U1b": "C1", "U1c": "C1", "U2a": "C2", "U2b": "C2"}


def main(out: Path):
    """Check every capture, render the A22 timeline and write its data file to `out`."""
    with open(CAP / "manifest.csv", newline="") as f:
        man = {r["file"]: r for r in csv.DictReader(f)}
    rows = []
    byid = {e[0]: e for e in EVENTS}
    for eid, side, d, lab, fil, txt, phrase, kind in EVENTS:
        m = man[fil]
        assert hashlib.sha256((CAP / fil).read_bytes()).hexdigest() == m["sha256"], fil
        assert phrase in (CAP / txt).read_text(errors="ignore"), (eid, phrase)
        days = (d - byid[PAIRS[eid]][2]).days if eid in PAIRS else ""
        rows.append(
            dict(
                figure="A22",
                panel=side,
                series=eid,
                x=d.isoformat(),
                x_label=lab.replace("\n", " "),
                unit="days after the control",
                p50=days,
                n_draws="",
                plotted="event",
                status=kind,
                source=f"{m['url']} | capture {fil} sha256 {m['sha256']} retrieved {m['retrieved']}",
            )
        )
    fig, axes = frame(
        "Each Chinese control drew US concessions within about 100 days",
        "Chinese export controls (red, top) and the US concessions that followed (blue, below), 2025;\n"
        "days elapsed by our count. Sourced events only; no model data.",
        "MOFCOM; White House; Federal Register; Synopsys; Nvidia; CNBC via investingLive (secondary)",
        left=0.075,
        right=0.97,
    )
    a = axes[0]
    t0 = date(2025, 3, 1).toordinal()
    X = lambda d: d.toordinal() - t0  # noqa: E731
    a.axhline(0, color=C.MUTED, lw=1)
    off = {"C1": 0, "C2": 0, "U1a": -3.3, "U1b": -2.15, "U1c": -1, "U2a": -2.15, "U2b": -1}
    for eid, side, d, lab, *_ in EVENTS:
        x = X(d)
        if side == "China":
            a.plot([x], [0], "o", color=C.RED, ms=11, zorder=4)  # China's controls in red
            a.text(x, 0.45, f"{d:%-d %b %Y}\n{lab}", ha="center", va="bottom", fontsize=10.5, color=C.RED, fontweight="bold")
        else:
            y = off[eid]
            n = (d - byid[PAIRS[eid]][2]).days
            a.plot([x, x], [0, y + 0.42], color=C.MUTED, lw=0.8, zorder=1)
            a.plot([x], [0], "o", color=C.BLUE, ms=7, zorder=4)
            sec = "U1c" == eid
            a.text(
                x + 2,
                y,
                f"{d:%-d %b}: +{n} days\n{lab}",
                ha="left",
                va="center",
                fontsize=10,
                color=C.GRAPHITE if sec else C.INK,
                style="italic" if sec else "normal",
            )  # secondary rows in graphite italic
    a.set_ylim(-4.0, 2.2)
    a.set_xlim(0, X(date(2026, 1, 31)))
    ticks = [date(2025, m, 1) for m in range(3, 13)] + [date(2026, 1, 1)]
    a.set_xticks([X(t) for t in ticks])
    a.set_xticklabels([f"{t:%b}" + ("\n2025" if t.month == 3 else "\n2026" if t.year == 2026 else "") for t in ticks])
    a.set_yticks([])
    a.set_xlabel("Date")
    a.grid(False)
    for s in ("left", "right", "top"):
        a.spines[s].set_visible(False)
    finish(fig, axes, out / "figures", "A22")
    write(rows, out / "figures" / "A22_data.csv")
    print([(r["series"], r["p50"]) for r in rows])


if __name__ == "__main__":
    main(Path(sys.argv[1]))
