"""The CTS-pack figures G1-G7: plots and data files (the published G1 plot is drawn by g1_main/g1_1857.py).

python src/figs.py EXPORT_DIR OUT_DIR [--stub]

EXPORT_DIR: grid.build --export-series output (D-RS-QX-01: <combo>/s<seed>.npz + manifest.json). Calendar dates come only from the
manifest's column -> label maps ("end-2027Q4" = the end of 2027Q4 = decimal 2028.0). Nothing here re-runs the model.
Other inputs: CTS_POINTS.csv, HISTORY.csv (this folder), the pack's comparison.csv, the release's results/named_states.csv and the
qexport worktree's validation/restructure/eundo/EUNDO_EFFECT.csv (G7's PX1 points).
Writes, per figure: G<n>.png (2400x1500), G<n>.svg, G<n>_data.csv (p05/p10/p50/p90/p95 per plotted series and date, with the source
arrays). Bands are p10-p90 (80%) everywhere a CTS number sits beside ours."""

from __future__ import annotations

import csv
import json
import os
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parents[1]
sys.path.append(str(HERE.parents[2]))  # the repo root, for pipeline.paths
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_cfg  # noqa: E402  (inputs folder WORK: MATCH_FIGSG_WORK; pack folder: MATCH_CTS_PACK_DIR)

WORK = build_cfg.WORK  # CTS_POINTS.csv, HISTORY.csv, theme/ (was this folder / the release work dir)
sys.path.insert(0, str(build_cfg.THEME))
from chinatalk_theme import C, ct  # noqa: E402  (the style guide's module, byte-identical copy in theme/)
from pipeline.paths import data_dir  # noqa: E402
import matplotlib  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.image as mpimg  # noqa: E402
from matplotlib.ticker import FuncFormatter, LogLocator, NullFormatter  # noqa: E402

HB = 2.52653  # west_core.h100e_per_b300e (params/west_core.csv:21; grid/build.py:1569); the export's per-draw value is checked
PCT = (5, 10, 50, 90, 95)
NNC = "baseline"
# The NDAA combos read beside CTS. Default: the +retal_tc combos (the 9 Dec / first 18 Dec packs: US / West with the truce
# collapse). D-PILZ-MERGE-PACKS-01 (18 Dec): MATCH_CTS_PKG_COMBO=ndaa_fy27_final, MATCH_CTS_M23_COMBO=match_ndaa10323 with
# MATCH_QEXPORT = the no-retaliation view written by validation/pilz/merge_packs/src/noretal_twin.py (US unshocked, as NDAA A15).
PKG_C = os.environ.get("MATCH_CTS_PKG_COMBO", "ndaa_fy27_final+retal_tc")
M23_C = os.environ.get("MATCH_CTS_M23_COMBO", "match_ndaa10323+retal_tc")
HEAD = M23_C  # build 1857fdc1; G6's states were S.4281-only and are withdrawn
PKG = {PKG_C: "FY27 NDAA package", M23_C: "FY27 NDAA Sec. 10323"}
CTS_C = "#3A3A3A"  # one CTS encoding: hollow graphite, shape by scenario
CTS_MK = {"No new controls": "o", "Estimate": "o", "Targeted controls": "D", "Comprehensive controls": "s"}
matplotlib.rcParams["svg.fonttype"] = "none"
MIG = "baseline+us_site_migration_cts"  # "No new controls, CTS rental assumption"
RENTAL = "Both baselines include the 19 Nov 2026 rental rule;\nCTS assumes most of the lost rental compute moves to US sites, our default does not."
SRC_MODEL = "ChinaTalk compute model"
BASIS_ALL = "China on CTS's all-chips basis (model variant counting every chip in the stock)"


def cn_basis(E):
    """The China basis label for subtitles: all-chips when the export pairs an all-chips run, else the grid default."""
    return BASIS_ALL if E.has_all(NNC) else "China excl. rented abroad (grid default basis)"


SRC_CTS = "ChinaTalk compute model; CTS net assessment (Pilz & Khan, 3 Dec 2026)"
X0, X1 = 2023.75, 2031.0  # G1 window: end-2023 to end-2030 (decimal: end of year Y = Y + 1)
NAMED = build_cfg.NAMED


def comparison_csv() -> Path:
    """The pack's comparison.csv (read when a figure needs it, so the pack folder is resolved only then)."""
    return build_cfg.pack_dir() / "comparison.csv"


EUNDO = HERE.parents[2] / "validation/restructure/eundo/EUNDO_EFFECT.csv"  # integration copy, md5 f2f4f925 (identical to the frozen file)
EUNDO_P1090 = data_dir() / "qexport/eundo_p10p90/EUNDO_LEVELS_P10P90.csv"
LOGO = build_cfg.THEME / "ChinaTalkMugWiderTransparent-3.png"


# ------------------------------------------------------------------------------------------------------------------ data ---
def dec(label: str) -> float:
    """'end-2027Q4' -> 2028.0 (the end of the quarter, decimal year)."""
    lab = label.split("-", 1)[1] if label.startswith(("end-", "during-")) else label
    y, q = lab.split("Q")
    return int(y) + int(q) / 4.0


def yend(x: float) -> str:
    """Decimal year -> 'end-YYYY' at a year-end, else 'end-YYYYQn'."""
    y = round(x - 1.0, 6)
    return f"end-{int(y)}" if abs(y - round(y)) < 1e-9 else f"end-{int(np.floor(x - 1e-9))}Q{int(round((x - np.floor(x - 1e-9)) * 4))}"


class Export:
    """One grid.build --export-series directory (plus its paired all-chips, migration, extra and state exports)."""

    def __init__(self, root: Path, mig_root: Path | None = None, all_root: Path | None = None, extra=(), all_extra=()):
        self.root = Path(root)
        self.extra = [Export(x) for x in extra]  # further exports on the same basis carrying other combos (e.g. run `sup`)
        self.states = []  # G6 state exports (--states=DIR,DIR; S.4281 only, canonical basis)
        self.allx = Export(all_root, extra=all_extra) if all_root else None  # stock_def=all run: the primary China series beside CTS
        self.mig = Export(mig_root) if mig_root else None  # the us_site_migration_cts run: its no-new-controls path
        self.m = json.loads((self.root / "manifest.json").read_text())
        cols = self.m["columns"]
        self.cn_dates = np.array([dec(s) for s in cols["china_level"]["labels"]])
        self.w_dates = np.array([dec(s) for s in cols["west_level"]["labels"]])
        self.d_dates = np.array([dec(s) for s in cols["delay"]["china_instant"]])
        assert self.cn_dates[0] == 2027.0, "china step 0 must be end-2026Q4"
        assert abs(self.cn_dates[-1] - 2031.0) < 1e-9 and abs(self.w_dates[-1] - 2031.0) < 1e-9, "export must end at end-2030Q4"
        self._c = {}

    def combos(self):
        """Combos this export holds."""
        return [d.name for d in self.root.iterdir() if d.is_dir() and (d / f"s{self.m['seeds'][0]}.npz").exists()]

    def owner(self, combo):
        """The export (this one or an extra) that holds combo."""
        if (self.root / combo).is_dir():
            return self
        return next((x for x in self.extra if (x.root / combo).is_dir()), self)

    def rid(self, combo):
        """Run id of the export holding combo (a constructed no-retaliation twin says so: D-PILZ-MERGE-PACKS-01)."""
        o = self.owner(combo)
        if "noretal_view" in o.m and not (o.root / combo).is_symlink() and (o.root / combo).is_dir():
            return f"{o.m.get('run_id')}; {combo} = no-retaliation twin built from {combo}+retal_tc by noretal_twin.py"
        return o.m.get("run_id")

    def pkgs(self):
        """The packages (combo, label) this export carries."""
        return [(c, n) for c, n in PKG.items() if self.has_pkg(c)]

    def arr(self, combo, key):
        """Per-draw array key of combo, all seeds stacked (cached); None if any seed lacks it."""
        o = self.owner(combo)
        if o is not self:
            return o.arr(combo, key)
        k = (combo, key)
        if k not in self._c:
            parts = []
            for s in self.m["seeds"]:
                if not (self.root / combo / f"s{s}.npz").exists():
                    parts.append(None)
                    continue
                with np.load(self.root / combo / f"s{s}.npz") as z:
                    parts.append(z[key] if key in z.files else None)
            self._c[k] = None if any(p is None for p in parts) else np.concatenate(parts, axis=0)
        return self._c[k]

    def has(self, combo, key):
        """Whether combo's export carries key."""
        return (self.owner(combo).root / combo).is_dir() and self.arr(combo, key) is not None

    # --- the series the figures plot (all M H100e, on the China-level grid end-2026Q4 .. end-2030Q4) ---
    def lev(self, combo):
        """The level suffix of combo's arrays: 'baseline' for no new controls, else 'shocked'."""
        return "baseline" if combo == NNC else "shocked"

    def has_mig(self):
        """Whether the US-site migration run is attached."""
        return self.mig is not None and self.mig.has(NNC, "china_installed_total_baseline")

    def has_pkg(self, combo):
        """Whether combo's shocked China path is exported."""
        return self.has(combo, "china_installed_total_shocked")

    def ae_label(self):
        """Plain words for china(combo) (installed total less rented abroad) on this export's stock definition
        (manifest china_sources.stock_def; the grid default is 'all' since D-PILZ-MERGE-ALLCOMPUTE-01)."""
        sd = (self.m.get("china_sources") or {}).get("stock_def", "fu")
        return {"all": "all chips, less rented abroad (compliant cards included)",
                "fu": "frontier-usable chips, less rented abroad"}.get(sd, f"installed chips ({sd}), less rented abroad")

    def china(self, combo, basis="ae"):
        """basis 'ae': CTS's basis (pathways A-E): installed total less rented_abroad; 'full': the grid's installed total."""
        lv = self.lev(combo)
        tot = self.arr(combo, f"china_installed_total_{lv}")
        if basis == "full":
            return tot, f"[{self.rid(combo)}] {combo}/china_installed_total_{lv}"
        return tot - self.arr(
            combo, f"china_installed_rented_abroad_{lv}"
        ), f"[{self.rid(combo)}] " + f"{combo}/china_installed_total_{lv} - china_installed_rented_abroad_{lv}"

    def scope(self, combo):
        """China on CTS's scope from THIS export: total - rented_abroad - compliant (grid.build's tier-4 scope, build.py:924)."""
        lv = self.lev(combo)
        k = lambda src: self.arr(combo, f"china_installed_{src}_{lv}")
        return k("total") - k("rented_abroad") - k("compliant"), f"[{self.rid(combo)}] {combo}/china_installed_total_{lv} - rented_abroad_{lv} - compliant_{lv}"

    def has_all(self, combo):
        """Whether the all-chips run carries combo."""
        return self.allx is not None and (self.allx.has_pkg(combo) if combo != NNC else self.allx.has(NNC, "china_installed_total_baseline"))

    def pk_all(self):
        """Packages to show beside CTS: those the all-chips run carries (never a grid-basis fallback beside all-chips lines)."""
        return [p for p in self.pkgs() if self.allx is None or self.has_all(p[0])]

    def cn(self, combo):
        """The PRIMARY China series beside CTS and its paired US series (same run, same draws): the all-chips run's CTS scope where
        it exists; otherwise this run's grid basis less rented_abroad (fallback, labelled)."""
        if self.has_all(combo):
            c, sc = self.allx.scope(combo)
            u, su = self.allx.us(combo)
            return c, sc, u, su, "all chips in China (CTS scope)"
        c, sc = self.china(combo)
        u, su = self.us(combo)
        return c, sc, u, su, self.ae_label()

    def china_all(self):
        """The builder's CTS-scope China stock (stock_def all, in China less compliant cards; no-new-controls only, D-RS-QX-01's
        cts_multiple note). None if the export lacks it."""
        a = self.arr(NNC, "cts_china_scope_all_baseline")
        return (a, f"[{self.rid(NNC)}] {NNC}/cts_china_scope_all_baseline") if a is not None else (None, "")

    def china_src(self, combo, src):
        """One China installed source (total, domestic, ...) of combo, with its source label."""
        lv = self.lev(combo)
        return self.arr(combo, f"china_installed_{src}_{lv}"), f"[{self.rid(combo)}] {combo}/china_installed_{src}_{lv}"

    def us(self, combo, region="us"):
        """US (or West) installed on the China-level dates: end-2026 from <region>_installed_end2026_baseline, then the core's
        end-of-quarter columns (end-2027Q1 .. end-2030Q4). A combo without a shocked US line (no West lever) reads its baseline."""
        lv = self.lev(combo)
        key = f"{region}_installed_{lv}" if self.has(combo, f"{region}_installed_{lv}") else f"{region}_installed_baseline"
        a0 = self.arr(combo, f"{region}_installed_end2026_baseline")
        a = self.arr(combo, key)
        assert np.allclose(self.w_dates, self.cn_dates[1:]), "west columns must be end-2027Q1 .. end-2030Q4"
        return np.concatenate([a0[:, None], a], axis=1), f"[{self.rid(combo)}] {combo}/{region}_installed_end2026_baseline + {key}"

    def delay(self, combo, key="relative_installed"):
        """A delay array of combo, its draws' cut and the source label."""
        a = self.arr(combo, key)
        cut = self.arr(combo, "cut")
        return a, cut, f"[{self.rid(combo)}] {combo}/{key}"

    def delay_scope(self, combo):
        """D-RS-FIGSG-01 (rejected; held for reference): China-alone delay recomputed per draw from the all-chips run's CTS-scope levels (total - rented_abroad -
        compliant; the series G1 / G3 / G4 plot), package vs its own no-new-controls levels in the same run, log-linear between
        quarter-ends and searched back to end-2026 only (delay_levels.py). Same columns as delay_china_installed (column s = China
        instant end-2026 + s quarters). The grid's delay_china_installed counts rented-abroad compute, whose stock falls in 2027Q1 in a
        third of the early-cut draws, so its lag lookup reaches back before end-2026 (the 2027Q1 p90 bump). Returns (delay, cut, src)."""
        from delay_levels import delay_from_levels

        X = self.allx
        k = lambda lv: (
            X.arr(combo, f"china_installed_total_{lv}") - X.arr(combo, f"china_installed_rented_abroad_{lv}") - X.arr(combo, f"china_installed_compliant_{lv}")
        )
        d, nc = delay_from_levels(k("baseline"), k("shocked"))
        assert not nc.any(), "D-RS-FIGSG-01: a draw has no crossing inside the window"
        assert (X.arr(combo, "cut") == self.arr(combo, "cut")).all()
        return (
            d,
            X.arr(combo, "cut"),
            (
                f"[{X.rid(combo)}] {combo}: delay recomputed (D-RS-FIGSG-01, delay_levels.py) from "
                f"china_installed_total - rented_abroad - compliant, _shocked vs _baseline"
            ),
        )


def qs(a, axis=0):
    """p05 / p10 / p50 / p90 / p95 over draws (NaN-aware), as a dict of arrays."""
    with np.errstate(all="ignore"):
        v = np.nanpercentile(a, PCT, axis=axis)
    return dict(zip(("p05", "p10", "p50", "p90", "p95"), v))


class Rows:
    """The figure's data CSV: one row per plotted series x date."""

    COLS = ["figure", "panel", "series", "combo", "date", "date_decimal", "unit", "p05", "p10", "p50", "p90", "p95", "n_draws", "extra", "source"]

    def __init__(self, fig):
        self.fig, self.rows, self.derived = fig, [], []

    def d(self, name, value, how):
        """A number derived for a title or caption (NUMBERS.csv carries every one), with how it was computed."""
        self.derived.append(dict(figure=self.fig, quantity=name, value=value, derivation=how))
        return value

    def add_q(self, panel, series, combo, dates, q, unit, n, source, extra=None):
        """Add one row per date of percentile series q."""
        for i, d in enumerate(dates):
            self.rows.append(
                dict(
                    figure=self.fig,
                    panel=panel,
                    series=series,
                    combo=combo,
                    date=yend(d),
                    date_decimal=round(float(d), 4),
                    unit=unit,
                    **{k: float(v[i]) for k, v in q.items()},
                    n_draws=n,
                    extra=(extra[i] if isinstance(extra, (list, tuple)) else extra) or "",
                    source=source,
                )
            )

    def add_pt(self, panel, series, combo, date, unit, p50, p10="", p90="", source="", extra=""):
        """Add one point (a CTS value or another single number)."""
        self.rows.append(
            dict(
                figure=self.fig,
                panel=panel,
                series=series,
                combo=combo,
                date=yend(date),
                date_decimal=round(float(date), 4),
                unit=unit,
                p05="",
                p10=p10,
                p50=p50,
                p90=p90,
                p95="",
                n_draws="",
                extra=extra,
                source=source,
            )
        )

    def write(self, path):
        """Write the data CSV and the derived-numbers CSV."""
        with open(path, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=self.COLS)
            w.writeheader()
            w.writerows(self.rows)
        with open(Path(path).with_name(f"{self.fig}_derived.csv"), "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=["figure", "quantity", "value", "derivation"])
            w.writeheader()
            w.writerows(self.derived)


def cts_points():
    """All rows of CTS_POINTS.csv."""
    return list(csv.DictReader(open(WORK / "CTS_POINTS.csv", encoding="utf-8")))


def cts(pts, prefix):
    """Points whose id starts with prefix, as (x = year_end + 1, median, p10, p90, row)."""
    out = []
    for r in pts:
        if r["point_id"].startswith(prefix + "-") and r["point_id"][len(prefix) + 1 :].isdigit():
            if r["unit"] == "B300e":  # -> M H100e at 2.52653 (CTS_POINTS' own *_m_h100e columns)
                f = lambda k: float(r[k + "_m_h100e"]) if r[k + "_m_h100e"] != "" else np.nan
            else:
                f = lambda k: float(r[k]) if r[k] != "" else np.nan
            out.append((int(r["year_end"]) + 1.0, f("median"), f("p10"), f("p90"), r))
    return sorted(out, key=lambda t: t[0])


# ------------------------------------------------------------------------------------------------------------------ style ---
def frame(title, subtitle, source, n_rows=1, n_cols=1, sharey=True, stub=False, right=0.90, wspace=0.22, hspace=0.42, top=None, left=None):
    """ct.figure's canvas (logo, title, subtitle, source), with its one axes split into small multiples in the same plot rectangle.
    A two-line subtitle is moved down so it clears the title (va=bottom grows upward), and the plot top follows it."""
    fig, ax0 = ct.figure(kind="substack", title=title, subtitle=subtitle, source=source)
    n = subtitle.count("\n") + 1
    sub_y = 0.765 - 0.034 * n
    for t in fig.texts:
        if t.get_text() == subtitle:
            t.set_y(sub_y)
            t.set_linespacing(1.25)
    r_ = fig.canvas.get_renderer()  # titles are verbatim: shrink a too-long title to fit, never rewrite it
    for t in fig.texts:
        if t.get_text() == title:
            while t.get_window_extent(r_).x1 > 0.965 * fig.bbox.width and t.get_fontsize() > 14:
                t.set_fontsize(t.get_fontsize() - 0.5)
    for t in fig.texts:  # a subtitle line past the right margin is a layout error
        if t.get_text() == subtitle and t.get_window_extent(r_).x1 > 0.985 * fig.bbox.width:
            print(f"WARNING subtitle overflow: {t.get_window_extent(r_).x1 / fig.bbox.width:.3f} of width: {subtitle[:60]!r}")
    pos = ax0.get_position()
    ax0.remove()
    t_ = top if top is not None else min(pos.y1, sub_y - 0.075)
    gs = fig.add_gridspec(n_rows, n_cols, left=left or pos.x0, right=right, bottom=pos.y0 + (0.03 if n_rows > 1 else 0), top=t_, wspace=wspace, hspace=hspace)
    axes, first = [], None
    for i in range(n_rows):
        for j in range(n_cols):
            a = fig.add_subplot(gs[i, j], sharey=first if (sharey and first is not None) else None)
            first = first or a
            a.grid(axis="y")
            a.grid(axis="x", visible=False)
            a.set_facecolor("none")  # the one watermark shows through, never cut by axes patches
            axes.append(a)
    assert n <= 3, f"subtitle has {n} lines (lead, 8 Dec: at most 3)"
    watermark(fig, stub, gs)
    return fig, axes


def watermark(fig, stub, gs=None):
    """Faint watermark (as in the earlier memo figures): the logo at low alpha, centred on the canvas, under everything.
    STUB renders also carry a STUB DATA stamp."""
    if WATERMARK:
        _logo_mark(fig, gs)
    if stub:
        fig.text(0.5, 0.40, "STUB DATA - layout only", ha="center", va="center", fontsize=40, color=C.RED, alpha=0.18, rotation=0, fontweight="bold", zorder=20)


WATERMARK = False  # watermark off on all figures: the style guide's rule wins


def _logo_mark(fig, gs):
    img = mpimg.imread(LOGO)
    w = 0.36
    h = w * img.shape[0] / img.shape[1] * fig.get_figwidth() / fig.get_figheight()
    gp = gs.get_grid_positions(fig) if gs is not None else None
    cy = (min(gp[0]) + max(gp[1])) / 2 if gp is not None else 0.38  # centred on the plot rectangle
    axw = fig.add_axes([0.5 - w / 2, cy - h / 2, w, h], zorder=-5)
    axw.imshow(img, alpha=0.05)
    axw.set_facecolor("none")
    axw.axis("off")


def finish(fig, axes, out: Path, name):
    """Final tick labels, then save PNG and SVG to out."""
    for a in axes:  # narrow panels: label even year-ends only (2024, 2026, 2028, 2030); ticks stay at every year-end
        labs = [t.get_text() for t in a.get_xticklabels()]
        if labs and all(len(l) == 4 and l.isdigit() for l in labs):
            w = a.get_position().width * fig.get_figwidth()
            if w / len(labs) < 0.62:
                a.set_xticklabels([l if int(l) % 2 == 0 else "" for l in labs])
    for a in axes:
        a.spines["bottom"].set_color(C.INK)
        a.spines["bottom"].set_linewidth(1.4)
        a.tick_params(which="both", length=0)
    for ax in fig.axes:  # secondary (B300e) axes too
        ax.tick_params(which="both", length=0)
    fig.savefig(out / f"{name}.png", dpi=200)
    fig.savefig(out / f"{name}.svg")
    plt.close(fig)


def year_axis(a, x0=X0, x1=X1, every=1):
    """Year-end ticks from x0 to x1."""
    ticks = np.arange(np.ceil(x0), x1 + 1e-9, every)
    a.set_xlim(x0 - 0.15, x1 + 0.38)
    a.set_xticks(ticks)
    a.set_xticklabels([f"{int(t) - 1}" for t in ticks])  # a tick at x = Y + 1 is the end of year Y (subtitles say year-end)


def log_y(a, fmt="{:,.0f}", subs=(1.0, 3.0)):
    """Log y axis with plain-number labels."""
    a.set_yscale("log")
    a.yaxis.set_major_locator(LogLocator(base=10, subs=subs, numticks=12))
    a.yaxis.set_minor_formatter(NullFormatter())
    a.yaxis.set_major_formatter(FuncFormatter(lambda v, _: fmt.format(v) if v >= 1 else f"{v:g}"))


def b300e_axis(a, subs=(1.0, 3.0)):
    """Right-hand tick labels in B300e for the same values (one quantity, two units at a fixed 2.52653: not a second variable)."""
    s = a.secondary_yaxis("right", functions=(lambda x: x / HB, lambda x: x * HB))
    s.set_yscale("log")
    s.yaxis.set_major_locator(LogLocator(base=10, subs=subs, numticks=12))
    s.yaxis.set_minor_formatter(NullFormatter())
    s.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:,.0f}" if v >= 1 else f"{v:g}"))
    s.tick_params(which="both", length=0, colors=C.GRAPHITE, labelsize=10)
    s.spines["right"].set_visible(False)
    s.set_ylabel("M B300e", color=C.GRAPHITE, fontsize=10)
    return s


def band(a, x, q, color, alpha=0.16, lw=2.8, ls="-", label=None, zorder=3):
    """The p10-p90 band and the median line."""
    a.fill_between(x, q["p10"], q["p90"], color=color, alpha=alpha, linewidth=0, zorder=zorder - 1)
    a.plot(x, q["p50"], color=color, lw=lw, ls=ls, zorder=zorder, solid_capstyle="round")


def end_label(a, x, y, text, color, dy=0, size=10.5, inside=True):
    """Label a line at its last point."""
    if inside:
        a.annotate(
            text,
            xy=(x, y),
            xytext=(-4, 9 + dy),
            textcoords="offset points",
            color=color,
            fontweight="bold",
            fontsize=size,
            va="bottom",
            ha="right",
            annotation_clip=False,
        )
    else:
        a.annotate(
            text,
            xy=(x, y),
            xytext=(5, dy),
            textcoords="offset points",
            color=color,
            fontweight="bold",
            fontsize=size,
            va="center",
            ha="left",
            annotation_clip=False,
        )


def cts_pts(a, pts, dx=0.0, whisk=True, size=7):
    """CTS's points in the one encoding: hollow graphite, shape by CTS scenario."""
    for t in pts:
        hollow(a, [t], CTS_C, marker=CTS_MK[t[4]["scenario"]], dx=dx, whisk=whisk, size=size if CTS_MK[t[4]["scenario"]] != "D" else size - 1)


def hollow(a, pts, color, marker="o", dx=0.0, whisk=True, size=7, zorder=6):
    """Hollow markers with optional p10-p90 whiskers."""
    for x, m, lo, hi, _ in pts:
        if whisk and np.isfinite(lo):
            a.vlines(x + dx, lo, hi, color=color, lw=1.2, alpha=0.8, zorder=zorder - 1)
        a.plot(x + dx, m, marker=marker, ms=size, mfc=C.CREAM, mec=color, mew=1.8, ls="none", zorder=zorder)


def ptitle(a, text, color=C.INK):
    """Panel title."""
    a.set_title(text, loc="left", fontsize=12, fontweight="bold", color=color, pad=6)


# --------------------------------------------------------------------------------------------------------------- figures ---
def G1(E: Export, out: Path, stub: bool):
    """Installed AI compute, end-2023 to end-2030, log scale; one panel per path (no new controls + the packages the all-chips run has)."""
    R, pts = Rows("G1"), cts_points()
    hist = [r for r in csv.DictReader(open(WORK / "HISTORY.csv")) if r["use_in_g1"] == "plot"]  # the junction-check row is data only
    panels = [(NNC, "No new controls")] + E.pk_all()
    nr, nc = (2, 2) if len(panels) <= 4 else (2, 3)
    cn0, s_cn0, us0, s_us0, basis0 = E.cn(NNC)
    q_cn0 = qs(cn0)
    x = E.cn_dates
    mult = {
        c: R.d(
            f"US / China at end-2030, median of the per-draw ratio, {n}",
            float(np.median(E.cn(c)[2][:, -1] / E.cn(c)[0][:, -1])),
            "median over draws of us_installed[end-2030] / China all-chips scope[end-2030] (export qx-all)",
        )
        for c, n in panels
    }
    lo_, hi_ = min(mult.values()), max(mult.values())
    fig, axes = frame(
        f"By 2030 the US has {lo_:.0f} to {hi_:.0f} times China's AI compute on every path",
        f"M H100e (log; 1 B300e = {HB:.2f} H100e); median, band 80%; x ticks at year-end; China on CTS's all-chips basis.\n"
        "Both include the 19 Nov 2026 rental rule; CTS moves most lost rental compute to US sites, we don't.\n"
        "Packages: reallocation: none; retaliation: TC (China's response, run with each package). No new controls: neither.",
        SRC_CTS + ", Tables A5-A14, G1-G3",
        nr,
        nc,
        stub=stub,
        right=0.885,
        hspace=0.62,
    )
    for i, (a, (combo, name)) in enumerate(zip(axes, panels)):
        _c, _sc, us, s_us, _b = E.cn(combo)
        q_us = qs(us)
        band(a, x, q_us, C.BLUE)
        R.add_q(name, "US installed", combo, x, q_us, "M H100e", us.shape[0], s_us)
        if combo == NNC:
            q_cn = q_cn0
            band(a, x, q_cn0, C.RED)
            R.add_q(name, f"China installed, {basis0} (plotted)", combo, x, q_cn0, "M H100e", cn0.shape[0], s_cn0)
            if E.has_mig():
                cm, s_m = E.mig.china(NNC)
                g0, _ = E.china(NNC)
                same = np.allclose(cm, g0, rtol=1e-9)  # migrated compute is added to rented (china._us_migrate): in China it is unchanged
                R.add_q(
                    name,
                    "m064 (canonical basis) less rented abroad; not plotted: the CTS rental assumption is shown in G6 only",
                    MIG,
                    x,
                    qs(cm),
                    "M H100e",
                    cm.shape[0],
                    s_m,
                    extra=f"identical to the default run: {same}; data file only",
                )
                fm, sfm = E.mig.china(NNC, "full")
                R.add_q(
                    name,
                    "China installed incl. rented abroad, CTS rental assumption (m064)",
                    MIG,
                    x,
                    qs(fm),
                    "M H100e",
                    fm.shape[0],
                    sfm,
                    extra="data file only",
                )
            cts_pts(a, cts(pts, "G1-NNC-CN")[1:])
            cts_pts(a, cts(pts, "G1-NNC-US")[1:])
        else:
            a.plot(x, q_cn0["p50"], color=C.MUTED, lw=2.0, zorder=3)
            cn, s_cn, _u, _su, basis = E.cn(combo)
            q_cn = qs(cn)
            band(a, x, q_cn, C.RED)
            R.add_q(name, f"China installed, {basis} (plotted)", combo, x, q_cn, "M H100e", cn.shape[0], s_cn)
            cts_pts(a, cts(pts, "G2-TGT-CN")[1:], whisk=False, size=6)
            cts_pts(a, cts(pts, "G3-CMP-CN")[1:], whisk=False, size=6)
        cts_pts(a, cts(pts, "HIST-China"), whisk=False, size=6)
        cts_pts(a, cts(pts, "HIST-US"), whisk=False, size=6)
        for h in hist:
            a.plot(float(h["date_decimal"]) + (1 / 365), float(h["value_m_h100e"]), marker="s", ms=5, color=C.RED, ls="none", zorder=7)
        a.axvline(2027.0, color=C.RULE, lw=1.0, zorder=1)
        log_y(a, subs=(1.0,))
        a.set_ylim(0.1, 1500)
        year_axis(a)
        ptitle(a, name)
        end_label(a, x[-1], q_us["p50"][-1], "US", C.BLUE, dy=2)
        end_label(a, x[-1], q_cn["p50"][-1], f"China {q_cn['p50'][-1]:.0f}M", C.RED, dy=-42)
        if i % nc == 0:
            a.set_ylabel("M H100e", color=C.GRAPHITE, fontsize=10)
    for a in axes[len(panels) :]:
        a.axis("off")
    if len(axes) > len(panels):  # key in the empty slot
        from matplotlib.lines import Line2D

        hk = dict(ls="none", mfc="none", mec=CTS_C, mew=1.8, ms=8)
        handles = [
            Line2D([], [], color=C.BLUE, lw=2.6, label="US installed"),
            Line2D([], [], color=C.RED, lw=2.6, label="China, the panel's path"),
            Line2D([], [], color=C.MUTED, lw=2.6, label="China, no new controls (muted)"),
            Line2D([], [], marker="o", label="CTS: no new controls / estimate", **hk),
            Line2D([], [], marker="D", label="CTS: targeted controls", **{**hk, "ms": 7}),
            Line2D([], [], marker="s", label="CTS: comprehensive controls", **hk),
            Line2D([], [], marker="s", ls="none", color=C.RED, ms=7, label="Our in-China estimates, 2025-26"),
        ]
        axes[-1].legend(
            handles=handles, loc="center left", bbox_to_anchor=(0.12, 0.5), frameon=False, fontsize=11, labelcolor=C.GRAPHITE, handlelength=2.2, borderaxespad=0
        )
    for r in [p for p in pts if p["point_id"].startswith(("G1-NNC-CN", "G1-NNC-US", "G2-TGT-CN", "G3-CMP-CN", "HIST-"))]:
        R.add_pt(
            "CTS",
            f"CTS {r['quantity']}",
            r["scenario"],
            int(r["year_end"]) + 1.0,
            "M H100e",
            r["median_m_h100e"],
            r["p10_m_h100e"],
            r["p90_m_h100e"],
            source=f"CTS_POINTS {r['point_id']} (p{r['page']})",
        )
    for h in csv.DictReader(open(WORK / "HISTORY.csv")):
        if h["use_in_g1"].startswith("plot"):
            R.rows.append(
                dict(
                    figure="G1",
                    panel="history",
                    series=f"ours: {h['basis']}",
                    combo="",
                    date=h["date"],
                    date_decimal=h["date_decimal"],
                    unit="M H100e",
                    p05="",
                    p10="",
                    p50=h["value_m_h100e"],
                    p90="",
                    p95="",
                    n_draws="",
                    extra=("data file only (junction check)" if h["use_in_g1"] != "plot" else ""),
                    source=f"HISTORY {h['evidence_id']}",
                )
            )
    for combo, name in panels[1:]:  # the cut per draw: the G1 title and caption quote its end-2030 p50 with p05-p95
        cn, s_cn, _u, _su, basis = E.cn(combo)
        cut = 1.0 - cn / cn0  # paired: the package and no new controls on the same draw
        R.add_q(
            name,
            f"Cut in China's installed compute vs no new controls, paired per draw, {basis}",
            combo,
            x,
            qs(cut),
            "share",
            cut.shape[0],
            f"1 - ({s_cn}) / ({s_cn0}), per draw",
            extra="data file only; title and caption: end-2030 p50 (p05-p95)",
        )
        R.d(f"cut in China's installed compute at end-2030 vs no new controls, paired per draw, median, {name}",
            float(np.median(cut[:, -1])), "median over draws of 1 - package / no new controls (same draw), end-2030 (step 16)")
    for combo, name in panels:
        gb, s_gb = E.china(combo)
        R.add_q(
            name,
            "China installed, " + E.ae_label(),
            combo,
            x,
            qs(gb),
            "M H100e",
            gb.shape[0],
            s_gb,
            extra="data file only",
        )
        f_, s_f = E.china(combo, "full")
        R.add_q(name, "China installed, full (incl. rented abroad)", combo, x, qs(f_), "M H100e", f_.shape[0], s_f, extra="data file only")
    finish(fig, axes, out, "G1")
    R.write(out / "G1_data.csv")


def G2(E: Export, out: Path, stub: bool):
    """Delay curves by calendar quarter (canonical run), one panel per package: China less West (band), West alone (line).
    China alone is in the data file only (within 0.2 months of China less West)."""
    R = Rows("G2")
    pk = E.pkgs()
    med = {c: float(np.median(np.nan_to_num(E.delay(c)[0][:, -1]))) for c, _ in pk}
    for c, n in pk:
        R.d(f"China-less-West delay at end-2030, median, {n}", med[c], "median over draws of relative_installed[:, 16] (NaN before cut = 0), canonical export")
    dH, cutH, _s = E.delay("match_s4281+retal_tc")
    cutH = np.asarray(cutH).astype(int)
    pub = [r for r in csv.DictReader(open(NAMED, encoding="utf-8")) if r["family"] == "headline" and r["side"] == "relative" and r["q"] == "q16"]
    R.d(
        "published headline: S.4281 China-less-West delay 4 years after each draw's cut, median",
        float(pub[0]["p50"]),
        f"results/named_states.csv {pub[0]['combo']} relative, 16 quarters after the cut, p50 (horizon beyond end-2030 for draws with cut > 0; not in the export)",
    )
    R.d(
        "S.4281 delay at end-2030, median over draws whose cut is end-2026 (cut = 0)",
        float(np.median(np.nan_to_num(dH[cutH == 0, -1]))),
        "relative_installed[cut == 0, 16]",
    )
    R.d("share of draws with cut = 0", float(np.mean(cutH == 0)), "cut array, canonical export")
    top = ("match_ndaa6040+retal_tc", "NDAA §6040") if "match_ndaa6040+retal_tc" in med else max(pk, key=lambda p: med[p[0]])
    hs = med["match_s4281+retal_tc"]
    ratio = R.d(f"{top[1]} delay / S.4281 delay at end-2030", med[top[0]] / hs, "ratio of the two medians above")
    fig, axes = frame(
        f"{top[1]} sets China back {med[top[0]]:.0f} months by end-2030, {ratio:.0f}× S.4281's {hs:.0f}",
        "Months installed compute lags its no-new-controls path, by calendar quarter (x ticks at year-end);\n"
        "median, band 80%. Red: China less West; blue: the West's own delay. Canonical export (published basis).\n"
        "Every package: reallocation: none; retaliation: TC (China's response, run with each package).",
        SRC_MODEL,
        1,
        len(pk),
        stub=stub,
        right=0.95,
    )
    cols = E.m["columns"]["delay"]
    inst = {"china": np.array([dec(v) for v in cols["china_instant"]]), "west": np.array([dec(v) for v in cols["west_instant"]])}
    spec = (
        ("relative_installed", "china", "China less West (paired at column s; plotted at the China instant)", C.RED, True),
        ("delay_china_installed", "china", "China alone", C.RED, False),
        ("delay_west_installed", "west", "West alone", C.BLUE, False),
    )
    for a, (combo, name) in zip(axes, pk):
        ptitle(a, name)
        year_axis(a, 2027.0, 2031.0)
        for key, side, label, col, main_ in spec:
            d, cut, src = E.delay(combo, key)
            x_all = inst[side]
            sel = (x_all >= 2027.25 - 1e-9) & (x_all <= 2031.0 + 1e-9)
            d, x = d[:, sel], x_all[sel]
            started = np.isfinite(d)
            q = qs(np.where(started, d, 0.0))  # before a draw's cut the package has not started: no lag
            R.add_q(
                name,
                label,
                combo,
                x,
                q,
                "months",
                d.shape[0],
                src + f" [columns {np.nonzero(sel)[0].min()}..{np.nonzero(sel)[0].max()} at the {side} instant; NaN before the draw's cut read as 0]",
                extra=[f"share of draws past their cut {v:.3f}" + ("" if key != "delay_china_installed" else "; data file only") for v in started.mean(axis=0)],
            )
            if main_:
                band(a, x, q, col)
                end_label(a, x[-1], q["p50"][-1], f"{q['p50'][-1]:.1f}", col, dy=6)
            elif side == "west":
                a.plot(x, q["p50"], color=col, lw=1.6, zorder=4)
        a.spines["bottom"].set_position(("data", 0))  # the zero line is the axis (no doubled rule)
        a.tick_params(axis="x", pad=14)
    axes[0].set_ylabel("months", color=C.GRAPHITE, fontsize=10)
    finish(fig, axes, out, "G2")
    R.write(out / "G2_data.csv")


def multiple(E, combo, basis="primary"):
    """Per-draw US / China installed multiple of combo, on the primary basis or a grid basis."""
    if basis == "primary":
        cn, s_cn, us, s_us, _b = E.cn(combo)
    else:
        us, s_us = E.us(combo)
        cn, s_cn = E.china(combo, basis)
    return us / cn, f"({s_us}) / ({s_cn}), per draw"


def G3(E: Export, out: Path, stub: bool):
    """US / China installed multiple at year-ends end-2026 .. end-2030 (CTS Fig 13, installed panel). Panel 1: no new controls with
    CTS's no-new-controls points; then one panel per package with CTS's targeted / comprehensive points."""
    R, pts = Rows("G3"), cts_points()
    ye = [i for i, d in enumerate(E.cn_dates) if abs(d - round(d)) < 1e-9]
    x = E.cn_dates[ye]
    m0, s0 = multiple(E, NNC)
    q0 = qs(m0[:, ye])
    c_nnc = cts(pts, "G1-NNC-XI")
    o26 = R.d("our US/China multiple at end-2026, no new controls (median per draw)", float(q0["p50"][0]), "G3_data no new controls end-2026 p50")
    o30 = R.d("our US/China multiple at end-2030, no new controls (median per draw)", float(q0["p50"][-1]), "G3_data no new controls end-2030 p50")
    c30 = R.d("CTS installed multiple at end-2030, no new controls", c_nnc[-1][1], f"CTS_POINTS {c_nnc[-1][4]['point_id']}")
    panels = [(NNC, "No new controls")] + E.pk_all()
    fig, axes = frame(
        f"No new controls: our US lead widens to {o30:.0f}×, CTS's narrows to {c30:.0f}×",
        "US installed AI compute ÷ China's, per draw, at year-end (x ticks); log; median, band 80%.\n"
        + ("China on CTS's all-chips basis" if E.has_all(NNC) else cn_basis(E))
        + ". Packages: reallocation: none; retaliation: TC.\n"
        "Muted: our no-new-controls path; red: the package. CTS (hollow): ○ no new controls, ◇ targeted, □ comprehensive.",
        SRC_CTS + ", Figure 13 data and Tables G1-G3",
        1,
        len(panels),
        stub=stub,
        right=0.925,
        wspace=0.28,
    )
    for a, (combo, name) in zip(axes, panels):
        band(a, x, q0, C.MUTED, alpha=0.22, lw=2.2)
        R.add_q(name, "ours, no new controls", NNC, x, q0, "x", m0.shape[0], s0)
        if combo == NNC:
            cts_pts(a, c_nnc)
            end_label(a, x[-1], q0["p50"][-1], f"{q0['p50'][-1]:.0f}×", C.GRAPHITE, dy=6)
            if E.has_mig():
                mm, sm = multiple(E.mig, NNC, "ae")
                R.add_q(
                    name,
                    "ours, no new controls, CTS rental assumption (m064, canonical basis; not plotted, G6 only)",
                    MIG,
                    x,
                    qs(mm[:, ye]),
                    "x",
                    mm.shape[0],
                    sm,
                    extra="data file only",
                )
        else:
            m, s_ = multiple(E, combo)
            q = qs(m[:, ye])
            band(a, x, q, C.RED)
            R.add_q(name, f"ours, {name}", combo, x, q, "x", m.shape[0], s_)
            R.d(f"our US/China multiple at end-2030, {name} (median per draw)", float(q["p50"][-1]), f"G3_data {name} end-2030 p50")
            end_label(a, x[-1], q["p50"][-1], f"{q['p50'][-1]:.0f}×", C.RED, dy=-40)
            cts_pts(a, [t for t in cts(pts, "G2-TGT-XI") if t[0] > 2027.0 + 1e-9], dx=-0.09, size=6)  # end-2026 is 11× in all three CTS scenarios: one marker
            cts_pts(a, cts(pts, "G3-CMP-XI"), dx=0.09)
        log_y(a, "{:,.0f}×")
        a.set_ylim(4, 200)
        year_axis(a, 2027.0, 2031.0)
        ptitle(a, name)
    axes[0].set_ylabel("US ÷ China", color=C.GRAPHITE, fontsize=10)
    for p in ("G1-NNC-XI", "G2-TGT-XI", "G3-CMP-XI"):
        for xx, med, lo, hi, r in cts(pts, p):
            R.add_pt("CTS", "CTS installed multiple", r["scenario"], xx, "x", med, lo, hi, source=f"CTS_POINTS {r['point_id']} (p{r['page']})")
    for combo, name in [(NNC, "No new controls")] + [p for p in PKG.items() if E.has_pkg(p[0])]:
        mg, sg = multiple(E, combo, "ae")
        R.add_q(
            name,
            "ours, multiple on " + E.ae_label(),
            combo,
            x,
            qs(mg[:, ye]),
            "x",
            mg.shape[0],
            sg,
            extra="data file only",
        )
        mf, sf = multiple(E, combo, "full")
        R.add_q(name, "ours, multiple on China full installed (incl. rented abroad)", combo, x, qs(mf[:, ye]), "x", mf.shape[0], sf, extra="data file only")
    finish(fig, axes, out, "G3")
    R.write(out / "G3_data.csv")


def lead_years(cn, us, dates, t_idx):
    """Per draw: years from date t until China's installed (its own path in this draw) first reaches the US's installed at t,
    log-linear between quarters. 0 if China is already at or above it; inf if not reached by the last date (end-2030)."""
    tgt = us[:, t_idx]
    out = np.full(cn.shape[0], np.inf)
    for i in range(cn.shape[0]):
        p = cn[i, t_idx:]
        hit = np.nonzero(p >= tgt[i])[0]
        if hit.size == 0:
            continue
        j = hit[0]
        if j == 0:
            out[i] = 0.0
            continue
        y0, y1 = np.log(p[j - 1]), np.log(p[j])
        f = (np.log(tgt[i]) - y0) / (y1 - y0) if y1 > y0 else 1.0
        out[i] = (dates[t_idx + j - 1] + f * (dates[t_idx + j] - dates[t_idx + j - 1])) - dates[t_idx]
    return out


def years_behind(c, us_path, us_dates, t):
    """Per draw: lag = t - s, where s is the date at which the US path first reached China's level c at t (log-linear between
    points), searched over US dates <= t. 0 if China is at or above the US at t; inf if c is below the earliest US point
    (behind by more than t - that date). Returns (lag, s)."""
    k = int(np.searchsorted(us_dates, t + 1e-9))  # US points up to and including t
    U, D = us_path[:, :k], us_dates[:k]
    lag, at = np.full(len(c), np.inf), np.full(len(c), np.nan)
    for i in range(len(c)):
        u = U[i]
        if c[i] >= u[-1]:
            lag[i], at[i] = 0.0, t
            continue
        if c[i] < u[0]:
            continue
        j = int(np.nonzero(u > c[i])[0][0])  # first US point above China's level; u[j-1] <= c < u[j]
        y0, y1 = np.log(u[j - 1]), np.log(u[j])
        f = (np.log(c[i]) - y0) / (y1 - y0) if y1 > y0 else 1.0
        at[i] = D[j - 1] + f * (D[j] - D[j - 1])
        lag[i] = t - at[i]
    return lag, at


def G4(E: Export, out: Path, stub: bool):
    """Years behind: at each year-end t, per draw, how many years earlier the US had China's installed level at t.
    US path: CTS's US history at end-2023/24/25 (Tables A14/A11/A8 medians, the same for every draw), then ours from end-2026."""
    R, pts = Rows("G4"), cts_points()
    hist = [(xx, m) for xx, m, lo, hi, r in cts(pts, "HIST-US") if xx < 2027.0 - 1e-9]  # end-2023 .. end-2025 (x = year + 1)
    hist_src = "; ".join(f"CTS_POINTS {r['point_id']} (p{r['page']})" for xx, m, lo, hi, r in cts(pts, "HIST-US") if xx < 2027.0 - 1e-9)
    t0 = min(xx for xx, _ in hist)
    res = {}
    panels = [(NNC, "No new controls")] + E.pk_all()
    for combo, _n in panels:
        cn, s_cn, us, s_us, _b = E.cn(combo)
        dates = E.cn_dates
        ud = np.concatenate([[xx for xx, _ in hist], dates])
        up = np.concatenate([np.tile([m for _, m in hist], (us.shape[0], 1)), us], axis=1)
        ye = [i for i, d in enumerate(dates) if abs(d - round(d)) < 1e-9]
        res[combo] = [(dates[t],) + years_behind(cn[:, t], up, ud, dates[t]) for t in ye]
        res[combo + "#src"] = (s_cn, s_us)
    med = {c: [float(np.median(L)) for _, L, _ in v] for c, v in res.items() if "#" not in c}
    last = {c: m[-1] for c, m in med.items()}
    first = float(np.median(res[NNC][0][1]))
    nm = dict(panels)
    R.d("years behind at end-2026, no new controls (median per draw)", first, "G4_data no new controls end-2026 p50")
    for c, v in last.items():
        R.d(f"years behind at end-2030, {nm[c]} (median per draw)", v, f"G4_data {nm[c]} end-2030 p50")
    dl = sorted(v - last[NNC] for c, v in last.items() if c != NNC)
    for c, v in last.items():
        if c != NNC:
            R.d(f"years added by {nm[c]} at end-2030 (difference of medians)", v - last[NNC], "package p50 - no new controls p50")
    fig, axes = frame(
        f"China slips from {first:.1f} to {last[NNC]:.1f} years behind by 2030; controls add {dl[0]:.1f}-{dl[-1]:.1f}",
        "Years behind: how many years earlier the US had China's installed compute at each year-end (x ticks), per draw;\n"
        "median, whisker 80%. US before end-2026: CTS's history medians (Tables A5-A14); from end-2026: ours.\n"
        + ("China on CTS's all-chips basis" if E.has_all(NNC) else cn_basis(E))
        + ", excl. rented abroad. Packages: reallocation: none; retaliation: TC.",
        SRC_CTS + ", Tables A5-A14",
        1,
        len(panels),
        stub=stub,
        right=0.925,
        wspace=0.22,
    )
    for a, (combo, name) in zip(axes, panels):
        ptitle(a, name, C.INK)
        year_axis(a, 2027.0, 2031.0)
        if combo not in res:
            a.text(0.5, 0.5, "not in\nthis export", transform=a.transAxes, ha="center", color=C.GRAPHITE)
            continue
        s_cn, s_us = res[combo + "#src"]
        col = C.MUTED if combo == NNC else C.RED
        dot = C.GRAPHITE if combo == NNC else C.RED
        for x, L, at in res[combo]:
            cap = x - t0
            cens = float(np.mean(~np.isfinite(L)))
            hist_share = float(np.mean(np.isfinite(at) & (at < 2027.0 - 1e-9)))
            srt = np.sort(L)
            qv = {k: srt[min(int(np.floor(p / 100 * (len(srt) - 1) + 0.5)), len(srt) - 1)] for k, p in zip(("p05", "p10", "p50", "p90", "p95"), PCT)}
            R.add_q(
                name,
                "years behind (inf = behind by more than t - end-2023)",
                combo,
                [x],
                {k: [v] for k, v in qv.items()},
                "years",
                len(L),
                f"years_behind({s_cn}; US: {hist_src} then {s_us})",
                extra=f"share behind by more than {cap:.0f} years (China below the US's end-2023 level) {cens:.3f}; "
                f"share whose crossing falls in the US history from CTS (before end-2026) {hist_share:.3f}",
            )
            lo = qv["p10"] if np.isfinite(qv["p10"]) else cap
            hi = qv["p90"] if np.isfinite(qv["p90"]) else cap
            a.vlines(x, lo, hi, color=col, lw=2.2, alpha=0.55)
            if np.isfinite(qv["p50"]):
                a.plot(x, qv["p50"], "o", color=dot, ms=8, zorder=5)
            else:
                a.plot(x, cap, marker="^", color=col, ms=9, mfc=C.CREAM, mew=2, zorder=5)
            if cens > 0.005:
                a.hlines(cap, x - 0.28, x + 0.28, color=C.MUTED, lw=1.4, ls=(0, (2, 2)))
                a.annotate(
                    f">{cap:.0f}y: {cens:.0%}",
                    xy=(x, cap),
                    xytext=(0, 6),
                    textcoords="offset points",
                    ha="center",
                    va="bottom",
                    fontsize=8.5,
                    color=C.GRAPHITE,
                    annotation_clip=False,
                )
        m = med[combo]
        a.plot([x for x, _, _ in res[combo]], m, color=col, lw=1.4, alpha=0.6, zorder=4)
        a.annotate(
            f"{m[-1]:.1f}",
            xy=(res[combo][-1][0], m[-1]),
            xytext=(-10, 12),
            textcoords="offset points",
            color=dot,
            fontsize=10,
            fontweight="bold",
            va="bottom",
            ha="right",
        )
        a.set_ylim(1, 5.6)
        a.set_yticks([2, 3, 4, 5])
    axes[0].set_ylabel("years behind", color=C.GRAPHITE, fontsize=10)
    finish(fig, axes, out, "G4")
    R.write(out / "G4_data.csv")
    # forward measure kept for one caption sentence (data file only)
    t26 = [i for i, d in enumerate(E.cn_dates) if abs(d - 2027.0) < 1e-9][0]
    L0 = res[NNC][-1][1]
    for c, n in panels:
        if c != NNC:  # the per-draw paired difference beside the difference of medians
            R.d(
                f"years added by {n} at end-2030, median of the per-draw paired difference",
                float(np.median(res[c][-1][1] - L0)),
                "median over draws of (package years behind - no-new-controls years behind) at end-2030, same draw",
            )
    for c, n in panels:
        cn, s_cn, us, s_us, _b = E.cn(c)
        R.d(
            f"share of draws where China does not reach the US's end-2026 level by end-2030, {n}",
            float(np.mean(~np.isfinite(lead_years(cn, us, E.cn_dates, t26)))),
            "lead_years forward measure, share inf (export qx-all)",
        )
    R.write(out / "G4_data.csv")


def independence():
    """comparison.csv's independence flag per row id."""
    return {r["row_id"]: r["independent"] for r in csv.DictReader(open(comparison_csv(), encoding="utf-8"))}


def G5(E: Export, out: Path, stub: bool):
    """Ours vs CTS by year, no new controls, in B300e: China installed, US installed, China's chips made in China (installed)."""
    R, pts, ind = Rows("G5"), cts_points(), independence()
    _X = E.allx if E.has_all(NNC) else E
    _flow = _X.arr(NNC, "china_added_q_domestic_baseline") is not None
    fig, axes = frame(
        "Our China is a quarter of CTS's by 2030;\nthe US path matches because it uses CTS's sales inputs",
        "No new controls; M B300e (log); ours: median, band 80%; CTS (hollow ○): medians with their 80% intervals.\n"
        + ("Left, centre: installed at year-end (x ticks). Right: AI chips made in China during the year.\n" if _flow else "")
        + ("China on CTS's all-chips basis" if E.has_all(NNC) else cn_basis(E))
        + "; no new controls, so no retaliation and no reallocation.",
        SRC_CTS + (", Tables G1, G4, A5-A14, Figure 5" if _flow else ", Tables G1, A5-A14"),
        1,
        3,
        sharey=False,
        stub=stub,
        right=0.95,
    )
    ye = [i for i, d in enumerate(E.cn_dates) if abs(d - round(d)) < 1e-9]
    x = E.cn_dates[ye]
    cn, s_cn, us, s_us, basis = E.cn(NNC)
    X = E.allx if E.has_all(NNC) else E
    dom, s_dom = X.china_src(NNC, "domestic")
    flow = X.arr(NNC, "china_added_q_domestic_baseline")  # annual domestic output where the export carries it
    panels = [("China installed (excl. rented abroad)", cn, s_cn, C.RED, "G1-NNC-CN", "D2"), ("US installed", us, s_us, C.BLUE, "G1-NNC-US", "W1")]
    if flow is None:
        panels.append(("China: chips made in China, installed", dom, s_dom, C.RED, "G1-NNC-AB", "D1"))
    for a, (name, arr, src, col, pid, row) in zip(axes, panels):
        q = {k: v / HB for k, v in qs(arr[:, ye]).items()}
        band(a, x, q, col)
        R.add_q(name, "ours", NNC, x, q, "M B300e", arr.shape[0], src + " / 2.52653")
        ca, s_ca = E.china_all()
        if pid == "G1-NNC-CN" and ca is not None and not E.has_all(NNC):
            qa = {k: v / HB for k, v in qs(ca[:, ye]).items()}
            a.plot(x, qa["p50"], color=C.GRAPHITE, lw=1.6, ls=(0, (1, 1.6)), zorder=4)
            a.annotate(
                "dotted: all chips,\nCTS scope",
                xy=(x[1], qa["p50"][1]),
                xytext=(0, 10),
                textcoords="offset points",
                color=C.GRAPHITE,
                fontsize=9,
                fontweight="bold",
                ha="center",
                va="bottom",
            )
            R.add_q(name, "ours, all chips in CTS's scope (stock_def all)", NNC, x, qa, "M B300e", ca.shape[0], s_ca + " / 2.52653")
        c = [(xx, m / HB, lo / HB, hi / HB, r) for xx, m, lo, hi, r in cts(pts, pid)]
        cts_pts(a, c)
        R.d(f"{name}: ours / CTS at end-2030 (medians)", float(q["p50"][-1]) / c[-1][1], f"G5_data {name} end-2030 p50 / CTS_POINTS {c[-1][4]['point_id']}")
        for xx, m, lo, hi, r in c:
            R.add_pt(name, "CTS", r["scenario"], xx, "M B300e", m, lo, hi, source=f"CTS_POINTS {r['point_id']} (p{r['page']})")
        log_y(a, "{:,.0f}")
        year_axis(a, 2027.0, 2031.0)
        tag = {"no": "not independent of CTS", "partly": "partly independent of CTS", "yes": "independent of CTS"}[ind[row]]
        ptitle(a, name)
        a.annotate(
            f"{tag} (comparison {row})",
            xy=(0, 1.0),
            xycoords="axes fraction",
            xytext=(0, -2),
            textcoords="offset points",
            fontsize=9.5,
            color=C.GRAPHITE,
            va="top",
        )
    if flow is not None:
        a, name, col = axes[2], "China: made-in-China output", C.RED
        labs = X.m["columns"]["china_flow"]["labels"]  # during-YYYYQn, index j
        yrs = sorted({int(l.split("-")[1][:4]) for l in labs[: flow.shape[1]]})
        yrs = [y for y in yrs if sum(l.startswith(f"during-{y}Q") for l in labs[: flow.shape[1]]) == 4 and y <= 2030]
        ann = np.stack([flow[:, [j for j, l in enumerate(labs[: flow.shape[1]]) if l.startswith(f"during-{y}Q")]].sum(axis=1) for y in yrs], axis=1)
        xf = np.array(yrs, float) + 1.0
        q = {k: v / HB for k, v in qs(ann).items()}
        band(a, xf, q, col)
        R.add_q(
            name,
            "ours, domestic chips added in the year (sum of the year's four quarters)",
            NNC,
            xf,
            q,
            "M B300e",
            ann.shape[0],
            f"[{X.m.get('run_id')}] baseline/china_added_q_domestic_baseline summed by calendar year / 2.52653",
        )
        c = [(xx, m / HB, lo / HB, hi / HB, r) for pre in ("F5-MIC", "G4-NNC-MIC") for xx, m, lo, hi, r in cts(pts, pre)]
        cts_pts(a, [t for t in c if t[0] >= 2027.0])
        R.d("our domestic output in 2030 / CTS's (medians)", float(q["p50"][-1]) / c[-1][1], f"G5 output 2030 p50 / CTS_POINTS {c[-1][4]['point_id']}")
        for xx, m, lo, hi, r in c:
            R.add_pt(
                name,
                "CTS",
                r["scenario"],
                xx,
                "M B300e",
                m,
                lo,
                hi,
                source=f"CTS_POINTS {r['point_id']} (p{r['page']})",
                extra="" if xx >= 2027.0 else "data file only (before the model's start)",
            )
        log_y(a)
        year_axis(a, 2027.0, 2031.0)
        ptitle(a, name)
        tag = {"no": "not independent of CTS", "partly": "partly independent of CTS", "yes": "independent of CTS"}[ind["D1"]]
        a.annotate(
            f"{tag} (comparison D1)",
            xy=(0, 1.0),
            xycoords="axes fraction",
            xytext=(0, -2),
            textcoords="offset points",
            fontsize=9.5,
            color=C.GRAPHITE,
            va="top",
        )
        R.add_q(
            "China: chips made in China, installed",
            "ours, domestic stock (panel replaced by output)",
            NNC,
            x,
            {k: v / HB for k, v in qs(dom[:, ye]).items()},
            "M B300e",
            dom.shape[0],
            s_dom + " / 2.52653",
            extra="data file only",
        )
    axes[0].set_ylabel("M B300e", color=C.GRAPHITE, fontsize=10)
    gb, sgb = E.china(NNC)
    R.add_q(
        "China installed (excl. rented abroad)",
        "ours, " + E.ae_label(),
        NNC,
        x,
        {k: v / HB for k, v in qs(gb[:, ye]).items()},
        "M B300e",
        gb.shape[0],
        sgb + " / 2.52653",
        extra="data file only",
    )
    f_, sf = E.china(NNC, "full")
    R.add_q(
        "China installed (excl. rented abroad)",
        "ours, full installed incl. rented abroad",
        NNC,
        x,
        {k: v / HB for k, v in qs(f_[:, ye]).items()},
        "M B300e",
        f_.shape[0],
        sf + " / 2.52653",
        extra="data file only",
    )
    finish(fig, axes, out, "G5")
    R.write(out / "G5_data.csv")


STATE_NAMES = {
    "fadeall": "Fab runs all calibrations",
    "fadenone": "Fab runs none",
    "couplingO": "Fab loses reference re-anchoring",
    "partsdry": "No spare-parts supply",
}
NAMED_NICE = {
    "(headline) realloc_none": "Headline",
    "both all": "Fab runs all calibrations",
    "both none": "Fab runs none",
    "coupling-O (golden-tool re-anchoring lost)": "Fab loses reference\nre-anchoring",
    "parts_dry": "No spare-parts supply",
}


def _delay_path(X, combo, sel):
    d, cut, src = X.delay(combo)
    d = d[:, sel]
    started = np.isfinite(d)
    return qs(np.where(started, d, 0.0)), d.shape[0], src, started


def G6(E: Export, out: Path, stub: bool):
    """Servicing-fade / parts states and US-site migration beside the headline (MATCH S.4281, China less West).
    With --states (one export run per state, canonical basis): every state by calendar quarter to end-2030, one panel
    each, headline beside it. Without: the release's named states (horizons from each draw's cut) plus the migration time path."""
    R = Rows("G6")
    cols = E.m["columns"]["delay"]
    xc = np.array([dec(v) for v in cols["china_instant"]])
    sel = (xc >= 2027.25 - 1e-9) & (xc <= 2031.0 + 1e-9)
    x = xc[sel]
    qh, nh, sh, sth = _delay_path(E, HEAD, sel)
    h30 = R.d("headline (S.4281, m = 0) China-less-West delay at end-2030, median", float(qh["p50"][-1]), "relative_installed[:, 16], canonical export")
    paths = []
    for X in E.states:
        tag = X.root.name.rsplit("-", 1)[-1]
        if X.has(HEAD, "relative_installed"):
            paths.append((STATE_NAMES.get(tag, tag), X))
    mig_ok = E.has_mig() and E.mig.has(HEAD, "relative_installed")
    if mig_ok:
        paths.append(("US-site migration (m = 0.64)", E.mig))
    if E.states:
        shifts = {}
        for name, X in paths:
            q, n, src, st = _delay_path(X, HEAD, sel)
            shifts[name] = R.d(
                f"{name}: end-2030 delay minus the headline's (difference of medians)",
                float(q["p50"][-1]) - h30,
                f"[{X.rid(HEAD)}] relative_installed[:, 16] p50 - headline p50",
            )
        up = max(shifts, key=lambda k: abs(shifts[k]))
        v = shifts[up]
        nxt = max((k for k in shifts if k != up), key=lambda k: abs(shifts[k])) if len(shifts) > 1 else None
        PH = {
            "Fab runs all calibrations": "fab running all calibrations",
            "Fab runs none": "fab running none",
            "Fab loses reference re-anchoring": "losing reference re-anchoring",
            "No spare-parts supply": "no spare-parts supply",
            "US-site migration (m = 0.64)": "US-site migration",
        }
        title = f"End-2030: {PH.get(up, up)} {'adds' if v > 0 else 'cuts'} {abs(v):.1f} months" + (
            f"; {PH.get(nxt, nxt)} {'adds' if shifts[nxt] > 0 else 'cuts'} {abs(shifts[nxt]):.1f}" if nxt else ""
        )
        nc = 3 if len(paths) > 4 else (2 if len(paths) == 4 else len(paths))
        nr = int(np.ceil(len(paths) / nc))
        fig, axes = frame(
            title,
            "MATCH S.4281, China-less-West delay in months, by calendar quarter (x ticks at year-end); median, band 80%.\n"
            "Red: the headline; graphite dashed: the state. Each state is its own export run; none is blended into the headline.\n"
            "Headline and every state: reallocation: none; retaliation: TC; each panel changes one other setting.",
            SRC_MODEL + " (state exports, canonical basis)",
            nr,
            nc,
            stub=stub,
            right=0.96,
            hspace=0.6,
        )
        for a, (name, X) in zip(axes, paths):
            q, n, src, st = _delay_path(X, HEAD, sel)
            band(a, x, qh, C.RED)
            a.fill_between(x, q["p10"], q["p90"], color=C.GRAPHITE, alpha=0.10, lw=0)
            a.plot(x, q["p50"], color=C.GRAPHITE, lw=2.2, ls=(0, (4, 2)), zorder=4)
            up_ = q["p50"][-1] >= h30
            for val, col_, hi in ((q["p50"][-1], C.GRAPHITE, up_), (h30, C.RED, not up_)):
                a.annotate(
                    f"{val:.1f}",
                    xy=(x[-1], val),
                    xytext=(7, 3 if hi else -3),
                    textcoords="offset points",
                    color=col_,
                    fontsize=10,
                    fontweight="bold",
                    ha="left",
                    va="bottom" if hi else "top",
                )
            R.add_q(
                name,
                "state",
                HEAD,
                x,
                q,
                "months",
                n,
                src + " [China instant; NaN before the draw's cut read as 0]",
                extra=[f"share of draws past their cut {v:.3f}" for v in st.mean(axis=0)],
            )
            R.add_q(name, "headline (m = 0, no state)", HEAD, x, qh, "months", nh, sh + " [China instant; NaN before the draw's cut read as 0]")
            a.spines["bottom"].set_position(("data", 0))  # the zero line is the axis (no doubled rule)
            a.tick_params(axis="x", pad=14)
            year_axis(a, 2027.0, 2031.0)
            a.set_xlim(right=2031.45)  # room for the end labels; no data past end-2030
            ptitle(a, name)
            if name.startswith("US-site migration"):  # CTS's own migration assumption, marked
                a.text(
                    0.09,
                    0.99,
                    "Dashed = CTS's own assumption: the Nov 2026\nrule nets ~1/5 of rented compute (CTS p. 53),\ni.e. m = 1 - 0.2/0.55 = 0.64 at our reach",
                    transform=a.transAxes,
                    fontsize=9,
                    color=C.INK,
                    fontweight="bold",
                    va="top",
                    ha="left",
                )
        for a in axes[len(paths) :]:
            a.axis("off")
            a.text(
                0.0,
                0.85,
                "CTS models no servicing fade. Its tool and\nservicing bans keep 93%, 73%, 49% and 31%\nof China's median AI-chip output in 2027-30\n(CTS p. 119): an output share under its\ncomprehensive case, not a delay under\nS.4281, so it is not plotted here.",
                transform=a.transAxes,
                fontsize=10,
                color=C.GRAPHITE,
                va="top",
                ha="left",
            )
        axes[0].set_ylabel("months", color=C.GRAPHITE, fontsize=10)
        finish(fig, axes, out, "G6")
        R.write(out / "G6_data.csv")
        return
    # without --states: named states (cut-relative horizons) + the migration time path
    rows = [r for r in csv.DictReader(open(NAMED, encoding="utf-8")) if r["side"] == "relative" and r["q"] in ("q8", "q16")]
    HZ = {"q8": "2 years after controls bite (draw's own start)", "q16": "4 years after controls bite (draw's own start)"}
    fig, axes = frame(
        "Named states beside the headline; none is blended into it",
        "MATCH S.4281, China-less-West delay, months. Left: named states, hollow 2 and filled 4 years after controls bite\n"
        "(own start), median, whisker p05-p95. Right: by calendar quarter (x ticks at year-end), median, band 80%;\n"
        "m = share of the rental compute the rule removes that moves to US sites.",
        SRC_MODEL + " (results/named_states.csv" + ("; m = 0.64: export qx-m064)" if mig_ok else ")"),
        1,
        2,
        sharey=False,
        stub=stub,
        right=0.96,
        wspace=0.42,
        left=0.19,
    )
    head = [r for r in rows if r["family"] == "headline"]
    a = axes[0]
    states = [("(headline) realloc_none", head)] + [
        (s_, [r for r in rows if r["family"] == "fade" and r["state"] == s_]) for s_ in dict.fromkeys(r["state"] for r in rows if r["family"] == "fade")
    ]
    for i, (st, rr) in enumerate(states):
        col = C.RED if i == 0 else C.GRAPHITE
        for r in rr:
            y = i + (0.13 if r["q"] == "q8" else -0.13)
            a.hlines(y, float(r["p05"]), float(r["p95"]), color=col, lw=1.6, alpha=0.45)
            a.plot(float(r["p50"]), y, "o", ms=7, color=col, mfc=C.CREAM if r["q"] == "q8" else col, mew=1.8, zorder=5)
            R.rows.append(
                dict(
                    figure="G6",
                    panel="Servicing fade",
                    series=NAMED_NICE.get(st, st).replace("\n", " "),
                    combo=r["combo"],
                    date=HZ[r["q"]],
                    date_decimal="",
                    unit="months",
                    p05=r["p05"],
                    p10="",
                    p50=r["p50"],
                    p90="",
                    p95=r["p95"],
                    n_draws="",
                    extra=f"{r['grid_run']}; horizon counted from each draw's own cut; side relative",
                    source=f"named_states.csv {r['combo']} relative {r['q']}",
                )
            )
    h16 = float([r for r in head if r["q"] == "q16"][0]["p50"])
    for st, rr in states[1:]:
        v = float([r for r in rr if r["q"] == "q16"][0]["p50"])
        R.d(
            f"{NAMED_NICE.get(st, st).replace(chr(10), ' ')}: q16 delay minus the headline's (named states, difference of medians)",
            v - h16,
            "named_states.csv relative q16 p50 - headline q16 p50",
        )
    a.set_yticks(range(len(states)))
    a.set_yticklabels([NAMED_NICE.get(st, st) for st, _ in states], fontsize=10.5)
    a.get_yticklabels()[0].set_color(C.RED)
    a.grid(axis="y", visible=False)
    a.grid(axis="x")
    a.axvline(0, color=C.INK, lw=1.2)
    a.set_xlabel("months (2 and 4 years after controls bite)", color=C.GRAPHITE, fontsize=10)
    a.set_ylim(-0.6, len(states) - 0.4)
    ptitle(a, "Servicing fade and parts")
    if mig_ok:
        a = axes[1]
        ptitle(a, "US-site migration (m = 0 vs 0.64)")
        year_axis(a, 2027.0, 2031.0)
        band(a, x, qh, C.RED)
        q, n, src, st = _delay_path(E.mig, HEAD, sel)
        a.fill_between(x, q["p10"], q["p90"], color=C.GRAPHITE, alpha=0.10, lw=0)
        a.plot(x, q["p50"], color=C.GRAPHITE, lw=2.2, ls=(0, (4, 2)), zorder=4)
        end_label(a, x[-1], h30, f"m = 0 (our default) {h30:.1f}", C.RED, dy=14, size=9)
        a.annotate(
            f"dashed: m = 0.64, CTS's assumption {q['p50'][-1]:.1f}\n(rule nets ~1/5 of rented compute,\nCTS p. 53; m = 1 - 0.2/0.55)",
            xy=(2027.15, 0.42 * a.get_ylim()[1]),
            color=C.INK,
            fontsize=9,
            fontweight="bold",
            ha="left",
            va="center",
        )
        R.add_q("US-site migration (time path)", "m = 0 (our default)", HEAD, x, qh, "months", nh, sh + " [China instant; NaN before cut = 0]")
        R.add_q(
            "US-site migration (time path)",
            "m = 0.64 (CTS-implied)",
            HEAD,
            x,
            q,
            "months",
            n,
            src + " [China instant; NaN before cut = 0]",
            extra=[f"share of draws past their cut {v:.3f}" for v in st.mean(axis=0)],
        )
        R.d(
            "US-site migration m = 0.64: end-2030 delay minus the headline's (difference of medians)",
            float(q["p50"][-1]) - h30,
            "qx-m064 relative_installed[:, 16] p50 - canonical p50",
        )
        a.spines["bottom"].set_position(("data", 0))  # the zero line is the axis (no doubled rule)
        a.tick_params(axis="x", pad=14)
        a.set_ylabel("months, China less West", color=C.GRAPHITE, fontsize=10, labelpad=10)
    finish(fig, axes, out, "G6")
    R.write(out / "G6_data.csv")


def G7(E: Export, out: Path, stub: bool):
    """US installed under the two sales bases, end-2026 .. end-2030, against CTS's 16M B300e and its Table G1 path."""
    P1090 = EUNDO_P1090.exists()  # p10-p90 whiskers when the level re-run (eundo_p10p90.py) exists; else p05-p95
    EUNDO_W, WLO, WHI, WTXT = (EUNDO_P1090, "p10", "p90", "80%") if P1090 else (EUNDO, "p05", "p95", "p05-p95")
    R, pts = Rows("G7"), cts_points()
    ye = [i for i, d in enumerate(E.cn_dates) if abs(d - round(d)) < 1e-9]
    us0, _s = E.us(NNC)
    ev0 = {r["q"]: float(r["old_p50"]) for r in csv.DictReader(open(EUNDO)) if r["region"] == "us" and r["unit"] == "M H100e"}
    i26 = float(np.median(us0[:, ye[0]]))
    p26 = ev0.get("installed_end2026", float("nan"))
    R.d("US installed end-2026, basis (ii) in force, median, M H100e", i26, "G7_data in force end-2026 p50")
    R.d("US installed end-2026, basis (i) NVIDIA-primary PX1, median, M H100e", p26, "EUNDO_EFFECT.csv us installed_end2026 old_p50")
    R.d("CTS US installed end-2026, M H100e (16M B300e x 2.52653)", 16 * HB, "CTS_POINTS 16M B300e x h100e_per_b300e")
    fig, axes = frame(
        f"End-2026 US: {i26:.0f}M H100e in force, {p26:.0f}M NVIDIA-primary; CTS {16 * HB:.0f}M",
        "US installed AI compute at year-end (x ticks), M H100e (log; right: M B300e); no new controls; median, band 80%.\n"
        f"Filled hexagons: NVIDIA-primary basis (PX1), end-2026 and end-2027 only, whisker {WTXT}. CTS: hollow ○.\n"
        "West core only, no new controls: no retaliation or reallocation applies (both follow new controls).",
        SRC_CTS + ", Data for Figure 7, Table G1",
        1,
        1,
        stub=stub,
        right=0.86,
    )
    a = axes[0]
    ye = [i for i, d in enumerate(E.cn_dates) if abs(d - round(d)) < 1e-9]
    x = E.cn_dates[ye]
    us, s_us = E.us(NNC)
    q = qs(us[:, ye])
    band(a, x, q, C.BLUE)
    end_label(a, x[-1], q["p50"][-1], "(ii) TrendForce via CTS\nTable A38 (in force)", C.BLUE, size=9.5)
    R.add_q("US", "(ii) TrendForce via CTS Table A38 (in force)", NNC, x, q, "M H100e", us.shape[0], s_us)
    ev = [r for r in csv.DictReader(open(EUNDO_W)) if r["region"] == "us" and r["unit"] == "M H100e" and r["q"] in ("installed_end2026", "installed_2027Q4")]
    for r in ev:
        xx = 2027.0 if r["q"] == "installed_end2026" else 2028.0
        a.vlines(xx, float(r[f"old_{WLO}"]), float(r[f"old_{WHI}"]), color=C.GRAPHITE, lw=1.6, alpha=0.6)
        a.plot(xx, float(r["old_p50"]), "H", color=C.GRAPHITE, ms=8, zorder=6)
        if P1090:
            R.add_pt(
                "US",
                "(i) NVIDIA-primary (PX1)",
                "M x TC lead slice, west core",
                xx,
                "M H100e",
                r["old_p50"],
                r["old_p10"],
                r["old_p90"],
                source=f"EUNDO_LEVELS_P10P90.csv region us {r['q']} old_* (sales rows of 42e3ce37)",
            )
        else:
            R.add_pt(
                "US",
                "(i) NVIDIA-primary (PX1)",
                "M x TC lead slice, west core",
                xx,
                "M H100e",
                r["old_p50"],
                source=f"EUNDO_EFFECT.csv region us {r['q']} old_* (sales rows of 42e3ce37)",
                extra=f"p05 {r['old_p05']}; p95 {r['old_p95']}",
            )
    if ev:
        a.annotate(
            "(i) NVIDIA-primary (PX1)",
            xy=(2027.93, float([r for r in ev if r["q"] == "installed_2027Q4"][0]["old_p50"])),
            xytext=(14, -22),
            textcoords="offset points",
            color=C.GRAPHITE,
            fontweight="bold",
            fontsize=10,
            ha="left",
            va="top",
        )
    c = cts(pts, "G1-NNC-US")
    cts_pts(a, c, dx=0.09)
    for xx, m, lo, hi, r in c:
        R.add_pt("US", "CTS US installed", r["scenario"], xx, "M H100e", m, lo, hi, source=f"CTS_POINTS {r['point_id']} (p{r['page']})")
    a.hlines(16 * HB, 2027.0 - 0.17, 2027.0 - 0.05, color=CTS_C, lw=2.2, zorder=5)  # end-2026 point only
    a.text(2027.3, 22.5, "Dash at end-2026: CTS's 16M B300e (40.4M H100e)", fontsize=10, color=C.GRAPHITE, ha="left", va="center")
    log_y(a)
    b300e_axis(a)
    year_axis(a, 2027.0, 2031.0)
    a.set_ylabel("M H100e", color=C.GRAPHITE, fontsize=10)
    finish(fig, axes, out, "G7")
    R.write(out / "G7_data.csv")


def baseline_check(E: Export, out: Path):
    """Each package file's own baseline against the no-new-controls path (the S.4281 combo's baseline, exported as 'baseline'):
    max relative gap per array, beside the manifest's own baseline_max_rel_gap_vs_no_new_controls."""
    rows = []
    for combo in PKG:
        if not E.has_pkg(combo):
            rows.append(dict(combo=combo, array="", max_rel_gap="", manifest_gap="", note="not in this export"))
            continue
        for key in (
            "china_installed_total_baseline",
            "china_installed_rented_abroad_baseline",
            "us_installed_baseline",
            "west_installed_baseline",
            "us_installed_end2026_baseline",
        ):
            a, b = E.arr(combo, key), E.arr(NNC, key)
            if a is None or b is None:
                rows.append(dict(combo=combo, array=key, max_rel_gap="", manifest_gap="", note="array missing"))
                continue
            g = float(np.max(np.abs(a - b) / np.maximum(np.abs(b), 1e-12)))
            rows.append(
                dict(
                    combo=combo,
                    array=key,
                    max_rel_gap=g,
                    manifest_gap=E.m.get("baseline_max_rel_gap_vs_no_new_controls", {}).get(combo, ""),
                    note="matches" if g < 1e-9 else "DIFFERS from no new controls",
                )
            )
    with open(out / "BASELINE_CHECK.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    return rows


def us_check(E: Export, out: Path):
    """The canonical West core in every run: US / West arrays of each run against the canonical export, per combo."""
    rows = []
    for tag, X in (("all-chips", E.allx), ("m064", E.mig)):
        if X is None:
            continue
        for combo in [NNC] + list(PKG):
            for lev in ("baseline", "shocked"):
                for key in (f"us_installed_{lev}", f"west_installed_{lev}") + (
                    ("us_installed_end2026_baseline", "west_installed_end2026_baseline") if lev == "baseline" else ()
                ):
                    a, b = X.arr(combo, key) if (X.root / combo).is_dir() else None, E.arr(combo, key) if (E.root / combo).is_dir() else None
                    if a is None and b is None:
                        continue
                    if a is None or b is None or a.shape != b.shape:
                        rows.append(
                            dict(
                                run=tag,
                                run_id=X.m.get("run_id"),
                                combo=combo,
                                array=key,
                                max_rel_gap="",
                                note="missing in one run" if (a is None or b is None) else f"shape {a.shape} vs {b.shape}",
                            )
                        )
                        continue
                    g = float(np.nanmax(np.abs(a - b) / np.maximum(np.abs(b), 1e-12)))
                    rows.append(
                        dict(
                            run=tag,
                            run_id=X.m.get("run_id"),
                            combo=combo,
                            array=key,
                            max_rel_gap=g,
                            note="identical" if g < 1e-9 else "DIFFERS from the canonical run",
                        )
                    )
    if rows:
        with open(out / "US_CHECK.csv", "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)
    return rows


def main(argv):
    """Run the checks and draw G2-G7 (or those named in argv)."""
    exp, out = Path(argv[1]), Path(argv[2])
    stub = "--stub" in argv
    mig = next((Path(a.split("=", 1)[1]).expanduser() for a in argv if a.startswith("--mig=")), None)
    allr = next((Path(a.split("=", 1)[1]).expanduser() for a in argv if a.startswith("--all=")), None)
    lst = lambda k: [Path(p).expanduser() for a in argv if a.startswith(k) for p in a.split("=", 1)[1].split(",") if p]
    out.mkdir(parents=True, exist_ok=True)
    E = Export(exp, mig, allr, extra=lst("--extra="), all_extra=lst("--all-extra="))
    E.states = [Export(p) for p in lst("--states=")]
    baseline_check(E, out)
    bad = [r for r in us_check(E, out) if r["note"] != "identical"]
    print(f"US_CHECK: {len(bad)} rows not identical" + ("" if not bad else " -> " + "; ".join(f"{r['run']} {r['combo']} {r['array']}" for r in bad[:6])))
    hb = E.arr(NNC, "h100e_per_b300e")
    assert hb is None or np.allclose(hb, HB, rtol=1e-6), f"export's h100e_per_b300e {np.unique(hb)} != {HB}"
    only = [a for a in argv[3:] if a[:1] == "G" and a[1:].isdigit()]
    for f in (G2, G3, G4, G5, G6, G7):  # G1 is drawn by g1_main/g1_1857.py; never write G1.png / G1.svg here
        if not only or f.__name__ in only:
            f(E, out, stub)
            print("wrote", f.__name__)


if __name__ == "__main__":
    main(sys.argv)
