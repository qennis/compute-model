"""
ChinaTalk chart theme for matplotlib.
Companion to "ChinaTalk Graph Style Guide.md".

Usage
-----
    from chinatalk_theme import ct, C

    fig, ax = ct.figure(
        kind="substack",
        title="China's share of global EV production",
        subtitle="Passenger BEVs, units assembled",
        source="IEA Global EV Outlook 2025",
    )
    ax.bar(labels, values, color=C.RED)
    ct.finish(fig, ax, "out.png")

First run: `python chinatalk_theme.py --install-fonts` converts the .woff files
in ./Fonts to .ttf so matplotlib can use Inter. Falls back to DejaVu Sans if
Inter is unavailable (charts will still be on-palette, just off-typeface).
"""

from __future__ import annotations

import os
import sys
import glob
from dataclasses import dataclass

import matplotlib
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.ticker import FuncFormatter

HERE = os.path.dirname(os.path.abspath(__file__))
FONT_SRC = os.path.join(HERE, "Fonts")
FONT_TTF = os.path.join(HERE, "Fonts", "ttf")
LOGO = os.path.join(HERE, "ChinaTalkMugWiderTransparent-3.png")


# ---------------------------------------------------------------- palette ---
@dataclass(frozen=True)
class Palette:
    # Canvas + ink
    CREAM: str = "#F8F3EA"   # default chart background — ChinaTalk charts are
                             # always cream. There is no dark variant.
    PAPER: str = "#FFFFFF"   # print / embed-on-white only
    INK: str = "#1A1512"     # titles, primary text
    GRAPHITE: str = "#5C544C"  # subtitles, axis labels
    RULE: str = "#D9CFC0"     # gridlines, baselines
    MUTED: str = "#B9AE9E"    # de-emphasized series

    # Core brand
    RED: str = "#810404"      # Seal Red   — China, the subject, series 1
    GOLD: str = "#FCB02A"     # Signal Gold — authority, highlight, series 2
    CORAL: str = "#F18E87"    # Fingerprint Coral — soft fill, series 6

    # Extended categorical
    GREEN: str = "#0F723A"    # Bamboo Green — series 3
    BLUE: str = "#091FA3"     # Ink Blue — series 4 (US / the West by convention)
    ORANGE: str = "#E7691E"   # Ember Orange — series 5
    CYAN: str = "#00BCFF"     # Shoggoth Cyan — AI / tech layer, accents only


C = Palette()

# Categorical order. Never reorder — series 1 is always the story.
CATEGORICAL = [C.RED, C.GOLD, C.GREEN, C.BLUE, C.ORANGE, C.CORAL]

# Two-series shorthand for the most common ChinaTalk chart: China vs. someone.
CHINA_VS = {"china": C.RED, "us": C.BLUE, "other": C.MUTED}

# Sequential (low -> high). For heatmaps, choropleths, intensity.
SEQ_GOLD = LinearSegmentedColormap.from_list(
    "ct_gold", ["#FDF3DF", "#FCB02A", "#C9700F", "#810404"]
)
# Diverging (negative <- neutral -> positive). Blue/cream/red.
DIV_BLUE_RED = LinearSegmentedColormap.from_list(
    "ct_div", ["#091FA3", "#6E8BD6", C.CREAM, "#C96A5C", C.RED]
)

# ------------------------------------------------------------------ sizes ---
# (width_px, height_px) at 2x. Export at dpi=200 with figsize in inches = px/200.
FORMATS = {
    "substack": dict(px=(2400, 1500), base_pt=13),   # 1200x750 @2x
    "square":   dict(px=(2160, 2160), base_pt=17),   # X / LinkedIn / IG feed
    "portrait": dict(px=(2160, 2700), base_pt=17),   # 4:5, mobile-dominant feeds
}


# ------------------------------------------------------------------ fonts ---
def install_fonts() -> None:
    """Convert Fonts/*.woff -> Fonts/ttf/*.ttf so matplotlib can load Inter."""
    from fontTools.ttLib import TTFont

    os.makedirs(FONT_TTF, exist_ok=True)
    for src in glob.glob(os.path.join(FONT_SRC, "*.woff")):
        f = TTFont(src)
        f.flavor = None
        name = os.path.basename(src).replace("inter_", "").replace(".woff", ".ttf")
        f.save(os.path.join(FONT_TTF, name))
        print("wrote", name)


def _register_fonts() -> str:
    for path in glob.glob(os.path.join(FONT_TTF, "*.ttf")):
        fm.fontManager.addfont(path)
    names = {f.name for f in fm.fontManager.ttflist}
    return "Inter" if "Inter" in names else "DejaVu Sans"


FONT = _register_fonts()


# ------------------------------------------------------------------ theme ---
def apply_rc(base_pt: int = 13) -> None:
    bg, ink, sub, rule = C.CREAM, C.INK, C.GRAPHITE, C.RULE

    matplotlib.rcParams.update({
        "font.family": FONT,
        "font.size": base_pt,
        "figure.facecolor": bg,
        "axes.facecolor": bg,
        "savefig.facecolor": bg,
        "savefig.bbox": "standard",
        "text.color": ink,
        "axes.labelcolor": sub,
        "axes.edgecolor": rule,
        "axes.titlecolor": ink,
        "xtick.color": sub,
        "ytick.color": sub,
        "xtick.labelsize": base_pt - 1,
        "ytick.labelsize": base_pt - 1,
        "axes.labelsize": base_pt - 1,
        "axes.titlesize": base_pt + 6,
        "legend.fontsize": base_pt - 1,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.spines.left": False,
        "axes.grid": True,
        "axes.axisbelow": True,
        "grid.color": rule,
        "grid.linewidth": 0.9,
        "grid.alpha": 1.0,
        "xtick.major.size": 0,
        "ytick.major.size": 0,
        "lines.linewidth": 2.8,
        "lines.solid_capstyle": "round",
        "legend.frameon": False,
        "figure.dpi": 200,
        "savefig.dpi": 200,
    })


# --------------------------------------------------------------- builders ---
class ct:
    """Chart scaffold. Handles the ChinaTalk furniture so the plotting code
    only has to worry about the data."""

    @staticmethod
    def figure(kind="substack", title="", subtitle="", source="",
               grid="y", plot_left=None):
        """plot_left: override the plot area's left edge (0-1). Bump it to
        ~0.20 for horizontal bars so category labels don't clip. The logo and
        title block stay pinned to the page margin regardless."""
        spec = FORMATS[kind]
        apply_rc(base_pt=spec["base_pt"])
        w, h = (p / 200 for p in spec["px"])
        fig, ax = plt.subplots(figsize=(w, h))

        # Layout: logo occupies the top-left; title block sits beneath it.
        # These fractions are the spec — do not eyeball them per chart.
        if kind == "substack":
            left, right = 0.075, 0.965
            logo_h, title_y, sub_y, top = 0.090, 0.775, 0.712, 0.635
        else:
            left, right = 0.085, 0.955
            logo_h, title_y, sub_y, top = 0.075, 0.812, 0.770, 0.710

        fig.subplots_adjust(left=plot_left or left, right=right,
                            top=top, bottom=0.135)

        _place_logo(fig, left, logo_h)

        ink, sub = C.INK, C.GRAPHITE
        if title:
            fig.text(left, title_y, title, fontsize=spec["base_pt"] + 9,
                     fontweight="bold", color=ink, va="bottom", ha="left")
        if subtitle:
            fig.text(left, sub_y, subtitle, fontsize=spec["base_pt"] + 1,
                     color=sub, va="bottom", ha="left")
        if source:
            fig.text(left, 0.045, f"Source: {source}   ·   chinatalk.media",
                     fontsize=spec["base_pt"] - 2, color=sub, va="top", ha="left")

        if grid == "y":
            ax.grid(axis="y")
            ax.grid(axis="x", visible=False)
        elif grid == "x":
            ax.grid(axis="x")
            ax.grid(axis="y", visible=False)
        else:
            ax.grid(False)

        fig._ct = dict(kind=kind, base_pt=spec["base_pt"])
        return fig, ax

    @staticmethod
    def finish(fig, ax, path=None):
        """Baseline emphasis + save. Always call this last."""
        ax.spines["bottom"].set_color(C.INK)
        ax.spines["bottom"].set_linewidth(1.4)
        if path:
            fig.savefig(path, dpi=200)
        return fig

    @staticmethod
    def label_lines(ax, series: dict, x_last, pad=0.01):
        """Direct-label lines at their right end instead of using a legend."""
        for name, (y, color) in series.items():
            ax.annotate(name, xy=(x_last, y), xytext=(6, 0),
                        textcoords="offset points", color=color,
                        fontweight="bold", va="center", fontsize=None)

    @staticmethod
    def callout(ax, x, y, text, color=None, dx=40, dy=30):
        """One annotation per chart, max two. This is where the voice lives."""
        ax.annotate(
            text, xy=(x, y), xytext=(dx, dy), textcoords="offset points",
            color=color or C.INK, fontsize=matplotlib.rcParams["font.size"] - 1,
            fontweight="bold", ha="left", va="center",
            arrowprops=dict(arrowstyle="-", color=color or C.INK,
                            lw=1.4, connectionstyle="arc3,rad=-0.25"),
        )

    @staticmethod
    def pct(ax, axis="y", decimals=0):
        f = FuncFormatter(lambda v, _: f"{v:.{decimals}f}%")
        (ax.yaxis if axis == "y" else ax.xaxis).set_major_formatter(f)


def _place_logo(fig, left, logo_h):
    """Logo ALWAYS top-left. Non-negotiable."""
    if not os.path.exists(LOGO):
        return
    import matplotlib.image as mpimg

    img = mpimg.imread(LOGO)
    ar = img.shape[1] / img.shape[0]
    fig_ar = fig.get_figwidth() / fig.get_figheight()
    w = logo_h * ar / fig_ar
    axl = fig.add_axes([left, 0.955 - logo_h, w, logo_h], zorder=10)
    axl.imshow(img)
    axl.axis("off")
    axl.patch.set_alpha(0)


if __name__ == "__main__":
    if "--install-fonts" in sys.argv:
        install_fonts()
    else:
        print(__doc__)
