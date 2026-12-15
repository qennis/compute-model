"""A3: the FY27 NDAA clock, the truce cliffs and the model's cut start. No model output except the cut-start rows.

Inputs (read, never edited):
  ~/match_data/ndaa_fy27_capture/SECTIONS.csv and BLIND_READ.csv: the captured House Rules Committee text (H.R. 11244, capture
      C-5395c35429c10b01, sha256 a540dbf4...; checked here against manifest.csv). Every statutory day count and page is read from a
      SECTIONS row and its quote is asserted to contain the count.
  library/params/a1_policies.csv ndaa10323.enact_q: the pre-registered enactment state (judgement, grade D): central 22 Dec 2026,
      range 15 Dec 2026 - 31 Jan 2027 (91.3125 days a quarter from 1 Jan 2027).
  params/scenario.csv scenario.cut_start_q (central) and the final run's per-draw export (artgrid.RUN, array cut, seeds 1-5 x 2,000;
      the start after CUTSTART's statutory floor, enactment + 150 days): the quarter every FY27 NDAA lever starts, its share of draws.
  Truce dates, from captured evidence (retal_v2 repo b115381, evidence/tables/evidence.csv; MATCH evidence RT1-052 agrees):
      N1-025 (MOFCOM/GAC 2026 No. 58: Anns. 2025 Nos. 55-58, 61, 62 suspended to 10 Jan 2027; grade A)
      RV2D425C-MOFCOM59-suspension (MOFCOM 2026 No. 59: Ann. 2024 No. 46 item 2 suspended 28 Nov 2026 - 27 Jan 2027; grade A, verified)
Note (BLIND_READ 1758A rows 19, 35, 46): Sec. 10321 / ECRA 1758A has no 18-month expiry and no sunset; month 18
is when Commerce may change the chip thresholds, with at least 30 days' notice.

usage: python validation/restructure/artfig/src/a3_timeline.py OUT_DIR"""

from __future__ import annotations

import csv
import datetime as dt
import hashlib
import sys
from pathlib import Path

import numpy as np

LANE = Path(__file__).resolve().parents[1]
REPO = LANE.parents[2]
sys.path[:0] = [str(LANE / "src"), str(REPO), str(REPO / "grid")]
from artstyle import C, finish, frame, nolabel, range_bar  # noqa: E402
import matplotlib.dates as mdates  # noqa: E402
from pipeline.paths import data_dir  # noqa: E402

CAP = data_dir() / "ndaa_fy27_capture"
RV2_EV = data_dir() / "retal_v2_wt_z10f_lfp237/evidence/tables/evidence.csv"
PDF_SHA = "a540dbf42388d6ed03cf9031f8af3168cb626ac1522b4209c9e2f1f9af2d22a6"
Q0, QD = dt.date(2027, 1, 1), 91.3125
LAW, CN, MOD = C.INK, C.RED, C.GOLD
GREY = "#8F857A"
# blue on the deadlines where a control starts to bite (licences required, final rules, controls due, the chip
# security requirement); reports, reviews and proposed rules stay grey
BITE = (
    "Licences required, mandatory denials (no sunset)",
    "Remote-access final rules due (day 60)",
    "Ally certification, US controls due (day 150)",
    "Latest with one-time 90-day waiver (day 240)",
    "Requirement and interim final rule (1 year)",
)
X1 = dt.date(2029, 1, 1)


def G_RUN():
    """The grid run id (imported lazily from artgrid)."""
    import artgrid as G

    return G.RUN


def qdate_frac(q):
    """A fractional model quarter (e.g. the enactment row) as a day: 1 Jan 2027 + q x 91.3125 days."""
    return Q0 + dt.timedelta(days=round(q * QD))


def qdate(q):
    """A whole model quarter as its calendar start: 0 = 1 Jan 2027, 2 = 1 Jul 2027, 5 = 1 Apr 2028."""
    assert abs(q - round(q)) < 1e-9, q
    q = int(round(q))
    return dt.date(2027 + q // 4, 3 * (q % 4) + 1, 1)


def sections():
    """The captured bill's SECTIONS rows, after checking the PDF's sha256."""
    assert hashlib.sha256((CAP / "ndaa27_hr_xml.pdf").read_bytes()).hexdigest() == PDF_SHA
    with open(CAP / "SECTIONS.csv", newline="") as f:
        rows = list(csv.DictReader(f))
    assert {r["sha256_of_capture"] for r in rows} == {PDF_SHA}
    return rows


def sec(rows, section, sub, must):
    """The first SECTIONS row of `section` / `sub` whose quote contains `must` (stops if none)."""
    hit = [r for r in rows if r["section"] == section and r["subsection"] == sub and must.lower() in r["quote_short"].lower()]
    assert hit, (section, sub, must)
    return hit[0]


def enact():
    """The enactment window (low / central / high) as dates, from ndaa10323.enact_q."""
    with open(REPO / "library/params/a1_policies.csv", newline="") as f:
        r = next(x for x in csv.DictReader(f) if x["param"] == "ndaa10323.enact_q")
    e = {k: qdate_frac(float(r[f"value_{k}"])) for k in ("low", "central", "high")}
    assert e == {"low": dt.date(2026, 12, 15), "central": dt.date(2026, 12, 22), "high": dt.date(2027, 1, 31)}, e
    return e


def cut_shares():
    """The cut-start quarter per run (D-RS-CUTSTART-01), read from the final run's per-draw export (array `cut`,
    quarters after 2027Q1; the cut start after the statutory floor, enactment + 150 days), not re-drawn here."""
    import artgrid as G

    v = G.load("baseline", ["cut"])["cut"].astype(float)
    k = np.rint(v).astype(int)
    import pandas as pd

    cut_c = float(pd.read_csv(REPO / "params/scenario.csv").set_index("param").loc["scenario.cut_start_q", "value_central"])
    return {int(q): float((k == q).mean()) for q in np.unique(k)}, cut_c, len(v)


def truce():
    """The two truce-suspension evidence rows, with their dates and grades checked."""
    import pandas as pd

    d = pd.read_csv(RV2_EV, dtype=str, low_memory=False).set_index("evidence_id")
    a, b = d.loc["N1-025"], d.loc["RV2D425C-MOFCOM59-suspension"]
    assert "2027年1月10日" in a.quote and "第55号" in a.quote and a.grade == "A"
    assert "2027年1月27日" in b.quote and "第46号" in b.quote and b.grade == "A" and b.verification_status == "verified"
    return a, b


def main(out: Path):
    """Render A3 and write its data file to `out`."""
    S, E = sections(), enact()
    shares, cut_c, n = cut_shares()
    ta, tb = truce()
    days = lambda d: {k: E[k] + dt.timedelta(days=d) for k in E}  # noqa: E731
    years = lambda y, m=0: {k: (E[k].replace(year=E[k].year + y) if not m else _addm(E[k], m)) for k in E}  # noqa: E731
    R = []  # (group, label, dates{low,central,high} or None, colour, page cite, quote, kind)

    def add(group, label, d, page, quote, colour=LAW, kind="range"):
        R.append(dict(group=group, label=label, d=d, page=page, quote=quote, colour=colour, kind=kind))

    s = sec(S, "Sec. 10321", "1758A(a)(1)", "Beginning on the date of the enactment")
    add(
        "Truce cliffs (China)",
        "October 2025 package back in force",
        {"central": dt.date(2027, 1, 11)},
        "MOFCOM/GAC 2026 No. 58 (to 10 Jan)",
        ta.quote,
        CN,
        "point",
    )
    add(
        "Truce cliffs (China)",
        "US-only Ga / Ge / Sb ban back in force",
        {"central": dt.date(2027, 1, 28)},
        "MOFCOM 2026 No. 59 (to 27 Jan)",
        tb.quote,
        CN,
        "point",
    )
    add("FY27 NDAA", "Enactment (pre-registered range)", E, "a1_policies ndaa10323.enact_q", "judgement, grade D", LAW, "enact")
    add("Sec. 10321 (AI OVERWATCH, ECRA 1758A)", "Licences required, mandatory denials (no sunset)", E, f"p. {s['page']}", s["quote_short"])
    s = sec(S, "Sec. 10321", "1758A(e)(1)", "60 days")
    add("Sec. 10321 (AI OVERWATCH, ECRA 1758A)", "Remote-access final rules due (day 60)", days(60), f"p. {s['page']}", s["quote_short"])
    s = sec(S, "Sec. 10321", "1758A(f)(4)(B)", "18 months")
    s2 = sec(S, "Sec. 10321", "1758A(f)(4)(B)(i)-(ii)", "30 days")
    add(
        "Sec. 10321 (AI OVERWATCH, ECRA 1758A)",
        "Chip thresholds changeable (from month 18)",
        years(0, 18),
        f"pp. {s['page']}-{s2['page']}",
        s["quote_short"] + " / " + s2["quote_short"],
    )
    s = sec(S, "Sec. 10323", "(a)(1)", "90 days")
    add("Sec. 10323 (MATCH)", "Chokepoint review and list due (day 90)", days(90), f"pp. {s['page']}, 3872", s["quote_short"])
    s = sec(S, "Sec. 10323", "(c)(1)", "150 days")
    add("Sec. 10323 (MATCH)", "Ally certification, US controls due (day 150)", days(150), f"pp. 3874-{s['page']}", s["quote_short"])
    s = sec(S, "Sec. 10323", "(c)(3)", "90 days")
    add("Sec. 10323 (MATCH)", "Latest with one-time 90-day waiver (day 240)", days(240), f"p. {s['page']}", s["quote_short"])
    s = sec(S, "Sec. 10323", "(g)(2)", "60 days")
    add("Sec. 10323 (MATCH)", "(g)(2): an ally backslides, US reimposes in 60 days", None, f"p. {s['page']}", s["quote_short"], LAW, "rule")
    s0 = sec(S, "Sec. 10323", "(j)(1)", "five years")
    add("Sec. 10323 (MATCH)", "Sunset: 5 years after enactment", None, f"p. {s0['page']}", s0["quote_short"], LAW, "sunset")
    s = sec(S, "Sec. 10305", "(c)(1)", "210 days")
    add("Secs. 10305-06 (chip security)", "Assessment report due (day 210)", days(210), f"p. {s['page']}", s["quote_short"])
    s = sec(S, "Sec. 10306", "(a)(3)(A)(i)", "270 days")
    add("Secs. 10305-06 (chip security)", "Proposed rules due (day 270)", days(270), f"p. {s['page']}", s["quote_short"])
    s = sec(S, "Sec. 10306", "(a)(3)(B)(i)", "one year")
    add("Secs. 10305-06 (chip security)", "Requirement and interim final rule (1 year)", years(1), f"pp. 3806, {s['page']}", s["quote_short"])
    qs = sorted(shares)
    add(
        "Model",
        "Model: every NDAA lever starts",
        {"low": qdate(qs[0]), "central": qdate(cut_c), "high": qdate(qs[-1] + 1) - dt.timedelta(days=1)},
        f"{G_RUN()} export cut (scenario.cut_start_q after the statutory floor)",
        "",
        MOD,
        "model",
    )
    s = s0
    sunset = years(5)

    title = "China's truce cliffs fall before most NDAA controls take effect"
    sub = (
        "Each bar spans the assumed enactment window (15 Dec 2026-31 Jan 2027).\n"
        "Blue: a control takes effect. Grey: reports and reviews. Gold: when the model starts the levers."
    )
    fig, (a,) = frame(
        title,
        sub,
        "FY27 NDAA final text (House Rules Committee, 8 Dec 2026); MOFCOM; ChinaTalk compute model",
        left=0.37,
        right=0.955,
        top=0.72,
        bottom_pad=0.035,
    )
    y, ylab, gy = 0, [], []
    last_g = None
    for r in R:
        if r["group"] != last_g:
            gy.append((y, r["group"]))
            y -= 1
            last_g = r["group"]
        r["y"] = y
        ylab.append((y, r["label"]))
        y -= 1
    for r in R:
        yy, col = r["y"], r["colour"]
        if r["kind"] == "rule":
            a.text(
                mdates.date2num(dt.date(2027, 1, 8)),
                yy,
                "no fixed date: runs from a Commerce determination",
                va="center",
                ha="left",
                fontsize=10,
                color=C.GRAPHITE,
                style="italic",
            )
            continue
        if r["kind"] == "sunset":
            a.text(
                mdates.date2num(X1) - 5,
                yy,
                f"{sunset['low'].strftime('%b %Y')}-{sunset['high'].strftime('%b %Y')}, beyond this chart \u2192",
                va="center",
                ha="right",
                fontsize=10,
                color=C.GRAPHITE,
            )
            continue
        d = r["d"]
        c = mdates.date2num(d["central"])
        if "low" in d:
            lo, hi = mdates.date2num(d["low"]), mdates.date2num(d["high"])
            bc = C.BLUE if r["label"] in BITE else (GREY if col == LAW else col)
            range_bar(a, yy, lo, hi, bc, width=0.5 if r["kind"] == "model" else 0.5, alpha=0.85 if r["label"] in BITE else 0.45, zorder=2)
        if r["kind"] in ("point", "model"):  # no enactment-central dot on the law rows (Class U input)
            a.plot([c], [yy], "o", color=col, ms=7, zorder=3)
        txt = (
            d["central"].strftime("%-d %b %Y")
            if r["kind"] in ("point",)
            else (
                f"{d['low'].strftime('%-d %b %Y')} - {d['high'].strftime('%-d %b %Y')}"
                if r["kind"] != "model"
                else f"2027Q{qs[0] + 1} - 2028Q{qs[-1] - 3}; central 2027Q{int(cut_c) + 1}"
            )
        )
        if r["kind"] == "model":
            a.text(
                lo + 6,
                yy - 0.42,
                txt + f" (each quarter about 1/{round(1 / np.mean(list(shares.values())))} of draws)",
                va="top",
                ha="left",
                fontsize=9.5,
                color=C.GRAPHITE,
            )
        elif d.get("high", d["central"]) > dt.date(2028, 3, 1):
            a.text(mdates.date2num(d["low"]) - 8, yy, txt, va="center", ha="right", fontsize=9.5, color=C.GRAPHITE)
        else:
            a.text(mdates.date2num(d.get("high", d["central"])) + 8, yy, txt, va="center", ha="left", fontsize=9.5, color=C.GRAPHITE)
    import matplotlib.transforms as mtr

    for g, txt in gy:
        a.text(
            0.075,
            g,
            txt,
            transform=mtr.blended_transform_factory(fig.transFigure, a.transData),
            ha="left",
            va="center",
            fontsize=11,
            fontweight="bold",
            color=C.INK,
        )
    a.set_yticks([v for v, _ in ylab], [t for _, t in ylab], fontsize=10.5)
    for t_, (_, lab) in zip(a.get_yticklabels(), ylab):
        if lab in BITE:
            t_.set_color(C.BLUE)
    nolabel(a, "y")
    a.set_xlabel("Date", color=C.GRAPHITE)
    a.set_ylim(y - 0.4, 0.6)
    x0, x1 = dt.date(2026, 12, 1), X1
    a.set_xlim(mdates.date2num(x0), mdates.date2num(x1))
    a.xaxis.set_major_locator(mdates.MonthLocator(bymonth=(1, 4, 7, 10)))
    a.xaxis.set_major_formatter(mdates.DateFormatter("%b\n%Y"))
    a.grid(axis="x")
    a.grid(axis="y", visible=False)
    a.axvline(mdates.date2num(dt.date(2027, 1, 1)), color=C.RULE, lw=1, zorder=0)
    a.spines["bottom"].set_color(C.INK)
    finish(fig, [a], out / "figures", "A3")

    with open(out / "figures" / "A3_data.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(
            [
                "figure",
                "group",
                "event",
                "date_if_enacted_22dec2026",
                "date_if_enacted_15dec2026",
                "date_if_enacted_31jan2027",
                "cite",
                "verbatim_anchor",
                "plotted",
                "source",
            ]
        )
        for r in R:
            d = r["d"] or {}
            w.writerow(
                [
                    "A3",
                    r["group"],
                    r["label"],
                    d.get("central", ""),
                    d.get("low", ""),
                    d.get("high", ""),
                    r["page"],
                    r["quote"],
                    True,
                    f"House Rules Committee Print (H.R. 11244, 8 Dec 2026), {r['page']}" if r["page"].startswith("p") else r["page"],
                ]
            )
        w.writerow(
            [
                "A3",
                "Sec. 10323 (MATCH)",
                "Sunset (5 years)",
                sunset["central"],
                sunset["low"],
                sunset["high"],
                f"p. {s['page']}",
                s["quote_short"],
                True,
                f"House Rules Committee Print (H.R. 11244, 8 Dec 2026), p. {s['page']}",
            ]
        )
        for q, sh in shares.items():
            w.writerow(
                [
                    "A3",
                    "Model",
                    f"share of draws starting the levers in 2027Q{q + 1}" if q < 4 else f"share of draws starting the levers in 2028Q{q - 3}",
                    qdate(q),
                    "",
                    "",
                    "params/scenario.csv",
                    f"{sh:.4f} of {n} draws (a share of model draws, not a probability)",
                    False,
                    f"{G_RUN()} per-draw export, array cut, seeds 1-5",
                ]
            )
    nums = [
        dict(
            key="cut_start_central",
            quantity="quarter the model starts every FY27 NDAA lever (central)",
            scenario_state="all",
            date=f"2027Q{int(cut_c) + 1}",
            unit="quarter",
            p50=cut_c,
            n_draws=n,
            run_id="params/scenario.csv",
            source_column="scenario.cut_start_q value_central",
        ),
        dict(
            key="cut_start_range",
            quantity="drawn start quarter range (equal shares)",
            scenario_state="all",
            date=f"2027Q{qs[0] + 1}-2028Q{qs[-1] - 3}",
            unit="quarter",
            p05=float(qs[0]),
            p95=float(qs[-1]),
            n_draws=n,
            run_id=G_RUN(),
            source_column="export cut (rint(scenario.cut_start_q) after the statutory floor)",
        ),
    ]
    for q, sh in shares.items():
        nums.append(
            dict(
                key=f"cut_start_share_q{q}",
                quantity="share of draws with this start quarter (not a probability)",
                scenario_state="all",
                date=str(qdate(q)),
                unit="share of draws",
                p50=sh,
                n_draws=n,
                run_id=G_RUN(),
                source_column="export cut (rint(scenario.cut_start_q) after the statutory floor)",
            )
        )
    import pandas as pd

    pd.DataFrame(nums).to_csv(out / "numbers_A3.csv", index=False)
    print("cut shares", shares, "central", cut_c)


def _addm(d, m):
    y, mo = divmod(d.month - 1 + m, 12)
    return d.replace(year=d.year + y, month=mo + 1)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
