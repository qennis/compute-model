"""The richer robustness verdicts (D-HC-11; model.verdicts) as Markdown, for the model card and the report: the full-set verdict is
stated first by the caller; these lines follow it (robust false, the certification scenarios, the live set, the robust floors of the
headline cells and their binding specs)."""

from __future__ import annotations

import re
from collections.abc import Callable
from pathlib import Path

import numpy as np
import pandas as pd

from model import mcerror as MC
from model import verdicts as V

ROOT = Path(__file__).resolve().parents[2]
_EMPTY = pd.Series(dtype=float)
PAIRS = (
    ("hold, none", "M", "TC"),
    ("fold, none", "M-fold", "TCf"),
    ("hold, mix", "M-mix", "TC"),
    ("fold, mix", "M-mix-fold", "TCf"),
    ("hold, full priority", "M-full", "TC"),
    ("fold, full priority", "M-full-fold", "TCf"),
)  # the mix pairs: D257


def tables(run: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    """The run's ROBUSTNESS_VERDICTS.csv and ROBUSTNESS_FLOORS.csv, or the same computed from its ROBUSTNESS.csv (older runs)."""
    return V.from_run(ROOT / "runs" / run)


def share2(x: float) -> str:
    """A share to two decimals, the exact share rounded half up (0.345 -> 0.35), the same rounding as decision_brief.pct's whole
    percentages (model.verdicts writes its binding lists with f"{x:.2f}", which can give 0.34 beside the brief's 35%)."""
    from decimal import ROUND_HALF_UP, Decimal

    x = float(x)
    return "n/a" if x != x else str(Decimal(repr(x)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def _all_draws(shares: pd.DataFrame) -> pd.DataFrame:
    return shares[shares.condition == "all draws"] if "condition" in shares.columns else shares


def claim_lows(shares: pd.DataFrame) -> dict[str, pd.Series]:
    """{claim: each spec's smallest share} over the run's ROBUSTNESS.csv, all draws, in one pass (rebind's lookup, so that
    rebind_tables does not scan the whole table once per claim). Each claim's rows in the file's order, as the per-claim filter
    gives them: the same minima."""
    return {c: g.groupby("spec").share.min() for c, g in _all_draws(shares).groupby("claim", sort=False)}


def rebind(text, shares: pd.DataFrame | None, claim: str, lows: dict[str, pd.Series] | None = None) -> str:
    """'spec (0.34); ...' -> 'spec (0.35); ...': each binding share re-read from the run's ROBUSTNESS.csv (the claim's smallest share
    for the spec over the bottleneck rules, all draws, as model.verdicts takes it) and printed with share2; a share the file lacks is
    left as written. `lows` (claim_lows(shares)) saves the scan of the table."""
    if not isinstance(text, str) or shares is None:
        return text
    if lows is not None:
        low = lows.get(claim, _EMPTY)
    else:
        x = _all_draws(shares)
        low = x[x.claim == claim].groupby("spec").share.min()

    def one(part: str) -> str:
        m = re.match(r"^(\S+) \(([\d.]+)\)$", part)
        return f"{m.group(1)} ({share2(low[m.group(1)])})" if m and m.group(1) in low.index else part

    return "; ".join(one(q) for q in text.split("; "))


def rebind_tables(v: pd.DataFrame, f: pd.DataFrame, shares: pd.DataFrame | None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """The verdict and floors tables with their binding lists re-rounded from the run's shares (rebind); unchanged without them."""
    if shares is None:
        return v, f
    lows = claim_lows(shares)
    v = v.copy()
    if "binding_specs" in v.columns:
        v["binding_specs"] = [rebind(b, shares, c, lows) for b, c in zip(v.binding_specs, v.claim)]
    f = f.copy()
    if {"binding_above", "next_threshold", "measure", "q_since_cut", "allied", "retaliation"} <= set(f.columns):
        f["binding_above"] = [
            rebind(
                r.binding_above, shares, f"relative delay ({r.measure}) > {r.next_threshold:g} months at {r.q_since_cut}q, {r.allied}, {r.retaliation}", lows
            )
            if r.next_threshold == r.next_threshold
            else r.binding_above
            for r in f.itertuples()
        ]
    return v, f


def scenarios(v: pd.DataFrame) -> list[str]:
    """The certification scenarios the verdict table reads (its reading_* columns but reading_live)."""
    return [c[len("reading_") :] for c in v.columns if c.startswith("reading_") and c != "reading_live"]


def _cell(f: pd.Series, name: str) -> str:
    lo, hi = f.get(f"floor_{name}", np.nan), f.get(f"ceiling_{name}", np.nan)
    a = f"> {lo:g}" if lo == lo else "none"
    b = f"not > {hi:g}" if hi == hi else ""
    return a + (f"; {b}" if b else "")


def run_specs(run: str) -> list[str] | None:
    """The specifications the run's robustness table read (its ROBUSTNESS.csv), or None where the file is not here."""
    p = ROOT / "runs" / run / "ROBUSTNESS.csv"
    return list(dict.fromkeys(pd.read_csv(p, usecols=["spec"]).spec)) if p.exists() else None


def lines(
    v: pd.DataFrame,
    f: pd.DataFrame,
    classes: pd.DataFrame | None = None,
    quarters=(16, 28),
    specs=None,
    mc: Callable[[pd.Series, str], list[str]] | None = None,
    n_draws: int | None = None,
    fragile_share: float | None = None,
) -> list[str]:
    """The verdict lines that follow the full-set verdict: robust false, the certification scenarios, the live set and the floors.

    specs: the run's specifications (run_specs); the live set's count of superseded specifications is then the number the
    verdict table left out of this run's set (D-HC-23), not the current classification's total.

    mc(floor row, set name) (FIX-062) gives the notes of a floors-table cell whose reading rests on a share within Monte
    Carlo error of its line (decision_brief.reading_mc_notes, the brief's check); such a cell is marked and its notes listed under
    the table (the cell's check covers the next threshold's smallest share, which the last column names). n_draws and
    fragile_share mark each share of the binding line within 2 binomial s.e. of the fragile line (as the brief's share_mc, on the
    same two-decimal shares)."""
    classes = V.load_classes() if classes is None else classes
    n = len(v)
    rb, rf = int((v.verdict == "robust").sum()), int(v.robust_false.sum())
    sc = scenarios(v)
    gone = classes.loc[classes["class"] == "superseded on evidence", "spec"].tolist()
    gone_all = set(gone)
    if specs is not None:
        gone = [s for s in gone if s in set(specs)]
    count = lambda col: v[col].value_counts()
    live = count("reading_live") if "reading_live" in v.columns else pd.Series(dtype=int)
    out = [
        f"- Read two-sided (D-HC-11; the verdict above is unchanged and is the gate): {rf:,} of the {n:,} claims are **robustly false** "
        f"(they hold in at most 10% of draws under every specification and bottleneck rule), so {rb + rf:,} robust statements, {rb} of them "
        "positive."
    ]
    if sc:
        out.append(
            "- Within each certification scenario (the cert_* specifications as conditions; never drawn, never averaged): "
            + "; ".join(
                f"{s}{' (default: every other specification, every slice)' if i == 0 else ''} {int(count('reading_' + s).get('robust', 0))} "
                f"robust, {int(count('reading_' + s).get('robust false', 0)):,} robust false"
                for i, s in enumerate(sc)
            )
            + ". A scenario other than the default has only its own specification, at the default structure and the lead slice, so its "
            "verdicts rest on far fewer specifications than the default's."
        )
    if len(live):
        # one name per set: this is the live set over all scenarios; the brief's is the live set within the default scenario
        out.append(
            f"- Live set, all scenarios (information, not the gate): without the {len(gone)} specifications superseded on evidence "
            "(`validation/robustness/spec_classes.csv`, classified mechanically from the deviations), "
            f"{int(live.get('robust', 0))} robust, {int(live.get('in between', 0))} in between, {int(live.get('fragile', 0)):,} fragile, "
            f"{int(live.get('robust false', 0)):,} robust false (each claim's two-sided reading, robust false taken out of "
            "fragile, as the full set's reading above; FIX-072, AR6 M6)."
        )
    h = f[f.headline & f.q_since_cut.isin(quarters)]
    if len(h):
        names = ["full"] + sc + (["live"] if "floor_live" in f.columns else [])
        out += [
            "",
            'Robust floors of the headline cells (installed compute): the largest threshold the claim "relative delay > X months" '
            'clears as robust, then the smallest it clears as robust false ("not > Y"); "none": no threshold robust. The last column '
            "names the specifications that keep the next threshold from being robust, lowest share of draws first (full set).",
            "",
            "| Pair | Quarters | "
            + " | ".join("Full set" if x == "full" else ("Live set (all scenarios)" if x == "live" else x) for x in names)
            + " | Binding the next threshold |",
            "|---|---|" + "---|" * (len(names) + 1),
        ]
        marked = []
        for label, a, r in PAIRS:
            for k in quarters:
                x = h[(h.allied == a) & (h.retaliation == r) & (h.q_since_cut == k)]
                if len(x):
                    x = x.iloc[0]
                    nxt = f"> {x.next_threshold:g}: {label_superseded(x.binding_above, gone_all, classes)}" if x.next_threshold == x.next_threshold else ""
                    cells = []
                    for nm in names:
                        notes = mc(x, nm) if mc is not None else []
                        cells.append(_cell(x, nm) + (" (MC)" if notes else ""))
                        if notes:
                            set_name = "full set" if nm == "full" else ("live set (all scenarios)" if nm == "live" else nm)
                            marked.append(f"{label}, {k} q, {set_name}: " + "; ".join(notes))
                    out.append(f"| {label} | {k} | " + " | ".join(cells) + f" | {nxt} |")
        if mc is not None:
            out += [
                "",
                (
                    f"(MC): the reading rests on a share within Monte Carlo error of its line (two binomial standard errors at the "
                    f"line{f', {n_draws:,} draws' if n_draws else ''}; FIX-054, FIX-062), so the floor or ceiling could move by one "
                    f"threshold: " + "; ".join(marked) + "."
                )
                if marked
                else "No cell of the table rests on a share within Monte Carlo error of its line (FIX-062).",
            ]
    claim = "relative delay (installed) > 1 months at 16q, M, TC"
    b = v[(v.claim == claim) & (v.verdict == "fragile")]
    if len(b):
        top = "; ".join(b.binding_specs.iloc[0].split("; ")[:6])
        if n_draws and fragile_share is not None:
            top = _mark_shares(top, fragile_share, n_draws)
        top = label_superseded(top, gone_all, classes)
        out += [
            "",
            f'Binding specifications of the headline "> 1 month at 16 quarters, hold, no reallocation" (every specification under '
            f"which it holds in under 70% of draws, lowest first; {int(b.n_binding.iloc[0])} in all): {top}.",
        ]
    return out


def superseded_label(classes: pd.DataFrame | None, spec: str) -> str:
    """The label of a spec superseded on evidence: 'superseded by a fix (FIX-nnn)' where its class's reason cites a FIX entry (it was
    replaced for a defect, not because the world ruled it out; FIX-072), else 'superseded on evidence'."""
    if classes is not None and "reason" in classes.columns and spec in set(classes.spec):
        m = re.search(r"cites (FIX-\d+)", str(classes.set_index("spec").loc[spec, "reason"]))
        if m:
            return f"superseded by a fix ({m.group(1)})"
    return "superseded on evidence"


def label_superseded(text, gone: set[str], classes: pd.DataFrame | None = None) -> str:
    """'spec (0.68, ...)' -> 'spec (0.68, ...; superseded on evidence)' for each listed spec of that class (FIX-069: the binding
    lists name the class, as the brief's upper tail does); 'superseded by a fix (FIX-nnn)' where the class's reason cites one."""
    if not isinstance(text, str):
        return ""

    def one(part: str) -> str:
        m = re.match(r"^(\S+) \((.*)\)$", part)
        return f"{m.group(1)} ({m.group(2)}; {superseded_label(classes, m.group(1))})" if m and m.group(1) in gone else part

    return "; ".join(one(p) for p in text.split("; "))


def _mark_shares(text: str, line: float, n: int) -> str:
    """'spec (0.68)' -> 'spec (0.68, within MC error of 70%)' for each share within 2 binomial s.e. (at the line) of the line
    (FIX-062; the brief's share_mc)."""

    def one(m):
        x = float(m.group(1))
        return f"({m.group(1)}, within MC error of {100 * line:.0f}%)" if MC.share_close(x, line, n) else m.group(0)

    return re.sub(r"\((\d*\.\d+)\)", one, text)
