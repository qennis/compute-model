"""NUMBERS_DIFF.csv (PILZ merge, BLOB-PILZ-MERGE item 12): every article number old vs new, one row each, for a one-pass Doc update.

Model: validation/restructure/rgnum/src/final_numbers_diff.py (key-by-key ARTICLE_NUMBERS / FILL diff), extended to the text:
  1. caption and footnote numbers, paragraph by paragraph (captions.txt / footnotes.txt; ids A1 ... A27, A3.1 ...): every number
     group ("1.8 (0.4-5.4)", "$0-6.1bn", "45x (23-89)") of the old paragraph is aligned with the new one on the surrounding words
     (textnums.align). OLD TEXT = the published wording: the public repo v1.0.0 outputs/ (captions.txt, footnotes.txt) where they
     differ from the 9 Dec pack (A1, A10, A15: the NORETAL wording, PIPELINE_NOTES section 5), else the 9 Dec pack; such rows are
     flagged (old_source).
  2. ARTICLE_NUMBERS keys (main + side files): old = v1.0.0 outputs/ARTICLE_NUMBERS.csv where it differs from the 9 Dec pack
     (us_installed_*, multiple_ndaa_2030 ...: NORETAL 513 / 45.5x) else the 9 Dec pack; printed as 'p50 (p05-p95)' at the
     precision rules (months 1 decimal, shares whole %, dollars 2 significant figures with the dollar year).
  3. FILL_A2.csv / FILL_A3.csv value_text.
  4. merge_mirror/UNLIKE_PUBLISHED.csv rows (published numbers that compared unlike stock definitions) with their mirrored values.
  5. CTS pack headline.csv (9 Dec -> 18 Dec).
  6. public repo v1.0.0: outputs/ARTICLE_NUMBERS.csv keys (what the repo ships) old vs the new pack.
reason: which merged change moved the row, from ATTRIBUTION.csv (attribution.py: the same draws with the PILZ flags switched on one
at a time) by quantity class; rows that did not move say 'unchanged'.

Usage: python numbers_diff.py NEW_PACK OLD_PACK RELEASE_OUTPUTS UNLIKE_CSV ATTRIBUTION_CSV CTS_OLD CTS_NEW CAPTION_TAIL OUT_CSV"""

from __future__ import annotations

import math
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import textnums as T  # noqa: E402

COMPANION = {11, 12, 13, 18, 19, 20, 21, 22}
BOTH = {14, 25}  # in the NDAA article and in the companion's with-retaliation set


def fig_num(pid: str) -> int | None:
    m = re.match(r"A(\d+)", str(pid))
    return int(m.group(1)) if m else None


def docs_for(pid: str):
    n = fig_num(pid)
    if n in BOTH:
        return ["NDAA article", "retaliation companion"]
    if n in COMPANION:
        return ["retaliation companion"]
    return ["NDAA article"]


def figure_id(pid: str) -> str:
    m = re.match(r"(A\d+[a-z]?)", str(pid))
    return m.group(1) if m else ""


# ------------------------------------------------------------------ formatting at the precision rules
def sig(x: float, n: int = 2) -> str:
    if x == 0:
        return "0"
    d = n - int(math.floor(math.log10(abs(x)))) - 1
    v = round(x, d)
    return f"{v:,.{max(d, 0)}f}"


def fmt(x, unit: str) -> str:
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return ""
    try:
        x = float(x)
    except (TypeError, ValueError):
        return str(x)
    u = (unit or "").lower()
    if "month" in u:  # as artstyle.fmt_months (the captions): 0 -> '0'; 0 < x < 0.1 -> '<0.1'; -0.1 < x < 0 -> '>-0.1'
        return "0" if x == 0 else ("<0.1" if 0 < x < 0.1 else ">-0.1" if -0.1 < x < 0 else f"{x:.1f}")
    if "share" in u or "percent" in u:
        return f"{x * 100:.0f}%" if abs(x) <= 1.5 and "percent" not in u else f"{x:.0f}%"
    if u.startswith("x") or u == "x" or "multiple" in u:
        return f"{x:.1f}x"
    if "year" in u and "quarter" not in u:
        return f"{x:.1f}"
    if "$" in u or "usd" in u:
        return "$" + sig(x) + "M"
    if "count" in u:
        return f"{x:,.0f}"
    if "h100e" in u or "tb/s" in u:
        return sig(x, 3)
    return sig(x, 3)


def dollar_year(unit: str, quantity: str) -> str:
    t = f"{unit} {quantity}"
    m = re.search(r"(20\d\d) (?:US )?dollars|\$\s?(20\d\d)|USD (20\d\d)|(20\d\d) USD", t)
    if m:
        return next(g for g in m.groups() if g)
    m = re.search(r"in the year|nominal|current", t)
    return "dollars of the year shown (nominal)" if m else ""


def an_text(r, unit) -> str:
    """'p50 (p05-p95)' of an ARTICLE_NUMBERS row at the precision rules; ranges only where p50 is empty."""
    c, lo, hi = r.get("p50"), r.get("p05"), r.get("p95")
    q1, q3 = r.get("p25"), r.get("p75")

    def ok(v):
        return v is not None and str(v) != "" and not (isinstance(v, float) and math.isnan(v))

    def f(v):
        try:
            return fmt(float(v), unit)
        except (TypeError, ValueError):
            return str(v)

    if ok(c) and ok(lo) and ok(hi):
        return f"{f(c)} ({f(lo)}-{f(hi)})"
    if ok(c):
        return f(c)
    if ok(lo) and ok(hi):
        return f"{f(lo)}-{f(hi)}"
    if ok(q1) and ok(q3):  # tornado bar ends: the parameter pinned low (p25 column) / high (p75 column)
        return f"low {f(q1)} / high {f(q3)}"
    return ""


def num(v):
    try:
        x = float(v)
        return None if math.isnan(x) else x
    except (TypeError, ValueError):
        return None


# ------------------------------------------------------------------ reasons from the attribution run
class Reasons:
    LAB = {
        "S1_smuggling_world": "smuggling world",
        "S2_h200_hk": "H200 HK",
        "S3_remote_m": "remote m",
        "S4_all_chips": "all-chips headline",
    }

    def __init__(self, path: Path):
        a = pd.read_csv(path)
        self.a = a[a.state != "S0_before"]

    def text(self, q: str, skip_all: bool = False) -> str:
        d = self.a[self.a.quantity == q]
        if skip_all:
            d = d[d.state != "S4_all_chips"]
        if d.empty:
            return ""
        col = "step_p50" if q.startswith("delay") else "step_rel_p50"
        d = d.assign(mag=d[col].abs()).sort_values("mag", ascending=False)
        parts = []
        for _, r in d.iterrows():
            if r.mag < (0.05 if q.startswith("delay") else 0.01):
                continue
            v = f"{r[col]:+.1f} months" if q.startswith("delay") else f"{r[col] * 100:+.0f}%"
            parts.append(f"{self.LAB[r.state]} {v}")
        return "; ".join(parts[:3])

    def classify(self, text: str, unit: str = "", already_all: bool = False) -> str:
        """The merged change(s) that move a quantity of this kind, with the attribution steps (per-draw medians, same draws).
        already_all: the old number was already on the all-chips basis (the 9 Dec CTS pack), so the all-chips step is left out."""
        t = f"{text} {unit}".lower()
        if re.search(r"a16_pinned_rank|a16_tornado|pinned at low", t):
            return ("tornado re-ranked on the merged build: the new smuggling parameters (world anchor share and drift, the package's "
                    "reach, early shortfall) enter the top 10 and others leave; bar ends are medians with the parameter pinned")
        yr = "2030" if "2030" in t else "2028" if "2028" in t else "2027" if "2027" in t else "2026" if "2026" in t else "2030"
        arm = "nnc" if ("no new controls" in t or "nnc" in t or "baseline" in t) else "ndaa"
        if re.search(r"test|decision|evidence claim|parameter row|param_rows|evidence_claims|tests_total|decisions_total", t):
            return "repo counts at compute-model 1.1.0 (merge commits: lanes, evidence, decisions)"
        if re.search(r"retaliation dollar|truce|\bretal|tariff|magnet|concession|gacc", t) and "china" not in t:
            return "retaliation inputs (no merged lane changed them): unchanged unless shown"
        if re.search(r"\bus\b.*install|us installed|west installed|us_installed", t) and "china" not in t:
            return "US side: all chips before and after (mirror factor 1 under the all-chips headline); moves only with the West core inputs"
        if re.search(r"multiple|years behind|lead_years|trails|÷", t) and already_all:
            return ("both sides already on all chips in the old number; China level steps end-" + yr + " without the all-chips step: "
                    + (self.text(f"china_installed_{arm}_{yr}", True) or "each < 1%") + "; the US path is unchanged")
        if re.search(r"multiple|years behind|lead_years|trails|÷", t):
            return ("all-chips headline: China counted on the US's definition (like for like; the old number compared frontier-usable "
                    f"China with all-chips US); China level steps end-{yr}: " + self.text(f"china_installed_{arm}_{yr}"))
        hz = re.search(r"\bq(4|8|16|28)\b", t)
        if hz and re.search(r"delay|months", t):
            q = int(hz.group(1))
            k = "delay_ndaa_2030" if q >= 16 else "delay_ndaa_2028"
            return (f"China delay at q{q} ({q} quarters after each run's cut, not a calendar date); nearest calendar reading, the package "
                    f"total at end-{k[-4:]} (same draws): " + (self.text(k) or "each merged change < 0.05 months"))
        if re.search(r"delay|months|behind china", t):
            k = f"delay_ndaa_{yr if yr in ('2028', '2030') else '2028'}"
            return (f"China delay steps of the package total at end-{yr if yr in ('2028', '2030') else '2028'} (same draws; an entry's own "
                    "delay moves with the same flags, not attributed one by one): " + (self.text(k) or "each merged change < 0.05 months"))
        if re.search(r"h100e|install|stock|compute|level", t) and already_all:
            return (f"China level steps end-{yr} ({'no new controls' if arm == 'nnc' else 'package'}; the old number was already on all "
                    "chips): " + (self.text(f"china_installed_{arm}_{yr}", True) or "each < 1%"))
        if re.search(r"h100e|install|stock|compute|level", t):
            return f"China level steps end-{yr} ({'no new controls' if arm == 'nnc' else 'package'}): " + self.text(f"china_installed_{arm}_{yr}")
        if re.search(r"\$|usd|cost|bn", t):
            return "dollar cells of the merged grid (China path under smuggling world and all chips); not attributed flag by flag"
        return "merged defaults (smuggling world, H200 HK, remote m, all chips); not attributed flag by flag"


# text-specific reasons (checked before the class reasons): (context regex, reason)
OVERRIDES = [
    (r"\('floor'\)", "the 'floor' reallocation state is withdrawn (release-clean ae4e0a0b): A10 reads the mix and full cells only"),
    (r"servic\w* (cut|fade)|no servic\w* fade|A10PAIR", "A10 grey bars: the package's servicing loss on the non-AI fleet, now read run by run against "
     "the same package with no servicing fade on the same draws (D-RS-A10PAIR-01), on the merged grid"),
    (r"TB/s|bandwidth", "new second output beside H100e: installed memory bandwidth of the same chips (bandwidth lane rerun on this build; TBS_NUMBERS.csv)"),
    (r"litho\.beta", "litho.beta's first-order variance share is below the noise floor in this build's tornado, so no rank or swing is given"),
    (r"Cut-start draw|export counts", "footnote A3.6 carried from the 9 Dec pack (hand-written there); counts re-derived from this export: the same "
     "draws, so the same counts"),
]


def override(*texts: str) -> str:
    t = " ".join(x for x in texts if x)
    for pat, why in OVERRIDES:
        if re.search(pat, t):
            return why
    return ""



# ------------------------------------------------------------------ CTS pack rows with no headline.csv key (packs2 item 8)
PKG_NOTE = ("; package / Sec. 10323 US is now the no-retaliation US, as NDAA A15 (D-PILZ-MERGE-PACKS-01; the old CTS rows had the "
            "truce-collapse US)")
_NUM = re.compile(r"(?<![A-Za-z0-9.])\d+(?:\.\d+)?(?![0-9])")


def _norm(t: str) -> str:
    return re.sub(r"\s*\[[^\]]*\]", "", str(t)).replace("×", "x").strip()


def _tokens(t: str):
    """Number tokens of a phrase that carry a value (not years 20xx, not FY27 / Sec. numbers)."""
    out = []
    for m in _NUM.finditer(t):
        v = m.group(0)
        if t[m.end():m.end() + 1] == "%" or re.fullmatch(r"20\d\d", v) or t[max(0, m.start() - 2):m.start()] in ("FY",) or t[max(0, m.start() - 5):m.start()] == "Sec. ":
            continue
        out.append(m)
    return out


def _subst(t: str, vals) -> str | None:
    ms = _tokens(t)
    if len(ms) > len(vals):
        return None
    o, last = [], 0
    for m, v in zip(ms, vals):
        nd = len(m.group(0).split(".")[1]) if "." in m.group(0) else 0
        o += [t[last:m.start()], f"{v:.{nd}f}"]
        last = m.end()
    return "".join(o) + t[last:]


class CtsNew:
    """New values for the CTS pack's caption / alt-text / svg / data-file rows (merge_mirror UNLIKE ids such as 'G3 caption',
    'G4 | <series> | <date>'), read from the NEW CTS pack's own files; every text is checked against the new file."""

    def __init__(self, old: Path, new: Path):
        self.old, self.new = old / "figures", new / "figures"
        self.d = {g: pd.read_csv(self.new / f"{g}_data.csv") for g in ("G3", "G4")}
        self.do = {g: pd.read_csv(self.old / f"{g}_data.csv") for g in ("G3", "G4")}
        self.seen = {}

    def _text(self, fname):
        f = self.new / fname
        t = f.read_text(encoding="utf-8")
        if fname.endswith(".svg"):
            t = " | ".join(re.findall(r">([^<]+)<", t))
        return _norm(t)

    def _q(self, g, series_start, panel, date):
        d = self.d[g]
        r = d[d.series.str.startswith(series_start) & (d.panel == panel) & (d.date == date)]
        assert len(r) == 1, (g, series_start, panel, date, len(r))
        return r.iloc[0]

    def __call__(self, fname: str, uid: str, old_text: str, old_value):
        """(new_text, new_value, check, is_package) or None."""
        g = uid.split()[0].split("|")[0].strip()
        if g not in self.d:
            return None
        if fname.endswith("_data.csv"):
            _, series, date = [x.strip() for x in uid.split("|")]
            o = self.do[g]
            o = o[(o.series == series) & (o.date == date)]
            o = o[(o.p50.astype(float) - float(old_value)).abs() < 0.0015]
            if len(o) < 1:
                return None
            # equal old values in several panels (end-2026: no new controls = package): the k-th occurrence of this id takes the k-th
            # panel in file order (UNLIKE_PUBLISHED lists them in that order)
            k = self.seen.get((fname, uid, float(old_value)), 0)
            self.seen[(fname, uid, float(old_value))] = k + 1
            pan = o.iloc[min(k, len(o) - 1)].panel
            n = self.d[g]
            n = n[(n.series == series) & (n.date == date) & (n.panel == pan)]
            if len(n) != 1:
                return None
            n = n.iloc[0]
            u = "x" if g == "G3" else " years"
            return (f"{n.p50:.2f}{u} (p10-p90 {n.p10:.2f}-{n.p90:.2f}; p05-p95 {n.p05:.2f}-{n.p95:.2f})", float(n.p50),
                    f"{fname} row {n.panel} | {series} | {date}", n.panel != "No new controls")
        tl = old_text.lower()
        if g == "G3":
            role = "nnc26" if ("end-2026" in tl or "from 8" in tl) else "pkg30" if "package" in tl else "nnc30"
            pan = "FY27 NDAA package" if role == "pkg30" else "No new controls"
            q = self._q("G3", f"ours, {pan}", pan, "end-2026" if role == "nnc26" else "end-2030")
        else:
            role = ("add" if "adds" in tl else "nnc26" if ("end-2026" in tl or "slips from" in tl or "from about" in tl)
                    else "pkg30" if "package" in tl else "nnc30")
            if role == "add":
                q = self._q("G4", "years added", "FY27 NDAA package", "end-2030")
            else:
                pan = "FY27 NDAA package" if role == "pkg30" else "No new controls"
                q = self._q("G4", "years behind", pan, "end-2026" if role == "nnc26" else "end-2030")
        vals = [float(q.p50), float(q.p10), float(q.p90)]
        tgt = self._text(fname)
        cands = []
        if role == "add":
            cands += [f"the FY27 NDAA package adds {q.p50:.1f} years per draw (5th-95th {q.p05:.1f}-{q.p95:.1f})",
                      f"the FY27 NDAA package adds {q.p50:.1f}"]
        if g == "G4" and role == "pkg30" and fname == "captions.txt":
            cands.append(f"under the package China is {q.p50:.1f} years behind (80% whisker {q.p10:.1f}-{q.p90:.1f})")
        st = _subst(old_text, vals)
        if st:
            cands.insert(0 if role != "add" else len(cands), st)
        for c in cands:
            if _norm(c) in tgt:
                return c, float(q.p50), f"found in the new {fname}", role in ("pkg30", "add")
        return (cands[0] if cands else "(no new text derived)"), float(q.p50), f"NOT FOUND in the new {fname}", role in ("pkg30", "add")

# ------------------------------------------------------------------ packs3 (final adversarial check A02-A06, A15): one pass
# One row per published location; every changed row carries new_text and new_value (the central, or the printed range where the
# number is a range only) or says in `apply` / `why_not` why it cannot be applied as a find-and-replace. Rules:
#   - merge_mirror UNLIKE_PUBLISHED rows that point at a location already in the diff (a caption / footnote number of the NDAA
#     article or the companion, an ARTICLE_NUMBERS / FILL key, a public repo outputs/ARTICLE_NUMBERS.csv key) are folded into that
#     row (unlike_definition, mirrored_old_value / range) instead of a second row with another old text;
#   - the published wording is the public repo v1.0.0 text where it differs from the 9 Dec pack (A15: '46x (23-89)'); the 9 Dec
#     variant is noted in old_context;
#   - unlike_definition = yes exactly when the number is one of merge_mirror's unlike rows (note not 'unchanged'), and only those rows
#     carry mirrored_old_value; ARTICLE_NUMBERS keys are matched by key, caption numbers by position in the published paragraph;
#   - doc: retaliation / truce-collapse results (net gap, West delay, crackdown, options, truce-collapse dollar rows, magnets, A13,
#     A18 and the other companion figures) go to the retaliation companion, never the NDAA article.
RETAL_KEY = re.compile(r"^(crackdown_|options_|tc_|net_gap|west_delay|magnets_|retal|rv2_)")
FIG_PREFIX = [  # key prefix -> figure (keys whose number is plotted or captioned there); the rest are text-only numbers; first match wins
    (r"^(delay_pkg_h200_|diff_pkg_h200_|delay_pkg_20)", "A25"),
    (r"^(lead_years_|multiple_|us_first_year_rate)", "A15"), (r"^us_installed", "A1"), (r"^china_installed_tbs", "A1"),
    (r"^china_installed_(nnc|ndaa)_20", "A1"), (r"^a16_", "A16"), (r"^a5_", "A5"), (r"^a6_", "A6"), (r"^layers_", "A27"),
    (r"^(allied_share|delay_pkg_|delay_usonly_)", "A23"), (r"^(hbm_|litho_bind_q)", "A4"), (r"^delay_match10323", "A2"),
    (r"^delay_ndaa_20", "A2"), (r"^delay_(overwatch10321|remote10321e|csa10301)_20", "A2"), (r"^delay_ndaa_(none|mix|full|floor)_", "A9"), (r"^delay_ndaa_(fold|standdown)_", "A14"),
    (r"^realloc_cost", "A10"), (r"^(net_gap|west_delay)", "A13"), (r"^cut_start_", "A3"),
    # FILL_A3 keys (the A14 / A25 / A9 caption numbers)
    (r"^(delay_fold_(allies|us)_|delay_s10323_|diff_fold_)", "A14"),
    (r"^delay_realloc_", "A9"),
]
NOT_DOC = ("none: public repo v1.0.0 file; the repo is replaced as a whole by the 1.1.0 release (its CHANGELOG lists the moved "
           "numbers), not a Google Doc edit")
CTS_DOC = "none: CTS comparison pack file (the 18 Dec pack replaces the 9 Dec one), not a Google Doc edit"


def key_doc(k: str, text: str = "") -> str:
    if RETAL_KEY.search(k) or re.search(r"truce collapse \(|with the truce collapse|crackdown|GACC", text):
        return "retaliation companion"
    return "NDAA article"


def key_fig(k: str, where=()) -> str:
    for pat, f in FIG_PREFIX:
        if re.search(pat, k):
            return f
    return where[0] if where else ""


def mask(t: str) -> str:
    """A paragraph with every number group replaced by '#' (what is left: its words)."""
    out, last = [], 0
    for g, a, b in T.groups(t):
        out += [t[last:a], "#"]
        last = b
    return re.sub(r"\s+", " ", "".join(out) + t[last:]).strip()


def strip_gloss(t: str) -> str:
    return re.sub(r"\s*\[[^\]]*\]", "", str(t)).strip()


def span_in(par: str, phrase: str):
    """(start, end) of the shortest verbatim stretch of `par` holding the phrase's fragments in order (glosses dropped, '...'
    splits), or None; a phrase whose trailing '; ...' clause is a gloss falls back to its leading clauses."""
    sp = _span_in(par, phrase)
    parts = strip_gloss(phrase).split(";")
    while sp is None and len(parts) > 1:
        parts = parts[:-1]
        sp = _span_in(par, ";".join(parts))
    return sp


def _frag_re(f: str):
    """A fragment as a regex that also matches the source's typography: en dash for '-', '×' for 'x', any whitespace run."""
    out = []
    for ch in f:
        if ch.isspace():
            if not out or out[-1] != r"\s+":
                out.append(r"\s+")
        elif ch in "-–":
            out.append("[-–]")
        elif ch in "x×":
            out.append("[x×]")
        else:
            out.append(re.escape(ch))
    return re.compile("".join(out))


def _span_in(par: str, phrase: str):
    frags = [f.strip(" ,;") for f in re.split(r"\s*(?:\.\.\.|…)\s*", strip_gloss(phrase)) if f.strip(" ,;")]
    if not frags:
        return None
    rx = [_frag_re(f) for f in frags]
    best = None
    for m0 in rx[0].finditer(par):
        pos, ok = m0.end(), True
        for r in rx[1:]:
            m = r.search(par, pos)
            if not m:
                ok = False
                break
            pos = m.end()
        if ok and (best is None or pos - m0.start() < best[1] - best[0]):
            best = (m0.start(), pos)
    return best if best and best[1] - best[0] <= 400 else None


_PV = re.compile(r"^\s*([<>~]?-?\$?[\d,]*\.?\d+(?:bn|M|k|x|×|%)?)(\s?(?:to|-|–)\s?[<>]?-?\$?[\d,]*\.?\d+(?:bn|M|k|x|×|%)?)?")


def printed_value(t: str):
    """The value as printed at the precision rules: the central of 'c (lo-hi)' as a number ('<0.1' kept as text), or the printed
    range where the text is a range only; None when the text starts with no number."""
    m = _PV.match(str(t))
    if not m:
        return None
    if m.group(2):
        return m.group(0).strip()
    tok = m.group(1)
    if tok[0] in "<>~":
        return tok
    try:
        return float(re.sub(r"[$,xbnMk×%]", "", tok))
    except ValueError:
        return tok


def data_point(path: Path, uid: str, unit_hint: str = ""):
    """End-2030Q4 point of a figure data file for an UNLIKE id 'A15 | <panel> | <series>' / "A1_us | US series '<series>'"."""
    if not path.exists():
        return None
    d = pd.read_csv(path)
    parts = [x.strip() for x in uid.split("|")]
    if len(parts) == 3:
        m = (d.panel == parts[1]) & (d.series == parts[2])
    else:
        sr = re.search(r"'(.+)'", uid)
        m = d.series == (sr.group(1) if sr else "")
    m &= d.x.astype(str).str.contains("2030Q4")
    r = d[m]
    return r.iloc[0] if len(r) == 1 else None


def main():
    NEW, OLD, REL, UNL, ATT, CTSO, CTSN, TAIL, OUT = sys.argv[1:10]
    NEW, OLD, REL, CTSO, CTSN = map(Path, (NEW, OLD, REL, CTSO, CTSN))
    R = Reasons(Path(ATT))
    rows = []

    def add(doc, pid, old_text, new_text, old_value=None, new_value=None, reason="", unlike="no", **kw):
        changed = kw.pop("changed", None) or ("n" if str(old_text) == str(new_text) else "y")
        fid = kw.pop("figure_id", figure_id(pid))
        priv = {k: kw.pop(k) for k in list(kw) if k.startswith("_")}
        row = dict(doc=doc, para_or_figure_id=pid, old_text=old_text, old_value=old_value, new_value=new_value,
                   new_text=new_text, figure_id=fid, caption_tail="",
                   reason=("unchanged" if changed == "n" and not kw.get("keep_reason") else reason),
                   unlike_definition=unlike, changed=changed, **{k: v for k, v in kw.items() if k != "keep_reason"})
        row.update(priv)
        rows.append(row)
        return row

    unlike_text = pd.read_csv(UNL, dtype=str).fillna("")
    unlike_text["_n"] = range(2, len(unlike_text) + 2)  # line in UNLIKE_PUBLISHED.csv
    unlike_text["_unl"] = ~unlike_text.note.str.startswith("unchanged") & ~unlike_text.note.str.contains(r"\. unchanged:", regex=True)

    # 1. captions / footnotes (published wording; 9 Dec variant noted)
    para = {}  # (fname, pid) -> dict(pub=published old paragraph, d9=9 Dec paragraph, new=new paragraph, pairs=align(pub, new))
    for fname, kind in (("captions.txt", "cap"), ("footnotes.txt", "fn")):
        po = T.paragraphs((OLD / fname).read_text(), kind, raw=True)
        pr = T.paragraphs((REL / fname).read_text(), kind, raw=True) if (REL / fname).exists() else {}
        pn = T.paragraphs((NEW / fname).read_text(), kind, raw=True)
        for pid in sorted(set(po) | set(pn), key=lambda p: (fig_num(p) or 0, p)):
            src = "9 Dec pack"
            old = po.get(pid, "")
            if pid in pr and pr[pid] != old:
                old, src = pr[pid], "public repo v1.0.0 outputs (published wording; the 9 Dec pack differs)"
            new = pn.get(pid, "")
            old, new = (re.sub(r"\s*‖ Model:[^\n]*", "", t) for t in (old, new))  # the caption tail is a column, not a number
            d9 = re.sub(r"\s*‖ Model:[^\n]*", "", po.get(pid, ""))
            pairs = T.align(old, new)
            # a number the alignment could not place (its sentence moved) but printed the same in the new text is unchanged
            gone = [i for i, (a, b) in enumerate(pairs) if a and not b]
            added = [i for i, (a, b) in enumerate(pairs) if b and not a]
            for i in gone:
                for j in list(added):
                    if pairs[j][1][0] == pairs[i][0][0]:
                        pairs[i] = (pairs[i][0], pairs[j][1])
                        pairs[j] = (None, None)
                        added.remove(j)
                        break
            pairs = [p for p in pairs if p != (None, None)]
            v9 = {}
            if src.startswith("public repo") and d9:
                for a9, ar in T.align(d9, old):
                    if a9 and ar and a9[0] != ar[0]:
                        v9[ar[1]] = a9[0]
            para[(fname, pid)] = dict(pub=old, d9=d9, new=new, pairs=pairs, src=src, rel=re.sub(r"\s*‖ Model:[^\n]*", "", pr.get(pid, old)))
            # a reworded paragraph (its words changed, not only its numbers: stock label, run id, dates, sentences) is replaced as a
            # whole: one row with the full published and the full new text; its number rows then show what moved
            raw_old = (pr.get(pid) if src.startswith("public repo") else po.get(pid)) or ""
            raw_new = pn.get(pid, "")
            reworded = raw_old != raw_new  # any change (words, numbers, the caption tail): the paragraph row carries it
            if reworded:
                for doc in docs_for(pid):
                    add(doc, f"{pid} (whole paragraph)", raw_old or "(not in the old text)", raw_new or "(deleted: not in the new text)",
                        None, None, ("reworded on the merged build (wording, stock label, run, dates and numbers)" if mask(old) != mask(new)
                                else "numbers and / or the caption tail changed; wording otherwise the same"), "no", source_file=fname,
                        old_source=src, old_context="", new_context="", key="", unit="",
                        apply=("replace the whole paragraph (old_text) with new_text" if raw_old and raw_new else
                               "add: a new paragraph" if raw_new else "delete the paragraph"),
                        why_not="a whole paragraph, not one number (new_value not applicable)", _sec=0)
            for a, b in pairs:
                ot = a[0] if a else "(not in the old text)"
                nt = b[0] if b else "(deleted: not in the new text)"
                octx = T.context(old, a[1], a[2]) if a else ""
                if a and a[1] in v9:
                    octx += f" [the 9 Dec pack printed '{v9[a[1]]}' here; the published v1.0.0 / Doc wording is kept]"
                nctx = T.context(new, b[1], b[2]) if b else ""
                why = override(nctx if b else octx) or R.classify(nctx or octx)
                for doc in docs_for(pid):
                    cov = {}
                    if reworded and ot != nt:
                        cov = dict(apply=f"none: covered by the row '{pid} (whole paragraph)' (the paragraph is reworded)",
                                   why_not="replacing numbers one by one would leave the old words around them")
                    add(doc, pid, ot, nt, T.central(ot) if a else None, (T.central(nt) if b else None), why, "no",
                        source_file=fname, old_source=src, old_context=octx, new_context=nctx, key="", unit="",
                        _fname=fname, _ostart=(a[1] if a else None), _sec=1, **cov)

    def sec1_rows(fname, pid, start):
        return [r for r in rows if r.get("_sec") == 1 and r["_fname"] == fname and r["para_or_figure_id"] == pid and r["_ostart"] == start]

    # 2. ARTICLE_NUMBERS keys
    def an(p):
        if not p.exists():
            return pd.DataFrame()
        d = pd.read_csv(p).rename(columns={"scenario/state": "scenario_state", "run id": "run_id", "source column": "source_column"})
        return d.loc[:, ~d.columns.duplicated()].drop_duplicates("key").set_index("key")

    files = ("ARTICLE_NUMBERS.csv", "ARTICLE_NUMBERS_A2_A4_A7_A23_A27.csv", "ARTICLE_NUMBERS_A5_A6_A16.csv")
    O = pd.concat([an(OLD / f).assign(file=f) for f in files])
    O = O[~O.index.duplicated()]
    RL = an(REL / "ARTICLE_NUMBERS.csv")
    N = pd.concat([an(NEW / f).assign(file=f) for f in files])
    N = N[~N.index.duplicated()]
    caps_new = T.paragraphs((NEW / "captions.txt").read_text(), "cap")

    def where_in_captions(nt):
        if not nt or nt.startswith("(") or len(nt) < 4:
            return []
        return [pid for pid, t in caps_new.items() if nt in t][:3]

    # A16 tornado / VOI keys are ranked: pair old and new by (kind, rank); the parameter at a rank may change
    A16 = re.compile(r"^a16_(pinned|swing|voi)_rank(\d+)_(.+?)(_low_high_p50)?$")

    def a16_slot(k):
        m = A16.match(k)
        return (m.group(1), int(m.group(2))) if m else None

    def a16_param(k):
        return A16.match(k).group(3)

    def pair_keys(old_idx, new_idx):
        slots_o = {a16_slot(k): k for k in old_idx if a16_slot(k)}
        slots_n = {a16_slot(k): k for k in new_idx if a16_slot(k)}
        out = []
        for k in sorted((set(old_idx) | set(new_idx)) - set(slots_o.values()) - set(slots_n.values())):
            out.append((k if k in old_idx else None, k if k in new_idx else None, k))
        for s in sorted(set(slots_o) | set(slots_n)):
            out.append((slots_o.get(s), slots_n.get(s), f"a16_{s[0]}_rank{s[1]}"))
        return out

    def an_row(doc_hint, pid_prefix, o, n, ko, kn, label, src, file_):
        r = n if n is not None else o
        unit = str(r.get("unit", ""))
        ot = an_text(o, unit) if o is not None else "(new key)"
        nt = an_text(n, unit) if n is not None else "(dropped)"
        q = str(r.get("quantity", ""))
        dy = dollar_year(unit, q) if ("$" in unit or "usd" in unit.lower()) else ""
        where = where_in_captions(nt)
        k = kn or ko
        why = R.classify(q + " " + k, unit)
        octx, nctx = q, q + (f" [{dy}]" if dy else "")
        if ko and kn and ko != kn:  # A16 rank whose parameter changed
            why = f"A16 re-ranked on the merged build: rank {a16_slot(k)[1]} was {a16_param(ko)}, now {a16_param(kn)}; " + why
            octx, nctx = f"{a16_param(ko)}: {octx}", f"{a16_param(kn)}: {nctx}"
        elif ko and not kn and a16_slot(ko):
            why = f"A16 list shorter on the merged build: no rank {a16_slot(ko)[1]} ({a16_param(ko)} is below the noise floor); " + why
        doc = doc_hint or key_doc(k, q + " " + str(r.get("scenario_state", "")))
        fid = key_fig(k, where)
        if fid and fig_num(fid) in COMPANION and doc == "NDAA article" and not doc_hint:
            doc = "retaliation companion"
        nv = num(n.get("p50")) if n is not None else None
        if nv is None and n is not None and nt and not nt.startswith("("):
            nv = nt  # a range-only number: new_value is the printed range
        ov = num(o.get("p50")) if o is not None else None
        if ov is None and o is not None and ot and not ot.startswith("("):
            ov = ot
        if ko and kn and ko != kn:
            octx += f" [old key {ko}; new key {kn}]"
        return add(doc, f"{pid_prefix}{k}" + (f" (in {', '.join(where)})" if where else ""), ot, nt, ov, nv, why, "no",
                   figure_id=fid, source_file=file_, old_source=src, old_context=octx, new_context=nctx, key=k, unit=unit,
                   _sec=2 if pid_prefix.startswith("ARTICLE") else 6, _key=k, _ko=ko)

    for ko, kn, label in pair_keys(set(O.index), set(N.index)):
        o = O.loc[ko] if ko is not None else None
        src = "9 Dec pack"
        if ko is not None and ko in RL.index:
            rr = RL.loc[ko]
            if any(str(rr.get(c)) != str(o.get(c)) for c in ("p05", "p50", "p95", "quantity")):
                o, src = rr, "public repo v1.0.0 outputs (published; the 9 Dec pack has the truce-collapse US)"
        n = N.loc[kn] if kn is not None else None
        an_row("", "ARTICLE_NUMBERS ", o, n, ko, kn, label, src, str((n if n is not None else o).get("file", "")))

    # 3. FILL files
    for f in ("FILL_A2.csv", "FILL_A3.csv"):
        if not (OLD / f).exists() or not (NEW / f).exists():
            continue
        o, n = pd.read_csv(OLD / f).set_index("key"), pd.read_csv(NEW / f).set_index("key")
        for k in sorted(set(o.index) | set(n.index)):
            ot = o.loc[k, "value_text"] if k in o.index else "(new key)"
            nt = n.loc[k, "value_text"] if k in n.index else "(dropped)"
            unit = str((n if k in n.index else o).loc[k, "unit"])
            nv = T.central(str(nt)) if k in n.index else None
            if nv is not None and re.match(r"^\s*[<>-]?\$?[\d.]+\s?(?:to|-|–)", str(nt)) and "(" not in str(nt).split("months")[0]:
                nv = str(nt)  # a range-only text: the printed range
            add(key_doc(k, unit), f"{f} {k}", ot, nt, T.central(str(ot)), nv, R.classify(f"{k} {unit}", unit), "no",
                figure_id=key_fig(k), source_file=f, old_source="9 Dec pack", old_context=unit, new_context=unit, key=k, unit=unit,
                _sec=3, _key=k)

    # 6. public repo v1.0.0 outputs/ARTICLE_NUMBERS.csv (before section 4, so its unlike rows can fold into these)
    for ko, kn, label in pair_keys(set(RL.index), set(N.index) if True else set()):
        if ko is None:
            continue
        an_row("public repo v1.0.0", "outputs/ARTICLE_NUMBERS.csv ", RL.loc[ko], N.loc[kn] if kn is not None else None, ko, kn,
               label, "public repo v1.0.0", "outputs/ARTICLE_NUMBERS.csv")

    # 4. unlike-definition published numbers (merge_mirror): fold into the rows above where the location is already there
    cts_new = CtsNew(CTSO, CTSN) if (CTSN / "figures/G3_data.csv").exists() and (CTSO / "figures/G3_data.csv").exists() else None
    newmap = {k: N.loc[k] for k in N.index}
    if (CTSN / "headline.csv").exists():
        for _, h in pd.read_csv(CTSN / "headline.csv").iterrows():
            newmap.setdefault(" | ".join(str(h[c]) for c in ("quantity", "scenario", "date", "unit")), h)

    def mark(r, u, mirrored=True, force=False):
        """Fold UNLIKE row u into diff row r (flag, mirrored value, provenance). force: this copy of the published number is the
        one the row's old text reads (v1.0.0 wording), so its mirrored value wins."""
        if u._unl:
            r["unlike_definition"] = "yes"
            if mirrored and u.mirrored_value and (force or not r.get("mirrored_old_value")):
                r["mirrored_old_value"], r["mirrored_old_range"] = u.mirrored_value, u.mirrored_range
            r["reason"] = ("all-chips headline: China now on the US's definition (the old number compared frontier-usable China with "
                           "all-chips US; mirrored_old_value = the old number on one definition); " + r["reason"]) if r["changed"] == "y" else r["reason"]
        r["unlike_source"] = ";".join(x for x in (r.get("unlike_source", ""), f"UNLIKE_PUBLISHED.csv line {u._n}") if x)

    def note_key(note: str):
        ks = re.findall(r"\b((?:lead_years|multiple|us_installed|china_installed|net_gap_share_pos|net_gap)[a-z0-9_]*)", note)
        if not ks:
            return None
        k = ks[0].replace("_pkg_", "_ndaa_").replace("added_pkg", "added_ndaa")
        if k in N.index:
            return k
        k2 = re.sub(r"_20\d\d$", "_2030", k) if k.startswith("net_gap") else k
        return k2 if k2 in N.index else (k + "_2030" if k + "_2030" in N.index else None)

    for _, u in unlike_text.iterrows():
        w = u["where"]
        fname = Path(w.split("::")[-1]).name
        is_rel = "/release/compute-model" in w
        is_cts = "cts_pack" in w
        is_draft = "::" in w
        unl = "yes" if u._unl else "no"
        pid0 = u.id.split()[0].split("|")[0].strip()
        # (a) caption / footnote numbers of the article (9 Dec pack = the Docs; v1.0.0 outputs = the repo's copy)
        if fname in ("captions.txt", "footnotes.txt") and not is_cts:
            P = para.get((fname, pid0))
            if P is None:
                continue
            base = P["rel"] if is_rel else P["d9"]
            sp = span_in(base, u.old_text)
            gs = [g for g in T.groups(base) if sp and sp[0] <= g[1] < sp[1]] if sp else []
            if base != P["pub"] and gs:  # 9 Dec variant: map its groups onto the published paragraph by alignment
                amap = {a[1]: b for a, b in T.align(base, P["pub"]) if a and b}
                gs_pub = [amap.get(g[1]) for g in gs]
            else:
                gs_pub = gs
            # the number the UNLIKE row is about: the group whose central is its old_value (else every group of the phrase), and a
            # bare range printed right after it ('34x (5-95%: 17-68)'); only the central's row carries the mirrored value
            ov = num(u.old_value)
            sel = [k for k, g in enumerate(gs) if ov is not None and T.central(g[0]) == ov] or list(range(len(gs)))
            rng = [k + 1 for k in sel if k + 1 < len(gs) and gs[k + 1][1] - gs[k][2] <= 15 and re.search(r"\d-", gs[k + 1][0])
                   and k + 1 not in sel]
            hit = [(r, k in sel) for k in sel + rng if gs_pub[k] for r in sec1_rows(fname, pid0, gs_pub[k][1])]
            if is_rel and P["src"].startswith("public repo"):  # the Docs' rows read this v1.0.0 wording: its mirrored values win
                for r, c in hit:
                    mark(r, u, mirrored=c, force=c)
            if not is_rel:
                if hit:
                    for r, c in hit:
                        mark(r, u, mirrored=c)
                    continue
                # a phrase with no number (A1 'four files ...'): one row, wording kept, flagged
                doc = docs_for(pid0)[0]
                ot = base[sp[0]:sp[1]] if sp else strip_gloss(u.old_text)
                newsp = span_in(P["new"], ot)
                add(doc, f"{pid0}", ot, ot if newsp else "(sentence reworded; see the new caption)", None, None,
                    "wording unchanged; the definition fix is in this caption's numbers and its stock label (now 'installed AI chips, "
                    "all cluster sizes' on both sides)", unl, changed="n" if newsp else "y", source_file=fname, old_source="9 Dec pack",
                    old_context=u.note[:200], new_context="", key="", unit="", mirrored_old_value=u.mirrored_value or "n/a: no number in this phrase",
                    mirrored_old_range=u.mirrored_range, keep_reason=True, unlike_source=f"UNLIKE_PUBLISHED.csv line {u._n}",
                    apply="none: wording unchanged", why_not="")
                continue
            # the public repo's outputs/ copy: one row per phrase, verbatim, new text substituted from the section-1 alignment
            if not sp:
                ot, nt, nv = strip_gloss(u.old_text), "(phrase not found verbatim in v1.0.0 outputs)", None
            else:
                ot = base[sp[0]:sp[1]]
                pmap = {a[1]: b for a, b in P["pairs"] if a}
                out, last, nv = [], sp[0], None
                for k, (g, gp) in enumerate(zip(gs, gs_pub)):
                    b = pmap.get(gp[1]) if gp else None
                    out += [base[last:g[1]], b[0] if b else g[0]]
                    if b and (nv is None or k in sel[:1]):
                        nv = printed_value(b[0])
                    last = g[2]
                out.append(base[last:sp[1]])
                nt = "".join(out)
            r = add("public repo v1.0.0", f"outputs/{fname} {u.id}", ot, nt, num(u.old_value), nv,
                    (R.classify(nt) if nt != ot else "unchanged"), "no", figure_id=figure_id(pid0), source_file=w,
                    old_source="public repo v1.0.0 outputs", old_context=u.id, new_context="", key="", unit="")
            mark(r, u)
            continue
        # (b) ARTICLE_NUMBERS keys: fold into section 2 (9 Dec pack) / section 6 (v1.0.0 outputs)
        if fname == "ARTICLE_NUMBERS.csv" and not is_draft:
            # v1.0.0 copy -> the repo's rows and the Doc rows whose old text reads v1.0.0; 9 Dec copy -> the Doc rows reading 9 Dec
            hit = [r for r in rows if r.get("_ko") == u.id and (
                (r.get("_sec") == 6 and is_rel) or (r.get("_sec") == 2 and r["old_source"].startswith("public repo") == is_rel))]
            for r in hit:
                mark(r, u)
            if not is_rel and not hit:  # the Doc row reads the v1.0.0 copy (it differs): flag only; the v1.0.0 copy gives the mirror
                hit = [r for r in rows if r.get("_ko") == u.id and r.get("_sec") == 2]
                for r in hit:
                    mark(r, u, mirrored=False)
                    r["old_context"] += f" [the 9 Dec pack printed {u.old_value} here; the published v1.0.0 value is kept]"
            if hit:
                continue
        # (c) FILL keys
        if fname.startswith("FILL_") and not is_rel:
            hit = [r for r in rows if r.get("_sec") == 3 and r.get("_key") == u.id]
            for r in hit:
                mark(r, u)
            if hit:
                continue
        # (d) everything else: its own row
        doc = ("CTS pack" if is_cts else "public repo v1.0.0" if is_rel else
               (docs_for(pid0)[0] if re.match(r"A\d+", pid0) else key_doc(u.id + " " + u.note, u.old_text)))
        nk = newmap.get(u.id)
        nt = an_text(nk, str(nk.get("unit", ""))) if nk is not None else ""
        why = ("all-chips headline: China now on the US's definition; " if u._unl else "") + u.note
        nv, nctx, chg = (num(nk.get("p50")) if nk is not None else None), "", ("y" if u._unl else "n")
        apply_, why_not, fid, ot = "", "", "", u.old_text
        if not is_cts and not fname.endswith((".csv", ".gz", ".svg")):  # the verbatim stretch of the source file (A05)
            vt = _read(w)
            sp = span_in(vt, u.old_text) if vt else None
            if sp:
                ot = vt[sp[0]:sp[1]]
        cn = cts_new(fname, u.id, u.old_text, u.old_value) if (not nt and is_cts and cts_new) else None
        if cn:  # packs2: the CTS rows with no headline.csv key get their value from the new CTS pack's files
            nt, nv, nctx, pk = cn
            if "_data.csv" in w:
                chg = "n" if abs(round(nv, 3) - float(u.old_value)) < 0.0015 else "y"
            else:
                chg = "n" if _norm(nt) == _norm(u.old_text) else "y"
            why = (("definition unchanged (both sides already all chips); value moved: " if not u._unl else why + "; ")
                   + R.classify(f"{'US ÷ China multiple' if u.id.startswith('G3') else 'years behind'} {u.id} {u.old_text}", "", already_all=True) + (PKG_NOTE if pk else "")
                   + ("; the package's addition is now the median of the per-draw difference (was a difference of medians)" if "adds" in u.old_text else ""))
        elif is_cts and nk is not None:
            ov0 = num(u.old_value)
            chg = "y" if (nv is not None and ov0 is not None and abs(nv - ov0) > 0.005 * max(1.0, abs(ov0))) else chg
        elif fname.endswith("_data.csv") and re.match(r"A\d+", pid0):  # a figure's data file: the end-2030Q4 point
            fid = figure_id(pid0)
            pt = data_point(NEW / "figures" / fname, u.id)
            unit = "x" if "multiple" in u.id.lower() else "years" if "years" in u.id.lower() else "M H100e"
            if fig_num(pid0) == 18:
                nt, apply_, why_not = "(A18 withdrawn)", "none: A18 is withdrawn (in neither Doc)", "A18 withdrawn"
            elif pt is not None:
                nt = f"{fmt(pt.p50, unit)} ({fmt(pt.p05, unit)}-{fmt(pt.p95, unit)}) at end-2030Q4"
                nv, nctx = float(pt.p50), f"new figures/{fname}, end-2030Q4 point"
                ot = f"{fmt(float(u.old_value), unit)} at end-2030Q4" if u.old_value else u.old_text
                chg = "n" if fmt(float(u.old_value), unit) == fmt(pt.p50, unit) else "y" if u.old_value else chg
                apply_ = "replace the figure file (the number itself is in the caption rows of this figure)"
            else:
                nt = "(series not plotted in the new figure)"
                apply_, why_not = "none: series not in the new data file", f"no row '{u.id}' at end-2030Q4 in the new figures/{fname}"
        elif is_draft:  # unpublished drafts (article_build tgz): value from the new key, wording kept
            k = note_key(u.note) or (u.id.split("|")[-1].strip() if "|" in u.id else None)
            n = N.loc[k] if k and k in N.index else None
            if n is not None:
                nt0 = an_text(n, str(n.get("unit", "")))
                vals = [num(n.get("p50")), num(n.get("p05")), num(n.get("p95"))]
                st = _subst(ot, [v for v in vals if v is not None]) if all(v is not None for v in vals) else None
                nt, nv = (st or nt0), num(n.get("p50"))
                nctx = f"new key {k}: {nt0}"
                chg = "n" if nt == ot else "y"
            else:
                nt = "(no new key for this draft number)"
            doc = key_doc(k or "", u.old_text) if k else doc
            if re.search(r"exceeds the West's|West's delay", u.old_text):
                doc = "retaliation companion"
            apply_ = "none: draft text (article_build_2026-12-09.tgz), not the published Doc"
            why_not = "the published wording of this number has its own rows (caption / ARTICLE_NUMBERS key " + (k or "?") + ")"
        elif is_rel and fname == "README.md":
            k = note_key(u.note)
            n = N.loc[k] if k and k in N.index else None
            if n is not None:
                nt = (f"(1.1.0 README: bullet replaced; the like-for-like value is {an_text(n, str(n.get('unit', '')))})")
                nv = num(n.get("p50"))
            apply_, why_not = NOT_DOC, "README bullet describes the 1.0.0 change; superseded by the 1.1.0 CHANGELOG"
        elif is_rel and fname == "GRID.csv.gz":
            nt = "(the 1.1.0 GRID.csv.gz: same cells rebuilt on grid-20261218-4b99f683)"
            apply_, why_not = NOT_DOC, "2,214 / 1,230 built cells per line, no single value: the whole file is replaced"
        elif is_rel:
            nt = "(the 1.1.0 file is rebuilt from grid-20261218-4b99f683)"
            apply_, why_not = NOT_DOC, ("a v1.0.0 document regenerated as a whole in 1.1.0; the definition audit found this number "
                                        "unchanged in definition (" + u.note.split(".")[0][:90] + ")")
            chg = "not tracked"
        if not nt:
            nt = "(no like-for-like key in the new pack)"
            why_not = why_not or "no new key or file row for this number"
        r = add(doc, f"{fname} {u.id}", ot, nt, num(u.old_value), nv, why, unl, figure_id=fid, source_file=w,
                old_source="published (merge_mirror UNLIKE_PUBLISHED.csv)" if not is_draft else "DRAFT (article_build tgz; not the published Doc)",
                old_context=u.old_text if ot != u.old_text else "", new_context=nctx, key=u.id, keep_reason=True, changed=chg,
                apply=apply_, why_not=why_not)
        r["unlike_definition"] = "no"
        mark(r, u)

    # 5. CTS pack headline
    if (CTSO / "headline.csv").exists() and (CTSN / "headline.csv").exists():
        kc = ["quantity", "scenario", "date", "unit"]
        ho = pd.read_csv(CTSO / "headline.csv").drop_duplicates(kc).set_index(kc)
        hn = pd.read_csv(CTSN / "headline.csv").drop_duplicates(kc).set_index(kc)
        for k in sorted(set(ho.index) | set(hn.index), key=str):
            o = ho.loc[k] if k in ho.index else None
            n = hn.loc[k] if k in hn.index else None
            unit = k[3]
            nt = an_text(n, unit) if n is not None else "(dropped)"
            nv = num(n.get("p50")) if n is not None else None
            add("CTS pack", "headline.csv " + " | ".join(map(str, k)), an_text(o, unit) if o is not None else "(new row)",
                nt, num(o.get("p50")) if o is not None else None, nv if nv is not None or nt.startswith("(") else nt,
                R.classify(" ".join(map(str, k)), unit, already_all=True)
                + (PKG_NOTE if (k[1] != "No new controls" and re.search(r"US|West|multiple|behind", k[0])) else ""), "no", figure_id="",
                source_file="headline.csv", old_source="CTS pack 9 Dec", old_context="", new_context="", key=" | ".join(map(str, k)), unit=unit)

    finish(rows, TAIL, OUT, OLD, REL, CTSO)


COLUMNS = [
    ("doc", "where the number is published: NDAA article / retaliation companion (the two Google Docs), public repo v1.0.0, CTS pack"),
    ("para_or_figure_id", "caption / footnote id (A15, A15.1), or 'ARTICLE_NUMBERS <key>' / 'FILL_A2.csv <key>' (with the captions it appears in), or the file and its id"),
    ("old_text", "the text as published (see old_text_kind); one row per published location; the public repo v1.0.0 wording where it differs from the 9 Dec pack (the 9 Dec variant is in old_context)"),
    ("old_value / new_value", "the value as printed at the precision rules (the central; the printed range where the number is a range only)"),
    ("new_text", "the replacement at the precision rules; '(deleted: ...)' = no counterpart in the new text"),
    ("figure_id / caption_tail", "the figure the number feeds; caption_tail is the new caption tail, on every Doc row that feeds a figure (blank figure_id = a text-only number)"),
    ("apply", "what to do in the Doc: 'replace old_text with new_text'; 'add' / 'delete' (replace the whole paragraph with the new captions.txt / footnotes.txt text); 'replace the figure file'; 'none: <why>' (unchanged, withdrawn, draft, or not a Doc edit)"),
    ("why_not", "for rows that cannot be applied as a find-and-replace, why"),
    ("reason", "which merged change moved the number (attribution run, same draws)"),
    ("unlike_definition / mirrored_old_value / mirrored_old_range", "yes = the published number compared unlike stock definitions (merge_mirror UNLIKE_PUBLISHED.csv, note not 'unchanged'); the old number on one definition. Only yes rows carry a mirrored value"),
    ("changed", "y / n; 'not tracked' = a v1.0.0 document regenerated as a whole in 1.1.0 (definition unchanged)"),
    ("unlike_source", "the UNLIKE_PUBLISHED.csv line(s) folded into this row"),
    ("old_text_kind", "verbatim (found in the published file) or constructed (from a CSV row / data point) or NOT verbatim (merge_mirror's description; never a Doc row)"),
]


# ------------------------------------------------------------------ old_text: verbatim or constructed (final check A05)
_TXT = {}


def _read(path: str):
    if path not in _TXT:
        import gzip
        import html
        import tarfile
        t = None
        try:
            if "::" in path:
                tgz, mem = path.split("::")
                with tarfile.open(tgz) as tf:
                    for m in tf.getmembers():
                        if m.name.endswith(mem):
                            t = tf.extractfile(m).read().decode("utf8", "replace")
                            break
            elif path.endswith(".gz"):
                t = gzip.open(path, "rt").read()
            else:
                t = Path(path).read_text(encoding="utf8", errors="replace")
            t = html.unescape(t) + "\n" + t if t else t
        except OSError:
            t = None
        _TXT[path] = t
    return _TXT[path]


def old_kind(r, OLD, REL, CTSO) -> str:
    ot, sf, src = str(r.old_text), str(r.source_file), str(r.old_source)
    if ot.startswith("(") and ot.endswith(")"):
        return "none (a new number)"
    if sf in ("captions.txt", "footnotes.txt"):
        base = REL if src.startswith("public repo") else OLD
        t = _read(str(base / sf))
        return ("verbatim: a number group of the published paragraph (old_context shows the words around it)" if t and ot in t
                else "NOT verbatim in " + sf)
    if sf.startswith("FILL_"):
        t = _read(str(OLD / sf))
        return "verbatim: the FILL value_text filled into the Doc (9 Dec pack)" if t and ot in t else "NOT verbatim in " + sf
    if "ARTICLE_NUMBERS" in sf or sf == "headline.csv":
        return "constructed: the CSV row printed at the precision rules (find the number in the Doc prose; old_context names it)"
    if "_data.csv" in sf and " at end-2030Q4" in ot:
        return "constructed: the end-2030Q4 point of the figure's data file"
    if sf.startswith("/") or "::" in sf:
        t = _read(sf)
        if t and (ot in t or ot.replace("×", "x") in t):
            return "verbatim: " + ("draft (article_build tgz)" if "::" in sf else "the published file")
        if "_data.csv" in sf or sf.endswith(".svg") or sf.endswith(".gz"):
            return "constructed: a data-file series / cell label (no Doc text)"
        return "NOT verbatim: merge_mirror's description of the location (see old_context)"
    return ""


# ------------------------------------------------------------------ the final pass: apply / why_not, caption tail, checks
def finish(rows, TAIL, OUT, OLD, REL, CTSO):
    d = pd.DataFrame(rows)
    for c in ("apply", "why_not", "unlike_source", "mirrored_old_value", "mirrored_old_range"):
        if c not in d.columns:
            d[c] = ""
    d = d.fillna({c: "" for c in ("apply", "why_not", "unlike_source", "mirrored_old_value", "mirrored_old_range")})
    d["new_text"], d["old_text"] = d.new_text.fillna("").astype(str), d.old_text.fillna("").astype(str)
    a18 = d.para_or_figure_id.str.match(r"^A18(\b|\.)") | (d.figure_id == "A18")
    for i, r in d.iterrows():
        if a18[i] and r.doc in ("NDAA article", "retaliation companion"):
            d.at[i, "apply"], d.at[i, "why_not"] = "none: A18 is withdrawn (in neither Doc)", "A18 withdrawn"
            continue
        if r["apply"]:
            continue
        doc_ok = r.doc in ("NDAA article", "retaliation companion")
        if r.changed == "n":
            d.at[i, "apply"] = "none: unchanged"
        elif r.doc == "CTS pack":
            d.at[i, "apply"] = CTS_DOC
        elif r.doc == "public repo v1.0.0":
            d.at[i, "apply"] = NOT_DOC
        elif str(r.old_text).startswith("(not in the old text)") or str(r.old_text) in ("(new key)", "(new row)"):
            d.at[i, "apply"] = (f"add: a new number; replace the whole {r.para_or_figure_id} paragraph with the new {r.source_file}"
                                if r.source_file in ("captions.txt", "footnotes.txt") else "add: a new number (no old text in the Doc)")
        elif str(r.new_text).startswith("(deleted") or str(r.new_text) == "(dropped)":
            d.at[i, "apply"] = (f"delete: replace the whole {r.para_or_figure_id} paragraph with the new {r.source_file}"
                                if r.source_file in ("captions.txt", "footnotes.txt") else "delete: the number is no longer reported")
            d.at[i, "why_not"] = d.at[i, "why_not"] or "the new text has no counterpart of this number"
        elif doc_ok and str(r.para_or_figure_id).startswith("ARTICLE_NUMBERS"):
            d.at[i, "apply"] = ("replace old_text with new_text at the Doc sentence that quotes this key (locate it by old_context; not a "
                                "find-and-replace of every occurrence)"
                                + ("; its caption occurrences are covered by the caption rows of the figures named in para_or_figure_id"
                                   if " (in " in str(r.para_or_figure_id) else ""))
        elif doc_ok:
            d.at[i, "apply"] = "replace old_text with new_text"
    # a constructed old_text that recurs with another replacement is ambiguous out of context: say so
    kr = d[d["apply"].str.startswith("replace old_text with new_text at the Doc sentence")]
    for ot, g in kr.groupby("old_text"):
        if g.new_text.nunique() > 1:
            for i in g.index:
                others = ", ".join(f"{d.at[j, 'key']} -> {d.at[j, 'new_text']}" for j in g.index if j != i and d.at[j, "new_text"] != d.at[i, "new_text"])
                d.at[i, "why_not"] = (d.at[i, "why_not"] + "; " if d.at[i, "why_not"] else "") + \
                    f"ambiguous out of context: the same old text has other replacements ({others[:300]})"
    # the caption tail goes on every row of a figure's caption / data / ARTICLE_NUMBERS key that feeds a figure, in the Docs
    d["caption_tail"] = [TAIL if (f and doc in ("NDAA article", "retaliation companion")) else "" for f, doc in zip(d.figure_id, d.doc)]
    # mirrored values only on unlike rows; an unlike row with no single number says why
    d.loc[d.unlike_definition != "yes", ["mirrored_old_value", "mirrored_old_range"]] = ""
    nomir = (d.unlike_definition == "yes") & (d.mirrored_old_value.astype(str) == "")
    d.loc[nomir, "mirrored_old_value"] = [("n/a: per-cell (GRID file; mirrored cell by cell in merge_mirror)" if "GRID" in s else
                                          "n/a: no number in this phrase" if not re.search(r"\d", t) else
                                          "n/a: range-only number; the mirrored central is on the row of its central")
                                         for s, t in zip(d.loc[nomir, "source_file"], d.loc[nomir, "old_text"])]
    # values as printed (precision rules): new_value / old_value from the text where the text starts with a number
    for col, tcol in (("new_value", "new_text"), ("old_value", "old_text")):
        pv = d[tcol].map(printed_value)
        has = pv.notna() & ~d[tcol].str.startswith("(")
        d.loc[has, col] = pv[has]

    def r1(v):
        if isinstance(v, float) and v == v:
            return round(v, 1) if abs(v) >= 0.95 else float(f"{v:.2g}")
        return v
    d["new_value"], d["old_value"] = d.new_value.map(r1), d.old_value.map(r1)
    # changed rows: a value or a reason
    d["new_text"] = d.new_text.fillna("").astype(str)
    d["old_text"] = d.old_text.fillna("").astype(str)
    ch = d.changed == "y"
    nonum = ch & (d.new_value.astype(str).isin(["", "None", "nan"])) & d.why_not.eq("")
    d.loc[nonum & d.new_text.str.startswith("(deleted"), "why_not"] = "the new text has no counterpart of this number"
    d.loc[nonum & ~d.new_text.str.startswith("(deleted"), "why_not"] = "no number in the new text (wording only)"
    d["old_text_kind"] = [old_kind(r, OLD, REL, CTSO) for _, r in d.iterrows()]
    d = d.drop(columns=[c for c in d.columns if c.startswith("_")])
    lead = ["doc", "para_or_figure_id", "old_text", "old_value", "new_value", "new_text", "figure_id", "caption_tail", "apply",
            "why_not", "reason", "unlike_definition", "mirrored_old_value", "mirrored_old_range"]
    d = d[lead + [c for c in d.columns if c not in lead]]
    # precision checks (months at most 1 decimal; no '-0.0') on what Blob would paste
    bad = d[d["apply"].str.startswith(("replace", "add")) & d.new_text.astype(str).str.contains(r"\d\.\d{2,}\s*months|-0\.0\b", regex=True)]
    assert bad.empty, bad[["para_or_figure_id", "new_text"]].to_string()
    placeholder = d.new_text.astype(str).str.contains("key not in the new ARTICLE_NUMBERS", regex=False)
    assert not placeholder.any()
    d.to_csv(OUT, index=False)
    pd.DataFrame(COLUMNS, columns=["column", "meaning"]).to_csv(Path(OUT).with_name("NUMBERS_DIFF_COLUMNS.csv"), index=False)
    print(len(d), "rows;", (d.changed == "y").sum(), "changed;", (d.unlike_definition == "yes").sum(), "unlike;",
          d.doc.value_counts().to_dict(), d["apply"].str.split(":").str[0].value_counts().to_dict())


if __name__ == "__main__":
    main()
