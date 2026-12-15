"""A20: the two suspended Chinese packages, as a table graphic. Sourced only; no model data.

Every cell is read from the retaliation repo's evidence table at b115381
(~/match_data/retal_v2_wt_z10f_lfp237/evidence/tables/evidence.csv); the script looks up each cited evidence_id, asserts that
the quoted text contains the phrase the cell relies on, and writes the rows (id, grade, status, url, quote) to A20_data.csv.
World share: only where a primary source is in that evidence (USGS MCS 2026 gallium, 99%); otherwise "no primary source in hand".

usage: python validation/restructure/artfig/src/a20_packages.py OUT_DIR"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

LANE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(LANE / "src"), str(LANE.parents[2])]
from artstyle import C, finish, frame  # noqa: E402

from pipeline.paths import data_dir  # noqa: E402

EV = data_dir() / "retal_v2_wt_z10f_lfp237/evidence/tables/evidence.csv"
EV_COMMIT = "b115381"

# (evidence_id, phrase that must appear in quote or quote_en, what the cell uses it for)
CITES = [
    ("N1-025", "2027年1月10日", "Oct 2025 package suspended to 10 Jan 2027 (MOFCOM/GAC 2026 No. 58), so it returns 11 Jan 2027"),
    ("RSC-003", "2026年11月10日", "first suspension (MOFCOM/GAC 2025 No. 70) of 2025 Nos. 55-58, 61, 62"),
    ("P2a-003", "0.1%", "No. 61: 0.1% de minimis value rule on rare-earth content"),
    ("P2a-004", "Parts, components, and modules", "No. 61: parts, components and modules containing the listed rare-earth materials"),
    ("RV2IN-C0S2-114", "", "No. 61 1(c): re-export by foreign operators of PRC-origin items (reach to foreign-made goods)"),
    ("P2a-001", "14 nm", "No. 61 Art. 4: case-by-case review for chip (14 nm logic / 256-layer memory) end uses"),
    ("P2a-002", "military", "No. 61 Art. 2: foreign military users not licensed in principle"),
    ("RV2IN-C0S2-112", "", "No. 57: five medium and heavy rare earths (Ho, Er, Tm, Eu, Yb)"),
    ("RT1-017", "人造金刚石微粉", "No. 55: superhard materials (synthetic diamond micropowder)"),
    ("RT1-019", "稀土生产加工设备", "No. 56: rare-earth production equipment and raw materials"),
    ("RT1-012", "磁材制造", "No. 62: rare-earth technologies (mining to magnet making), incl. IP licensing"),
    ("RV2PG-S2-O019-v1", "300 Wh/kg", "No. 58: lithium-ion batteries >= 300 Wh/kg and artificial graphite anode"),
    ("RT9-061", "原则上不予许可镓、锗、锑、超硬材料", "2024 No. 46 item 2: Ga, Ge, Sb, superhard exports to the US not licensed in principle"),
    ("RV2D425C-MOFCOM59-suspension", "27 Jan 2027", "item 2 of 2024 No. 46 suspended to 27 Jan 2027 (2026 No. 59), so it returns 28 Jan 2027"),
    ("N1-021", "paragraph 2", "only item 2 of 2024 No. 46 was ever suspended (2025 No. 72); item 1 (US military end users) stayed"),
    ("HW-038", "99%", "USGS MCS 2026: China 99% of world primary low-purity gallium"),
]

ROWS = [
    (
        "October 2025 package\n(MOFCOM/GAC 2025 Nos.\n55-58, MOFCOM Nos. 61, 62)",
        "Rare earths and magnets, incl. parts containing them,\nwith a 0.1% de minimis rule reaching foreign-made goods;\n"
        "five more rare earths; superhard materials; rare-earth\nequipment and technology (incl. IP); high-energy lithium\n"
        "batteries and graphite anodes. Licence review for\nadvanced-chip end uses.",
        "Licence",
        "11 Jan 2027\n(suspended to\n10 Jan; 2026\nNo. 58)",
    ),
    (
        "US-only ban\n(MOFCOM 2024 No. 46,\nitem 2)",
        "Gallium, germanium, antimony and superhard\nmaterials to the US. (Graphite to the US:\nstricter end-use review.)",
        "Ban (not\nlicensed in\nprinciple)",
        "28 Jan 2027\n(suspended to\n27 Jan; 2026\nNo. 59)",
    ),
]
# no "China's world share" column: only gallium had a primary source (its 99% is in the caption)
HEAD = ["Package", "What is covered", "Licence or ban", "Returns"]
XS = [0.0, 0.25, 0.69, 0.85]


def main(out: Path):
    """Check every cited evidence row, render the A20 table graphic and write A20_data.csv to `out`."""
    with open(EV, newline="") as f:
        ev = {r["evidence_id"]: r for r in csv.DictReader(f)}
    data = []
    for eid, phrase, use in CITES:
        r = ev[eid]
        if phrase:
            assert phrase in (r["quote"] + " " + r["quote_en"]), (eid, phrase)
        data.append(
            dict(
                figure="A20",
                evidence_id=eid,
                grade=r["grade"],
                verification_status=r["verification_status"],
                source_title=r["source_title"],
                url=r["url"],
                quote=r["quote"],
                quote_en=r["quote_en"],
                used_for=use,
                evidence_table=f"retal_v2 evidence/tables/evidence.csv @ {EV_COMMIT}",
            )
        )
    fig, axes = frame(
        "The two suspended packages and when they return",
        "China's export controls suspended under the 2025 truce, as written (sourced; no model data).",
        "MOFCOM and MOFCOM/GAC announcements",
        left=0.075,
        right=0.97,
    )
    a = axes[0]
    a.set_xlim(0, 1)
    a.set_ylim(0, 1)
    a.axis("off")
    for x, h in zip(XS, HEAD):
        a.text(x, 0.99, h, fontsize=13, fontweight="bold", color=C.INK, va="top")
    a.plot([0, 1], [0.88, 0.88], color=C.INK, lw=1)
    ytop = [0.84, 0.34]
    for (cells), y in zip(ROWS, ytop):
        for x, t in zip(XS, cells):
            a.text(x, y, t, fontsize=12, color=C.GRAPHITE if x else C.INK, va="top", linespacing=1.35, fontweight="bold" if x == 0 else "normal")
    a.plot([0, 1], [0.40, 0.40], color=C.MUTED, lw=0.8)
    finish(fig, axes, out / "figures", "A20")
    with open(out / "figures" / "A20_data.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(data[0]))
        w.writeheader()
        w.writerows(data)
    print(len(data), "evidence rows checked")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
