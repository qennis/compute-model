"""Shared style for the article figures: the ChinaTalk Graph Style Guide v1.0 theme as used for G1-G9
(work/figsg/src/figs.py frame / finish, copied here so the figures rerun from a clean checkout). Watermark ON: the faint logo as in
the 2 Dec memo figures (the CTS pack keeps it off).

Every figure: argument title, units and band in the subtitle, source line, 2400 x 1500 PNG (dpi 200) + SVG, and a _data.csv with
one row per plotted value (p05 / p25 / p50 / p75 / p95 per draw, n_draws, source).

Shared style rules (this file is the original; artfig2/src/artstyle.py is a copy):
  - no "Draft" in title or subtitle; title <= 70 characters (frame raises)
  - logo top RIGHT, its bottom on the title baseline (frame moves the theme's top-left logo; title block moves up into the freed space)
  - every range gets a thin dashed outline, linewidth 0.6, linestyle (0, (2, 2)), same hue darker: finish() outlines every
    fill_between band automatically; use band() / range_bar() / whisker() for bars and whiskers
  - every visible axis: a label (its unit) and >= 2 tick labels (finish raises; nolabel(a, "x") exempts a categorical axis's label)"""

from __future__ import annotations

import csv
import sys
from matplotlib.collections import PolyCollection
from matplotlib.colors import to_rgb
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "theme"))
from chinatalk_theme import C, ct  # noqa: E402,F401  (the style guide's module, byte-identical copy of work/figsg/theme)
import matplotlib  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402,F401

matplotlib.rcParams["text.parse_math"] = False  # dollar signs are text
SRC_MODEL = "ChinaTalk compute model"
sys.path.insert(0, str(Path(__file__).resolve().parent))
import packenv  # noqa: E402  (the one place for the run identity; defaults = the 9 Dec pack)

NDAA_TEXT = packenv.NDAA_TEXT  # MATCH_NDAA_TEXT
# build -> commit holding its grid outputs: the 9 Dec build, plus the current build when MATCH_GRID_COMMIT / packenv knows it
GRID_COMMIT = {packenv.OLD_BUILD: packenv.OLD_GRID_COMMIT, **({packenv.BUILD: packenv.GRID_COMMIT} if packenv.GRID_COMMIT else {})}
COLS = ["figure", "panel", "series", "x", "x_label", "unit", "p05", "p25", "p50", "p75", "p95", "n_draws", "plotted", "status", "source"]


def dated(build: str | None = None) -> str:
    """Rule 5: the dating sentence every caption carries (packenv.dated: MATCH_PACK_DATE, MATCH_NDAA_TEXT, the build wording)."""
    # one build-id wording: grid builds name the model code and the commit holding their grid outputs
    return packenv.dated(build)


# Printed precision (Quinn, 10 Dec 2026: "we should not be publishing two decimal places for months anywhere. We do not have 7hr
# precision."). Text only: data files keep full precision.
def fmt_months(v) -> str:
    """A month (or year) value for print: at most 1 decimal. Exactly 0 -> "0"; 0 < v < 0.1 -> "<0.1"; -0.1 < v < 0 -> ">-0.1"."""
    v = float(v)
    if v != v:
        return "n/a"
    if v == 0:
        return "0"
    if abs(v) < 0.1:
        return "<0.1" if v > 0 else ">-0.1"
    return f"{v:.1f}"


def fmt_pct(x) -> str:
    """A share (fraction) for print as a whole percent; 0 < share < 1% -> "<1%"."""
    p = 100 * float(x)
    if p != p:
        return "n/a"
    if p == 0:
        return "0%"
    if abs(p) < 1:
        return "<1%" if p > 0 else ">-1%"
    return f"{p:.0f}%"


def fmt_bn(usd_million) -> str:
    """USD million printed in $bn, at most 2 significant figures: "0", "<0.1", 1 decimal under 10, whole above."""
    v = float(usd_million) / 1e3
    if v != v:
        return "n/a"
    if v == 0:
        return "0"
    if abs(v) < 0.1:
        return "<0.1" if v > 0 else ">-0.1"
    return f"{v:.1f}" if abs(v) < 9.95 else f"{v:.0f}"


def frame(
    title,
    subtitle,
    source,
    n_rows=1,
    n_cols=1,
    sharey=True,
    right=0.90,
    wspace=0.22,
    hspace=0.42,
    top=None,
    left=None,
    bottom_pad=0.035,
    width_ratios=None,
    title_max=None,
):
    """ct.figure's canvas (title, subtitle, source) with its one axes split into small multiples (as figs.py frame)."""
    for t_ in (title, subtitle):
        assert "draft" not in t_.lower(), f"style: no 'Draft' in title or subtitle: {t_[:60]!r}"
    tm = title_max or TITLE_MAX  # title_max: an owner-approved exception only (logged in COMPLIANCE)
    assert len(title) <= tm, f"style: title over {tm} characters ({len(title)}): {title!r}"
    fig, ax0 = ct.figure(kind="substack", title=title, subtitle=subtitle, source=source)
    logo_x0 = logo_right(fig)
    n = subtitle.count("\n") + 1
    sub_y = 0.765 + LIFT - 0.034 * n
    for t in fig.texts:
        if t.get_text() == subtitle:
            t.set_y(sub_y)
            t.set_linespacing(1.25)
    r_ = fig.canvas.get_renderer()
    for t in fig.texts:
        if t.get_text() == title:
            t.set_y(TITLE_Y)
            while t.get_window_extent(r_).x1 > (logo_x0 - 0.012) * fig.bbox.width and t.get_fontsize() > 14:
                t.set_fontsize(t.get_fontsize() - 0.5)
    for t in fig.texts:
        if t.get_text() in (title, subtitle, source) and t.get_window_extent(r_).x1 > 0.985 * fig.bbox.width:
            raise SystemExit(f"layout error: text past the right margin: {t.get_text()[:60]!r}")
    pos = ax0.get_position()
    ax0.remove()
    t_ = top if top is not None else min(pos.y1 + LIFT + 0.02, sub_y - 0.065)
    gs = fig.add_gridspec(
        n_rows, n_cols, left=left or pos.x0, right=right, bottom=pos.y0 + bottom_pad, top=t_, wspace=wspace, hspace=hspace, width_ratios=width_ratios
    )
    axes, first = [], None
    for i in range(n_rows):
        for j in range(n_cols):
            a = fig.add_subplot(gs[i, j], sharey=first if (sharey and first is not None) else None)
            first = first or a
            a.set_facecolor("none")
            axes.append(a)
    assert n <= 3, f"subtitle has {n} lines (at most 3)"
    if WATERMARK:
        watermark(fig, gs)
    return fig, axes


WATERMARK = True
LOGO = HERE / "theme" / "ChinaTalkMugWiderTransparent-3.png"
TITLE_MAX = 70
LIFT = 0.08  # the title block moves up into the band the theme's top-left logo used to take
TITLE_Y = 0.775 + LIFT  # title baseline (va bottom), figure fraction
LOGO_H = 0.075  # logo height, figure fraction; its bottom sits on TITLE_Y, right edge on the plot's right margin
LOGO_RIGHT = 0.965
OUTLINE = dict(linewidth=0.6, linestyle=(0, (2, 2)))


def logo_right(fig):
    """Move the theme's logo (top-left, zorder 10) to the top right, bottom on the title baseline. Returns its left edge."""
    import matplotlib.image as mpimg

    for a in list(fig.axes):
        if a.get_zorder() == 10 and a.images:
            a.remove()
    img = mpimg.imread(LOGO)
    w = LOGO_H * img.shape[1] / img.shape[0] * fig.get_figheight() / fig.get_figwidth()
    axl = fig.add_axes([LOGO_RIGHT - w, TITLE_Y, w, LOGO_H], zorder=10)
    axl.imshow(img)
    axl.axis("off")
    axl.patch.set_alpha(0)
    axl._ct_logo = True
    return LOGO_RIGHT - w


def darker(color, k=0.35):
    """`color` darkened by the fraction k (the range-outline hue)."""
    r, g, b = to_rgb(color)
    return (r * (1 - k), g * (1 - k), b * (1 - k))


def outline_kw(color):
    """Keyword arguments for a range's dashed darker outline."""
    return dict(edgecolor=darker(color), **OUTLINE)


def band(a, x, lo, hi, color, alpha=0.18, **kw):
    """A filled range with its dashed outline (finish() would add the outline anyway)."""
    pc = a.fill_between(x, lo, hi, color=color, alpha=alpha, linewidth=0, **kw)
    _outline_poly(pc, color)
    return pc


def range_bar(a, pos, lo, hi, color, width=0.5, horizontal=True, alpha=0.30, **kw):
    """A range drawn as a bar from lo to hi (filled light, dashed darker outline)."""
    from matplotlib.patches import Rectangle

    if horizontal:
        r = Rectangle((lo, pos - width / 2), hi - lo, width, facecolor=color, alpha=None, **kw)
    else:
        r = Rectangle((pos - width / 2, lo), width, hi - lo, facecolor=color, **kw)
    r.set_facecolor((*to_rgb(color), alpha))
    r.set_edgecolor(darker(color))
    r.set_linewidth(OUTLINE["linewidth"])
    r.set_linestyle(OUTLINE["linestyle"])
    r._ct_range = True
    a.add_patch(r)
    a.autoscale_view()
    return r


def whisker(a, pos, lo, hi, color, horizontal=True, lw=1.6, cap=0.12, **kw):
    """A p05-p95 whisker: the solid range line plus caps, with a thin dashed darker outline line alongside (the range rule)."""
    if horizontal:
        a.plot([lo, hi], [pos, pos], color=color, lw=lw, solid_capstyle="butt", **kw)
        a.plot([lo, lo], [pos - cap, pos + cap], color=color, lw=lw * 0.8)
        a.plot([hi, hi], [pos - cap, pos + cap], color=color, lw=lw * 0.8)
        a.plot([lo, hi, hi, lo, lo], [pos - cap, pos - cap, pos + cap, pos + cap, pos - cap], color=darker(color), **OUTLINE)
    else:
        a.plot([pos, pos], [lo, hi], color=color, lw=lw, solid_capstyle="butt", **kw)
        a.plot([pos - cap, pos + cap], [lo, lo], color=color, lw=lw * 0.8)
        a.plot([pos - cap, pos + cap], [hi, hi], color=color, lw=lw * 0.8)
        a.plot([pos - cap, pos + cap, pos + cap, pos - cap, pos - cap], [lo, lo, hi, hi, lo], color=darker(color), **OUTLINE)


def _outline_poly(pc, color=None):
    fc = pc.get_facecolor()
    c = color if color is not None else (tuple(fc[0][:3]) if len(fc) else C.INK)
    pc.set_edgecolor(darker(c))
    pc.set_linewidth(OUTLINE["linewidth"])
    pc.set_linestyle(OUTLINE["linestyle"])
    pc._ct_outlined = True


def nolabel(a, which):
    """Exempt axis `which` ("x" / "y") of a from the label rule (categorical axes whose tick labels name the categories)."""
    a._ct_nolabel = getattr(a, "_ct_nolabel", set()) | {which}


def check_axes(fig, axes, name):
    """The style rules finish() enforces: every visible axis with tick labels shows >= 2 of them, and is labelled (its unit)."""
    fig.canvas.draw()
    bad = []
    for i, a in enumerate(axes):
        if not a.get_visible() or not a.axison:
            continue
        for which, ax_ in (("x", a.xaxis), ("y", a.yaxis)):
            labs = [t for t in ax_.get_ticklabels(which="both") if t.get_visible() and t.get_text().strip()]
            lo, hi = sorted(a.get_xlim() if which == "x" else a.get_ylim())
            locs = [t for t in labs if lo - 1e-9 <= (t.get_position()[0] if which == "x" else t.get_position()[1]) <= hi + 1e-9]
            if not labs:
                continue  # a shared axis whose labels another panel shows
            if len(locs) < 2:
                bad.append(f"panel {i} {which}: {len(locs)} tick label(s) (need >= 2)")
            lab = (a.get_xlabel() if which == "x" else a.get_ylabel()).strip()
            if not lab and which not in getattr(a, "_ct_nolabel", set()):
                bad.append(f"panel {i} {which}: no axis label (unit)")
    if bad:
        raise SystemExit(f"style error in {name}: " + "; ".join(bad))


def watermark(fig, gs):
    """The faint logo at alpha 0.05, centred on the plot rectangle, under everything (figs.py _logo_mark)."""
    import matplotlib.image as mpimg

    img = mpimg.imread(LOGO)
    w = 0.36
    h = w * img.shape[0] / img.shape[1] * fig.get_figwidth() / fig.get_figheight()
    gp = gs.get_grid_positions(fig)
    cy = (min(gp[0]) + max(gp[1])) / 2
    axw = fig.add_axes([0.5 - w / 2, cy - h / 2, w, h], zorder=-5)
    axw.imshow(img, alpha=0.05)
    axw.set_facecolor("none")
    axw.axis("off")


def finish(fig, axes, out: Path, name, check=True):
    """Outline every band, check the style rules (if `check`) and save the figure as PNG and SVG."""
    for a in axes:
        a.tick_params(which="both", length=0)
        for pc in a.collections:
            if type(pc) is PolyCollection and not getattr(pc, "_ct_outlined", False):
                _outline_poly(pc)
    if check:
        check_axes(fig, axes, name)
    out.mkdir(parents=True, exist_ok=True)
    fig.savefig(out / f"{name}.png", dpi=200)
    fig.savefig(out / f"{name}.svg")
    plt.close(fig)


def ptitle(a, text, color=None):
    """A bold left-aligned panel title."""
    a.set_title(text, loc="left", fontsize=12, fontweight="bold", color=color or C.INK, pad=6)


def write(rows, path: Path):
    """Write the figure's _data.csv rows (columns COLS)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLS, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in COLS})
