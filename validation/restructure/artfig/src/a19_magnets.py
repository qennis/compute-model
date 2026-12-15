"""A19: the 2025 magnet episode. China's monthly exports of rare-earth permanent magnets (GACC 8-digit
85051110, the rare-earth line of HS 8505.11), January 2024 to December 2025, to the world and to the US. Sourced only; no model data.

Data: GACC statistics portal, 8-digit code x partner x month, exports, the raw files as downloaded by hand (unedited):
    raw/trade/gacc/gacc_export_C_2024.csv, raw/trade/gacc/gacc_export_C_2025.csv   (MATCH repo raw/, registered with sha256 in
    raw/manifests/trade.csv, retrieved 8 Oct 2026); the script checks each file's sha256 against that manifest before reading.
    The live portal (stats.customs.gov.cn) answers a scripted request with HTTP 412 and a JavaScript challenge (probe 9 Dec 2026),
    so the files were not re-pulled. Oct-Dec 2025 are cross-checked against the later narrow pull
    raw/trade_v2/gacc/gacc_Q37_exp_narrow_items34-36_2025_10-12.csv (manifest raw/manifests/trade_v2.csv, 26 Oct 2026).
World = the sum over every partner row in the file (the portal has no world row in this query). Quantity unit: kg -> tonnes.
Every percent change is computed here and labelled "by our count".

usage: python validation/restructure/artfig/src/a19_magnets.py OUT_DIR"""

from __future__ import annotations

import csv
import hashlib
import sys
from pathlib import Path

import numpy as np
import pandas as pd

LANE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(LANE / "src"), str(LANE.parents[2])]
from artstyle import C, finish, frame, write  # noqa: E402

from pipeline.paths import main_repo  # noqa: E402

MATCH = main_repo()
FILES = ["raw/trade/gacc/gacc_export_C_2024.csv", "raw/trade/gacc/gacc_export_C_2025.csv"]
CHECK = "raw/trade_v2/gacc/gacc_Q37_exp_narrow_items34-36_2025_10-12.csv"
CODE = "85051110"
US = "美国"


def manifest_sha():
    """path -> sha256 from the trade manifests."""
    out = {}
    for m in ("raw/manifests/trade.csv", "raw/manifests/trade_v2.csv"):
        with open(MATCH / m, newline="") as f:
            for r in csv.DictReader(f):
                out[r["path"]] = r["sha256"]
    return out


def read(rel, sha):
    """Read one GACC file after checking its sha256 against the manifest; returns the frame and the hash."""
    p = MATCH / rel
    h = hashlib.sha256(p.read_bytes()).hexdigest()
    assert h == sha[rel], (rel, h)
    for enc in ("utf-8-sig", "gb18030"):
        try:
            d = pd.read_csv(p, encoding=enc, dtype=str)
            break
        except UnicodeDecodeError:
            continue
    d = d[d["商品编码"] == CODE].copy()
    assert set(d["第一计量单位"]) == {"千克"}, set(d["第一计量单位"])
    d["t"] = d["第一数量"].str.replace(",", "").astype(float) / 1000
    d["usd"] = d["美元"].str.replace(",", "").astype(float)
    return d, h


def main(out: Path):
    """Render A19 from the GACC files and write its data file to `out`."""
    sha = manifest_sha()
    parts, hashes = [], {}
    for rel in FILES:
        d, hashes[rel] = read(rel, sha)
        parts.append(d)
    d = pd.concat(parts)
    world = d.groupby("数据年月").t.sum()
    us = d[d["贸易伙伴名称"] == US].groupby("数据年月").t.sum().reindex(world.index, fill_value=0)
    months = [f"{y}{m:02d}" for y in (2024, 2025) for m in range(1, 13)]
    assert list(world.index) == months, list(world.index)
    q, hashes[CHECK] = read(CHECK, sha)
    qw = q.groupby("数据年月").t.sum()
    chk = {m: (world[m], qw.get(m, np.nan)) for m in ("202510", "202511", "202512")}
    for m, (a, b) in chk.items():
        assert abs(a - b) / a < 0.02, ("Oct-Dec 2025 differ between the two pulls", m, a, b)
    # by our count
    aj = [f"2025{m:02d}" for m in (4, 5, 6)]
    aj0 = [f"2024{m:02d}" for m in (4, 5, 6)]
    yoy_world_aj = world[aj].sum() / world[aj0].sum() - 1
    yoy_us_may = us["202505"] / us["202405"] - 1
    yoy_world_jul = world["202507"] / world["202407"] - 1
    x = np.arange(24)
    fig, axes = frame(
        "China's magnet exports collapsed after its April 2025 licensing rule",
        f"Monthly exports of rare-earth permanent magnets (customs code {CODE}); customs data, not model output.",
        "China General Administration of Customs (GACC), monthly exports by destination, raw pull of 8 Oct 2026",
        right=0.92,
    )
    a = axes[0]
    # each point is a calendar-month total, drawn at mid-month (ticks stay at month starts)
    a.plot(x + 0.5, world.values, color=C.BLUE, lw=2.2, zorder=3)
    a.plot(x + 0.5, us.values, color=C.GRAPHITE, lw=2.2, zorder=3)
    a.text(23.8, world.values[-1], "World", color=C.BLUE, va="center", fontsize=12, fontweight="bold")
    a.text(23.8, us.values[-1], "US", color=C.GRAPHITE, va="center", fontsize=12, fontweight="bold")
    # log y so the US series reads
    lo_y = 10 ** np.floor(np.log10(max(min(us[us > 0].min(), world.min()), 1)))
    ymax = world.max() * 3
    ev = [
        (15 + 3 / 30, "4 Apr 2025: licensing control on\nseven rare earths (MOFCOM/GAC\n2025 No. 18)", 0.99, "right"),
        (16 + 20 / 31, "May 2025: Ford idles its\nChicago Explorer plant\nfor a week", 0.99, "left"),
    ]
    for xv, lab, yf, ha in ev:
        a.axvline(xv, color=C.MUTED, lw=1, ls="--", zorder=1)
        a.text(
            xv + (0.25 if ha == "left" else -0.25),
            yf,
            lab,
            ha=ha,
            fontsize=10,
            color=C.GRAPHITE,
            va="top",
            zorder=5,
            transform=a.get_xaxis_transform(),
            bbox=dict(facecolor=fig.get_facecolor(), edgecolor="none", pad=1.5),
        )
    a.set_yscale("log")
    a.set_ylim(lo_y, ymax)
    a.set_ylabel("Tonnes per month (log scale)")
    a.set_xlabel("Month")
    a.set_xlim(-0.3, 23.7)
    a.set_xticks([0, 3, 6, 9, 12, 15, 18, 21])
    a.set_xticklabels(["Jan\n2024", "Apr", "Jul", "Oct", "Jan\n2025", "Apr", "Jul", "Oct"])
    a.yaxis.set_major_locator(__import__("matplotlib").ticker.LogLocator(base=10, subs=(1.0,)))
    a.yaxis.set_minor_formatter(__import__("matplotlib").ticker.NullFormatter())
    a.yaxis.set_major_formatter(__import__("matplotlib").ticker.FuncFormatter(lambda v, _: f"{v:,.0f}"))
    a.grid(axis="x", visible=False)
    a.grid(axis="y", color=C.MUTED, alpha=0.3, lw=0.6)
    finish(fig, axes, out / "figures", "A19")
    rows = []
    for i, m in enumerate(months):
        for ser, s in (("world", world), ("US", us)):
            rows.append(
                dict(
                    figure="A19",
                    panel="monthly exports",
                    series=ser,
                    x=m,
                    x_label=m,
                    unit="tonnes",
                    p50=s[m],
                    n_draws="",
                    plotted="value (customs data, no draws)",
                    status="ok",
                    source=f"GACC {CODE}; files {', '.join(FILES)} (sha256 checked against raw/manifests/trade.csv)",
                )
            )
    write(rows, out / "figures" / "A19_data.csv")
    nums = [
        dict(
            key="magnets_world_aprjun2025_yoy",
            quantity="China rare-earth magnet exports to the world, Apr-Jun 2025 vs Apr-Jun 2024 (tonnes; by our count)",
            value=yoy_world_aj,
        ),
        dict(key="magnets_us_may2025_yoy", quantity="China rare-earth magnet exports to the US, May 2025 vs May 2024 (tonnes; by our count)", value=yoy_us_may),
        dict(key="magnets_world_jul2025_yoy", quantity="to the world, July 2025 vs July 2024 (by our count)", value=yoy_world_jul),
    ]
    for n in nums:
        n.update(
            scenario_state="customs data (not model)",
            date="2025",
            unit="change",
            p50=n.pop("value"),
            n_draws="",
            run_id="GACC raw " + "; ".join(f"{k} sha256 {v}" for k, v in hashes.items() if k in FILES),
            source_column=f"GACC {CODE} exports, quantity (kg)",
        )
    pd.DataFrame(nums).to_csv(out / "numbers_A19.csv", index=False)
    print({n["key"]: round(n["p50"], 3) for n in nums}, "Oct-Dec check:", {m: (round(a), round(b)) for m, (a, b) in chk.items()})


if __name__ == "__main__":
    main(Path(sys.argv[1]))
