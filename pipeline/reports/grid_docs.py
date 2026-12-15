"""The generated docs from a restructure grid run (D-RS-DOCS-01): docs/MODEL_CARD.md, docs/DECISION_BRIEF.md, docs/GAP_LIST.md.

A grid run (grid-YYYYMMDD-xxxxxxxx, built by python -m grid.build) has no p6 ROBUSTNESS tables, so the model card and the brief are
written here from the grid's own files; the gap list keeps its evidence-database sections (pipeline.reports.gap_list) and takes its
grid lines from here. Every number is read from these files at render time, none is typed in:

    grid/GRID_MANIFEST.json, grid/GRID.csv, grid/GRID_CTS_PROBE.csv, validation/restructure/waterfall/WATERFALL.csv,
    validation/restructure/px/CTS_INDEPENDENCE_px*.csv (each row's status as grid/cts_dep.load_status says wins, so a later file
    under validation/restructure/CTS_INDEPENDENCE*.csv overrides it; D-RS-EUNDO-01c), validation/restructure/docs/OPEN_ITEMS.csv,
    validation/restructure/b4a/CONSISTENT_SLICE_SIZES.csv, validation/restructure/adversary/CHALLENGE_NUMBERS.csv (AN-08's paired
    fade share), and the run's own configs/toy.yaml (git show <the manifest's commit>).

The run is --grid-run ID, else the canonical run in evidence/tables/run_roles.csv when that is a grid run. A run that is not canonical
needs --pending; the documents then say "pending canonical". The manifest's run_id must be the run asked for.

Usage:
    python -m pipeline.reports.grid_docs                         # at the freeze, after register-canonical: all three into docs/
    python -m pipeline.reports.grid_docs --grid-run grid-20261205-fffbc899 --pending --out-dir validation/restructure/docs/drafts
    python -m pipeline.reports.grid_docs --figures               # also the figures into docs/figures/, linked (D-RS-FIG-01)
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[2]
GRID = ROOT / "grid"
MANIFEST = GRID / "GRID_MANIFEST.json"
WATERFALL = ROOT / "validation" / "restructure" / "waterfall" / "WATERFALL.csv"
PX = ROOT / "validation" / "restructure" / "px"
OPEN_ITEMS = ROOT / "validation" / "restructure" / "docs" / "OPEN_ITEMS.csv"
SLICES = ROOT / "validation" / "restructure" / "b4a" / "CONSISTENT_SLICE_SIZES.csv"
MEASURE = ROOT / "validation" / "restructure" / "b4a" / "CONSISTENT_MEASURE.csv"  # D-RS-B4A-04/05: consistent vs anchored_v1
BU_EFFECT = ROOT / "validation" / "restructure" / "bu" / "BU_EFFECT.csv"  # D-RS-BU-01d: model.bu_calib reported against the default
CHALLENGE = ROOT / "validation" / "restructure" / "adversary" / "CHALLENGE_NUMBERS.csv"
ROLES = ROOT / "evidence" / "tables" / "run_roles.csv"
MODEL_NAME = "the ChinaTalk compute model"
GRID_ID = re.compile(r"^grid-\d{8}-[0-9a-f]{8}$")
PAIRS = (("match_s4281+retal_tc", "S. 4281 x TC"), ("match_fold+retal_tcf", "fold x TCf"))
# the responses beside the default, by their library combo suffix (the grid's own names; the label is the suffix in words)
RESPONSES = (
    ("realloc_none", "no reallocation (the default)"),
    ("realloc_mix", "mixed reallocation"),
    ("realloc_floor", "reallocation to the floor"),
    ("realloc_full", "full-priority reallocation"),
    ("idle_tools+realloc_none", "idle tools brought in"),
    ("buy_ahead_none+realloc_none", "no buying ahead"),
    ("demand_response_none+realloc_none", "no demand response"),
    ("realloc_none+service_local", "local servicing"),
    ("fade_none+realloc_none", "no service fade"),
    ("fade_discrete+realloc_none", "discrete service fade"),
)
WEAR_SLICES = (
    ("fleet_wear_shared", "shared", "known wrong in mechanism, D-RS-B4W-01"),
    ("fleet_wear_anchored_v1", "anchored_v1", "the default before D-RS-B4A-05"),
    ("fleet_wear_by_group", "by_group", ""),
)
RANGE_PINS = ("range", "slice", "pm25")
NOT_COMPUTED = (
    "Robustness verdicts, the SMIC backtest, the value-of-information ranking and Sobol indices are computed on p6 runs; "
    "they are not computed for a grid run, and none of their pre-restructure numbers is quoted here."
)


def combo_of(head: str, suffix: str) -> str:
    """The grid's combo id: the head's policy + retaliation, then the response parts sorted (grid.build's own order)."""
    pol, *rest = head.split("+")
    parts = rest + suffix.split("+")
    return "+".join([pol, *sorted(dict.fromkeys(parts), key=lambda x: (not x.startswith("retal_"), x))])


@dataclass
class GridRun:
    """A grid run's files as the docs read them: manifest, cells, waterfall, probe and open items."""

    run_id: str
    label: str  # "pending canonical" or "canonical (run_roles seq N)"
    pending: bool
    manifest: dict
    cells: pd.DataFrame  # months delay_installed diff rows of the headline pairs and their responses, West binding share
    probe: pd.DataFrame
    waterfall: pd.DataFrame
    px: dict[str, pd.DataFrame]
    open_items: pd.DataFrame
    slices: pd.DataFrame | None
    cfg: dict
    challenge: pd.DataFrame | None = None
    measure: pd.DataFrame | None = None
    files: dict[str, str] = field(default_factory=dict)
    waterfall_file: str = "validation/restructure/waterfall/WATERFALL.csv"  # D-RS-CAND-01: the file the docs name

    @property
    def commit(self) -> str:
        return str(self.manifest.get("commit", ""))[:7] + ("+dirty" if self.manifest.get("dirty") else "")

    @property
    def stamp(self) -> str:
        """The provenance clause: '(run <id> · code <sha> · parameters <ptv> · <draws>; <label>)'."""
        d = self.manifest.get("draws", {})
        draws = f"seeds {d['seeds'][0]}-{d['seeds'][-1]} x {d['n_per_seed']:,}" if d.get("seeds") else "draws unknown"
        return f"(run {self.run_id} · code {self.commit} · parameters {self.manifest.get('param_table_version', 'unknown')} · {draws}; {self.label})"


def roles() -> pd.DataFrame:
    """evidence/tables/run_roles.csv as strings."""
    return pd.read_csv(ROLES, dtype=str, keep_default_na=False)


def canonical() -> tuple[str, str]:
    """(run id, seq) of the latest canonical run."""
    t = roles()
    t = t[t.role == "canonical"]
    r = t.loc[t.seq.astype(int).idxmax()]
    return r.run_id, r.seq


def resolve(grid_run: str | None, pending: bool) -> tuple[str, str, bool]:
    """(run id, label, pending). A run that is not the canonical one needs --pending; the canonical one is labelled with its seq."""
    can, seq = canonical()
    run = grid_run or can
    if not GRID_ID.match(run):
        raise SystemExit(f"{run} is not a grid run id (grid-YYYYMMDD-xxxxxxxx); the canonical run is {can}: pass --grid-run ID --pending")
    if run == can:
        return run, f"canonical (evidence/tables/run_roles.csv seq {seq})", False
    if not pending:
        raise SystemExit(f"{run} is not the canonical run ({can}): pass --pending to render it as pending canonical")
    return run, "pending canonical: a build label, not yet the canonical run (python -m grid.build register-canonical)", True


def _cells(run_id: str) -> pd.DataFrame:
    heads = tuple(h for h, _ in PAIRS)
    cols = [
        "combo",
        "side",
        "axis",
        "level",
        "line",
        "horizon",
        "p05",
        "p50",
        "p95",
        "mean",
        "grade",
        "status",
        "run_id",
        "cts_dependent_swing",
        "cts_swing_param",
    ]
    keep = []
    for c in pd.read_csv(
        GRID / "GRID.csv",
        usecols=cols,
        chunksize=400_000,
        dtype={
            "combo": str,
            "side": str,
            "axis": str,
            "level": str,
            "line": str,
            "horizon": str,
            "grade": str,
            "status": str,
            "run_id": str,
            "cts_swing_param": str,
        },
    ):
        c = c[c.combo.str.startswith(heads)]
        keep.append(
            c[
                ((c.axis == "months") & (c.line == "delay_installed") & (c.level == "diff"))
                | ((c.side == "west") & (c.line == "binding_power_share") & (c.level == "baseline"))
            ]
        )
    d = pd.concat(keep, ignore_index=True)
    bad = set(d.run_id.dropna().unique()) - {run_id}
    if bad:
        raise SystemExit(f"grid/GRID.csv holds rows of {sorted(bad)}, not only {run_id}: rebuild or check out the grid it names")
    return d


def check_probe(probe: pd.DataFrame, m: dict, run: str, cells: pd.DataFrame | None = None) -> None:
    """GRID_CTS_PROBE.csv is rebuilt with each grid build: its rows must be this run's (its run_id column where it has one, else the
    manifest's sha256 of the file must match the file on disk)."""
    import hashlib

    if "run_id" in probe.columns:
        bad = set(probe.run_id.dropna().astype(str)) - {run}
        if bad:
            raise SystemExit(f"grid/GRID_CTS_PROBE.csv holds rows of {sorted(bad)}, not {run}")
        return
    want = probe_sha(m)
    if want is not None:
        got = hashlib.sha256((GRID / "GRID_CTS_PROBE.csv").read_bytes()).hexdigest()
        if not got.startswith(want) and not want.startswith(got):
            raise SystemExit(f"grid/GRID_CTS_PROBE.csv (sha {got[:12]}) is not the probe {run} wrote (sha {want[:12]})")
        return
    # the manifest records neither: GRID.csv's own cells carry the probe's swing (cts_dependent_swing, cts_swing_param, the
    # largest |swing| per cell, grid.cts_dep.swings); every such cell read here must find that swing in the probe on disk
    if cells is None:
        raise SystemExit(f"cannot tell that grid/GRID_CTS_PROBE.csv is {run}'s")
    c = cells[cells.cts_swing_param.fillna("").astype(str).ne("") & cells.cts_dependent_swing.notna()]
    if c.empty:
        raise SystemExit(f"no GRID.csv cell read here carries a probe swing: cannot tell that grid/GRID_CTS_PROBE.csv is {run}'s")
    key = ["combo", "side", "axis", "line", "level", "horizon", "param"]
    pr = probe[probe.pin_kind.isin(RANGE_PINS)].groupby(key).swing.apply(list).to_dict()
    for r in c.itertuples():
        found = pr.get((r.combo, r.side, r.axis, r.line, r.level, r.horizon, r.cts_swing_param), [])
        if not any(abs(float(x) - float(r.cts_dependent_swing)) <= 1e-9 for x in found if x == x):
            raise SystemExit(
                f"grid/GRID_CTS_PROBE.csv is not the probe {run} was built with: GRID.csv's {r.combo} {r.side} {r.horizon} "
                f"carries {r.cts_swing_param} {float(r.cts_dependent_swing):+.4f}, the probe on disk {found}"
            )


def probe_sha(m: dict) -> str | None:
    """The manifest's sha256 of GRID_CTS_PROBE.csv, wherever the build recorded it."""

    def walk(x):
        if isinstance(x, dict):
            for k, v in x.items():
                if isinstance(k, str) and "GRID_CTS_PROBE" in k and isinstance(v, str) and re.fullmatch(r"[0-9a-f]{12,64}", v):
                    return v
                if isinstance(k, str) and "probe" in k.lower() and isinstance(v, dict):
                    for kk in ("sha256", "sha", "file_sha"):
                        if isinstance(v.get(kk), str):
                            return v[kk]
                r = walk(v)
                if r:
                    return r
        elif isinstance(x, list):
            for v in x:
                r = walk(v)
                if r:
                    return r
        return None

    return walk(m)


def run_config(commit: str) -> dict:
    """The run's own configs/toy.yaml (at the manifest's commit), else the tree's."""
    out = subprocess.run(["git", "show", f"{commit}:configs/toy.yaml"], cwd=ROOT, capture_output=True, text=True)
    return yaml.safe_load(out.stdout if out.returncode == 0 else (ROOT / "configs" / "toy.yaml").read_text())


def load(grid_run: str | None = None, pending: bool = False, waterfall: str | None = None) -> GridRun:
    """Read a grid run's files into a GridRun (the canonical run by default)."""
    wf = Path(waterfall).resolve() if waterfall else WATERFALL  # D-RS-CAND-01: the build's own waterfall when given
    run, label, pend = resolve(grid_run, pending)
    m = json.loads(MANIFEST.read_text())
    if m.get("run_id") != run:
        raise SystemExit(f"grid/GRID_MANIFEST.json is run {m.get('run_id')}, not {run}: these files describe another run")
    probe = pd.read_csv(GRID / "GRID_CTS_PROBE.csv")
    cells = _cells(run)
    check_probe(probe, m, run, cells)
    px = effective_px({p.stem.split("_")[-1]: pd.read_csv(p) for p in sorted(PX.glob("CTS_INDEPENDENCE_px*.csv"))})
    return GridRun(
        run_id=run,
        label=label,
        pending=pend,
        manifest=m,
        cells=cells,
        probe=probe,
        waterfall=pd.read_csv(wf, dtype={"step": str}),
        px=px,
        open_items=pd.read_csv(OPEN_ITEMS),
        slices=pd.read_csv(SLICES) if SLICES.exists() else None,
        cfg=run_config(m.get("commit", "HEAD")),
        challenge=pd.read_csv(CHALLENGE) if CHALLENGE.exists() else None,
        measure=pd.read_csv(MEASURE) if MEASURE.exists() else None,
        waterfall_file=str(wf.relative_to(ROOT)) if wf.is_relative_to(ROOT) else str(wf),
    )


def effective_px(px: dict[str, pd.DataFrame], root: Path = ROOT) -> dict[str, pd.DataFrame]:
    """The px files' rows with the status grid/cts_dep.load_status says wins for each param (D-RS-GRID-38: the latest row) when
    that row is in a file outside validation/restructure/px/ (D-RS-EUNDO-01c: e.g. CTS_INDEPENDENCE_eundo.csv after the E undo). The
    rows stay the px files' rows; status_file names the file the status comes from."""
    from grid import cts_dep

    st, _ = cts_dep.load_status(root)
    win = st[~st.file.str.startswith("validation/restructure/px/")].set_index("param")
    out = {}
    for k, d in px.items():
        d = d.copy()
        pc = "param" if "param" in d.columns else "param_id"
        d["status_file"] = f"validation/restructure/px/CTS_INDEPENDENCE_{k}.csv"
        m = d[pc].astype(str).isin(win.index)
        d.loc[m, "status"] = d.loc[m, pc].astype(str).map(win["status"])
        d.loc[m, "status_file"] = d.loc[m, pc].astype(str).map(win["file"])
        out[k] = d
    return out


# ---------------------------------------------------------------- facts (each read from one file)


def cell(g: GridRun, combo: str, side: str, horizon: str) -> pd.Series | None:
    """The months row of one combo, side and horizon, or None."""
    x = g.cells[(g.cells.combo == combo) & (g.cells.side == side) & (g.cells.axis == "months") & (g.cells.horizon == horizon)]
    return x.iloc[0] if len(x) == 1 else None


def f2(x) -> str:
    """A number with two decimals, or "n/a"."""
    return "n/a" if x is None or not np.isfinite(float(x)) else f"{float(x):.2f}"


def signed(x: float) -> str:
    """A number with its sign and two decimals."""
    return f"{x:+.2f}"


def band(r: pd.Series | None) -> str:
    """'7.25 (5-95%: 2.10 to 14.27)', or the cell's status where it holds no number."""
    if r is None:
        return "not in this run"
    if not np.isfinite(float(r.p50)):
        return f"{r.status} (no value)"
    return f"{f2(r.p50)} (5-95%: {f2(r.p05)} to {f2(r.p95)})"


def headline_combo(g: GridRun) -> str:
    """The headline combo the manifest names (the first pair by default)."""
    return g.manifest.get("headline", {}).get("combo", PAIRS[0][0])


def headline(g: GridRun) -> dict[str, dict[str, pd.Series | None]]:
    """The headline cells by side (relative, china, west) and horizon (q16, q28)."""
    c = headline_combo(g)
    return {s: {h: cell(g, c, s, h) for h in ("q16", "q28")} for s in ("relative", "china", "west")}


def binding_share(g: GridRun, combo: str) -> dict[str, float]:
    """The mean share of draws where power binds, by horizon, for a combo."""
    x = g.cells[(g.cells.combo == combo) & (g.cells.line == "binding_power_share")]
    return {r.horizon: float(r["mean"]) for _, r in x.iterrows() if np.isfinite(float(r["mean"]))}


def waterfall(g: GridRun, side: str = "relative", q: str = "q16", min_step: float = 0.005) -> dict:
    """The waterfall's steps (at least `min_step` months) for a side and horizon, with its start and end."""
    w = g.waterfall[(g.waterfall.side == side) & (g.waterfall.q == q)].set_index("step")
    lab = lambda s: re.split(r" \(", str(w.loc[s, "label"]), maxsplit=1)[0]
    steps = [(s, lab(s), float(w.loc[s, "delta_p50"])) for s in w.index if w.loc[s, "kind"] == "step" and abs(float(w.loc[s, "delta_p50"])) >= min_step]
    end_label = str(w.loc["E", "label"])
    end_run = (re.search(r"grid-\d{8}-[0-9a-f]{8}", end_label) or [None])[0]
    start_run = re.search(r"p6-[0-9a-f]{12}", str(w.loc["0", "label"])) or re.search(r"Start: ([0-9a-f]{7,40})", str(w.loc["0", "label"])) or [None]
    start_run = start_run[1] if isinstance(start_run, re.Match) and start_run.re.groups else start_run[0]
    has_draws = "0d" in w.index  # D-RS-CAND-01: a candidate waterfall has no draw-set row
    start = float(w.loc["0", "p50_after"])
    return dict(
        start=start,
        start_run=start_run,
        draws=float(w.loc["0d", "delta_p50"]) if has_draws else 0.0,
        like=float(w.loc["0d", "p50_after"]) if has_draws else start,
        has_draws=has_draws,
        paired={
            s: float(w.loc[s, "paired_median"]) for s in w.index if w.loc[s, "kind"] in ("step", "total", "residual") and pd.notna(w.loc[s, "paired_median"])
        },
        steps=steps,
        end=float(w.loc["E", "p50_after"]),
        end_run=end_run,
        total=float(w.loc["T", "delta_p50"]),
        residual=float(w.loc["R", "delta_p50"]) if "R" in w.index else 0.0,
    )


def wear_slices(g: GridRun, head: str, side: str = "relative") -> list[dict]:
    """Each fleet-wear slice: this run's difference of medians against the default (GRID.csv), and the paired median of per-draw
    differences from CONSISTENT_SLICE_SIZES.csv (validation/restructure/b4a/, its own run)."""
    base = combo_of(head, "realloc_none")
    out = []
    for sl, short, why in WEAR_SLICES:
        k = combo_of(head, f"{sl}+realloc_none")
        row = dict(slice=sl, short=short, why=why, combo=k)
        for h in ("q16", "q28"):
            a, b = cell(g, k, side, h), cell(g, base, side, h)
            row[f"dmed_{h}"] = float(a.p50) - float(b.p50) if a is not None and b is not None else float("nan")
            row[f"status_{h}"] = a.status if a is not None else "not in this run"
            if g.slices is not None:
                s = g.slices[(g.slices.combo == base) & (g.slices.slice == sl)]
                row[f"paired_{h}"] = float(s[f"{side}_{h}_p50"].iloc[0]) if len(s) == 1 else float("nan")
        out.append(row)
    return out


def probe_rows(g: GridRun, side: str = "relative") -> pd.DataFrame:
    """The headline's probe rows (months delay_installed, q16 / q28); the probe runs the realloc_none twin of the headline pair."""
    c = headline_combo(g)
    p = g.probe[(g.probe.side == side) & (g.probe.axis == "months") & (g.probe.line == "delay_installed") & g.probe.horizon.isin(["q16", "q28"])]
    for k in (c, combo_of(c, "realloc_none")):
        if (p.combo == k).any():
            return p[p.combo == k]
    return p.iloc[0:0]


def probe_swings(g: GridRun, top: int = 4, min_swing: float = 0.005) -> dict:
    """The largest single-parameter swings of the CTS / IFP probe, range pins and own pins apart."""
    p = probe_rows(g)
    piv = lambda d: d.pivot_table(index=["param", "dep_kind", "pin_kind"], columns="horizon", values="swing", aggfunc="first").reset_index()
    rng = piv(p[p.pin_kind.isin(RANGE_PINS)])
    rng = rng.reindex(rng.q16.abs().sort_values(ascending=False).index).head(top) if len(rng) else rng
    own = piv(p[p.pin_kind.isin(["own_central", "interpretation"])])
    n_own = len(own)
    own = own[(own.q16.abs() >= min_swing) | (own.q28.abs() >= min_swing)] if len(own) else own
    own = own.reindex(own.q16.abs().sort_values(ascending=False).index) if len(own) else own
    return dict(range=rng, own=own, n_own=n_own, n_params=p.param.nunique())


def cts_counts(g: GridRun) -> dict:
    """Counts of the CTS independence statuses, in total and by px file."""
    allp = pd.concat(g.px.values(), ignore_index=True) if g.px else pd.DataFrame(columns=["status"])
    tot = allp.status.value_counts().to_dict()
    return dict(total=tot, by_lane={k: v.status.value_counts().to_dict() for k, v in g.px.items()}, rows=len(allp))


def fade(g: GridRun, head: str, side: str = "relative") -> dict:
    """The headline under the default, no-fade and discrete service-fade twins, and their paired differences."""
    d = {h: cell(g, combo_of(head, "realloc_none"), side, h) for h in ("q16", "q28")}
    n = {h: cell(g, combo_of(head, "fade_none+realloc_none"), side, h) for h in ("q16", "q28")}
    x = {h: cell(g, combo_of(head, "fade_discrete+realloc_none"), side, h) for h in ("q16", "q28")}
    ok = all(v is not None for v in (*d.values(), *n.values(), *x.values()))
    out = dict(ok=ok)
    if ok:
        for h in ("q16", "q28"):
            out[h] = dict(
                default=float(d[h].p50),
                none=float(n[h].p50),
                discrete=float(x[h].p50),
                share=1 - float(n[h].p50) / float(d[h].p50) if float(d[h].p50) else float("nan"),
            )
    out["paired"] = paired_fade(g) if side == "relative" else None
    return out


def paired_fade(g: GridRun) -> tuple[int, int] | None:
    """AN-08's paired shares (default minus fade_none, relative, seed 1 x 300) as the challenger filed them."""
    if g.challenge is None:
        return None
    for _, r in g.challenge[g.challenge.iloc[:, 0] == "AN-08"].iterrows():
        t = " ".join(str(v) for v in r.values)
        m = re.search(r"fade_none median [\d.]+ at q16 \((\d+)% of.*?and [\d.]+ at q28 \((\d+)% of", t)
        if m:
            return int(m.group(1)), int(m.group(2))
    return None


def responses(g: GridRun, head: str, side: str = "relative") -> list[tuple[str, str, pd.Series | None, pd.Series | None]]:
    """(label, combo, q16 cell, q28 cell) for each of China's responses."""
    return [(lab, combo_of(head, suf), cell(g, combo_of(head, suf), side, "q16"), cell(g, combo_of(head, suf), side, "q28")) for suf, lab in RESPONSES]


def status_counts(g: GridRun) -> str:
    """ "N cells: status n, ..." from the manifest."""
    r = g.manifest.get("rows", {})
    bs = r.get("by_status", {})
    return f"{r.get('total', 0):,} cells: " + ", ".join(f"{k} {v:,}" for k, v in sorted(bs.items(), key=lambda kv: -kv[1]))


def resolved(g: GridRun, r) -> bool:
    """The open item on the canonical run's registration (its decision_id names canonical_role) is closed once the run is canonical."""
    return not g.pending and "canonical_role" in str(r.decision_id)


def open_item_lines(g: GridRun, width: int = 600) -> list[str]:
    """One bullet per open item, marked resolved where the run resolves it."""
    out = []
    for r in g.open_items.itertuples():
        if resolved(g, r):
            out.append(f"- **{r.item}** ({r.decision_id}): resolved, {g.run_id} is {g.label}.")
            continue
        what = " ".join(str(r.what).split())
        what = what if len(what) <= width else what[:width].rsplit(" ", 1)[0] + " ..."
        st = f"status: {r.status}; " if str(getattr(r, "status", "") or "") not in ("", "nan") else ""
        out.append(f"- **{r.item}** ({st}{r.decision_id}; owner: {r.owner}). {what}")
    return out


# ---------------------------------------------------------------- shared paragraphs


def headline_paragraph(g: GridRun) -> list[str]:
    """The model card's headline paragraph."""
    h = headline(g)
    c = headline_combo(g)
    pending = (
        " This is the frozen grid's reading, pending canonical: the freeze registers the canonical run and the docs are regenerated from it."
        if g.pending
        else ""
    )
    return [
        f"**Headline** ({c}; months of delay of installed compute, median with the 5-95% band; "
        f"{g.manifest.get('draws', {}).get('total', 0):,} draws).{pending}",
        "",
        "| Side | 16 quarters after the cut | 28 quarters | Status |",
        "|---|---|---|---|",
        f"| Relative (China's delay less the West's) | {band(h['relative']['q16'])} | {band(h['relative']['q28'])} | "
        f"{h['relative']['q16'].status if h['relative']['q16'] is not None else ''} |",
        f"| China's own delay | {band(h['china']['q16'])} | {band(h['china']['q28'])} | {h['china']['q16'].status if h['china']['q16'] is not None else ''} |",
        f"| The West's delay | {band(h['west']['q16'])} | {band(h['west']['q28'])} | {h['west']['q16'].status if h['west']['q16'] is not None else ''} |",
        "",
        "China's own delay does not depend on the West; the relative delay subtracts from it the West's own delay from China's retaliation.",
    ]


def waterfall_paragraph(g: GridRun) -> list[str]:
    """The waterfall paragraph (the candidate form when the run has no waterfall draws)."""
    if not waterfall(g, "relative", "q16")["has_draws"]:
        return candidate_waterfall_paragraph(g)
    out = []
    for q in ("q16", "q28"):
        w = waterfall(g, "relative", q)
        steps = "; ".join(f"{lab} {signed(d)}" for _, lab, d in w["steps"])
        out.append(
            f"- **Relative, {q}:** from {w['start_run']}'s {f2(w['start'])} to {f2(w['end'])} ({signed(w['total'])}). "
            f"Draw set {signed(w['draws'])}: like for like, {w['start_run']}'s code on the grid's draws gives {f2(w['like'])}, so the "
            f"code moved it {f2(w['like'])} -> {f2(w['end'])} ({signed(w['end'] - w['like'])}). Steps: {steps}; every other step "
            f"under 0.005."
        )
    w16 = waterfall(g, "relative", "q16")
    st = g.waterfall[(g.waterfall.kind == "step") & g.waterfall.draws.notna()].draws
    draws = st.mode().iloc[0] if len(st) else "the same draws"
    own = cell(g, headline_combo(g), "relative", "q16")
    same = (
        f" The waterfall ends on {w16['end_run']}; this run's own relative q16 median is {f2(own.p50)} "
        f"({signed(float(own.p50) - w16['end'])} against the waterfall's end)."
        if own is not None
        else ""
    )
    return [
        "**Why it moved since the last canonical run** (validation/restructure/waterfall/WATERFALL.csv, D-RS-GRID-41 / 41a): each "
        f"step is a change in the median, evaluated on the same draws ({draws}), so the steps add up to the total; a step's "
        "paired median of per-draw changes can differ where those changes are skewed (see the file)." + same,
        "",
    ] + out


def candidate_waterfall_paragraph(g: GridRun) -> list[str]:
    """D-RS-CAND-01: a waterfall from a commit (the last candidate's base) to this build, on this build's own draws."""
    out = []
    for q in ("q16", "q28"):
        w = waterfall(g, "relative", q)
        steps = "; ".join(f"{lab} {signed(d)} (paired median {signed(w['paired'].get(s, float('nan')))})" for s, lab, d in w["steps"])
        out.append(
            f"- **Relative, {q}:** from {w['start_run']}'s {f2(w['start'])} to {f2(w['end'])} ({signed(w['total'])} in the median; "
            f"paired median of per-draw changes {signed(w['paired'].get('T', float('nan')))}). Steps: {steps}; every other "
            f"step under 0.005. Paired medians do not add: their sum differs from the paired total by "
            f"{signed(w['paired'].get('R', float('nan')))}, mostly from steps that move every draw both ways with a median "
            f"near 0."
        )
    w16 = waterfall(g, "relative", "q16")
    st = g.waterfall[(g.waterfall.kind == "step") & g.waterfall.draws.notna()].draws
    draws = st.mode().iloc[0] if len(st) else "the same draws"
    own = cell(g, headline_combo(g), "relative", "q16")
    same = (
        f" The waterfall ends on {w16['end_run']}; this run's own relative q16 median is {f2(own.p50)} "
        f"({signed(float(own.p50) - w16['end'])} against the waterfall's end)."
        if own is not None
        else ""
    )
    return [
        f"**Why it moved since {w16['start_run']}** ({g.waterfall_file}, D-RS-GRID-41 method, D-RS-CAND-01): each step is a change "
        f"in the median, evaluated on the same draws ({draws}), so the steps add up to the total; the paired median of per-draw "
        "changes is given beside each." + same,
        "",
    ] + out


def west_core_paragraph(g: GridRun) -> str:
    """The West core paragraph: its settings and the power-binding shares."""
    m = g.cfg.get("model", {})
    bs = binding_share(g, headline_combo(g))
    order = ("2027Q1", "2027Q4", "q16", "q28")
    shares = ", ".join(f"{h} {100 * bs[h]:.0f}% (supply binds in {100 * (1 - bs[h]):.0f}%)" for h in order if h in bs)
    return (
        f"**The West core** (model.west_core = {m.get('west_core')}, west_core_paths = {m.get('west_core_paths')}; the default since "
        "D-RS-C2-14): West compute in H100e is, per draw and quarter, the minimum of the power path (energised power) and the "
        "chip-supply path (shipments through the CoWoS / HBM / wafer gates, lagged, shared, retired). Share of draws in which power "
        f"binds, baseline, {headline_combo(g)}: {shares or 'not in this run'} (GRID.csv binding_power_share). "
        + power_scale_sentence(m.get("west_core_power", "anchored"))
        + " The build-out block's own "
        "compute is the named variant west_core_buildout. Its supply path uses the West sales rows judged part by part (NVIDIA on its "
        "filed revenue; other designers on Epoch's rows): a registered judgement ratified by main for the freeze; Quinn to confirm or overrule (D-RS-PX1-09a, -09b)."
    )


def power_scale_sentence(mode: str) -> str:
    """What sets the power path's scale under model.west_core_power (D-RS-AL-01)."""
    if mode == "anchored":
        return (
            "Under west_core_power anchored (the default) the power path's end-2026 scale is set by west.chip_margin (grade C, "
            "judgement): every cohort's kW is scaled so the end-2026 stock needs (1 + chip_margin) x GW0, so the end-2026 power "
            "(west_core.gw0.us) and kW per chip (west_core.kw_per_b300e) cancel from compute, months and binding (exact to rounding (<= 3e-14 relative)); GW0 sets only the "
            "reported GW lines (installed_power, power_short), kW only the diagnostics (D-RS-AL-01)."
        )
    if mode == "margin":
        return (
            "Under west_core_power margin GW0 is the stock's rated need / (1 + west.chip_margin): the power path's scale is "
            "west.chip_margin (grade C), and kW per chip sets only the reported GW lines (D-RS-AL-01)."
        )
    return f"Under west_core_power {mode} GW0 (west_core.gw0.us) and kW per chip are read at their own values (D-RS-AL-01)."


def wear_paragraph(g: GridRun) -> str:
    """The fleet-wear paragraph: each wear slice against the default."""
    m = g.cfg.get("model", {})
    rows = wear_slices(g, PAIRS[0][0])
    parts = []
    for r in rows:
        paired = f"paired {signed(r['paired_q16'])} / {signed(r['paired_q28'])}" if np.isfinite(r.get("paired_q16", np.nan)) else "paired n/a"
        parts.append(
            f"{r['short']}{' (' + r['why'] + ')' if r['why'] else ''}: {paired}; this run's difference of medians "
            f"{signed(r['dmed_q16'])} / {signed(r['dmed_q28'])} [{r['status_q16']}]"
        )
    return (
        f"**Fleet wear** (model.fleet_wear = {m.get('fleet_wear')}, the default since D-RS-B4A-05, ruled the default by main, D-RS-B4A-05a): the AI subfleet's part pools "
        "wear at its own utilisation; the rest of the fleet has one output per run, used for both its wear and its cost, anchored on "
        "reported fab utilisation (fleet.rest.headroom). The named slices beside it are provisional, never the headline. Their sizes "
        f"on {PAIRS[0][1]}, no reallocation, relative q16 / q28 months against the default (paired: the median of per-draw "
        f"differences, validation/restructure/b4a/CONSISTENT_SLICE_SIZES.csv): " + "; ".join(parts) + ". " + against_v1(g) + "\n\n" + bu_limitation(g)
    )


def against_v1(g: GridRun, head: str = PAIRS[0][0]) -> str:
    """The default against anchored_v1 (the default before it): paired median and the move of the level medians, from validation/restructure/b4a/
    CONSISTENT_MEASURE.csv (seed 1 x n_draws, the head with realloc_none)."""
    if g.measure is None:
        return "The default against anchored_v1: CONSISTENT_MEASURE.csv is not here."
    k = combo_of(head, "realloc_none")
    x = g.measure[g.measure.combo == k].set_index("setting")
    if not {"anchored", "consistent"} <= set(x.index):
        return f"The default against anchored_v1: no rows for {k} in CONSISTENT_MEASURE.csv."
    c, a = x.loc["consistent"], x.loc["anchored"]
    return (
        f"Against anchored_v1 the default moves the headline by a paired median of {signed(float(c.relative_q16_minus_v1_p50))} months "
        f"at q16 and {signed(float(c.relative_q28_minus_v1_p50))} at q28; the level medians move more, relative q16 "
        f"{f2(a.relative_q16_p50)} -> {f2(c.relative_q16_p50)} and q28 {f2(a.relative_q28_p50)} -> {f2(c.relative_q28_p50)} "
        f"(validation/restructure/b4a/CONSISTENT_MEASURE.csv, {PAIRS[0][1]} no reallocation, seed 1 x {int(c.n_draws):,})."
    )


def bu_effect(path: Path = BU_EFFECT) -> dict | None:
    """D-RS-BU-01d: model.bu_calib reported against the default (relative, paired), from BU_EFFECT.csv."""
    if not path.exists():
        return None
    e = pd.read_csv(path)
    e = e[(e.comparison == "gap") & (e.old == "default") & (e.new == "cal") & (e.side == "relative")].set_index("q")
    if not {16, 28} <= set(e.index):
        return None
    return {f"{k}_{q}": float(e.loc[q, f"paired_diff_{k}"]) for k in ("p50", "p05", "p95") for q in (16, 28)} | {"draws": int(e.loc[16, "draws"])}


def bu_limitation(g: GridRun) -> str:
    """The bu calibration gap, closed as resolved (main, D-RS-BU-01d; before: a disclosed limitation, D-RS-DOCS-03): the OPEN_ITEMS
    row's reason, and the measured effect of calibrating the binder to the reported rate (BU_EFFECT.csv)."""
    r = g.open_items[g.open_items.item.str.startswith("bu calibration")]
    t = " ".join(str(r.what.iloc[0]).split()) if len(r) else ""
    t = t[len("Closed. ") :] if t.startswith("Closed. ") else t
    e = bu_effect()
    eff = (
        f" Calibrating the binder to the reported rate (model.bu_calib reported, off by default) moves the relative headline by a "
        f"paired median of {signed(e['p50_16'])} / {signed(e['p50_28'])} months at q16 / q28 (p05 {signed(e['p05_16'])} / "
        f"{signed(e['p05_28'])}, p95 {signed(e['p95_16'])} / {signed(e['p95_28'])}; validation/restructure/bu/BU_EFFECT.csv, "
        f"seed 1 x {e['draws']:,}). It also moves the baseline's part orders, which the scenarios read as supply (D-RS-BU-01c)."
        if e
        else " The measured effect is in validation/restructure/bu/BU_EFFECT.csv (not here)."
    )
    return f"**Resolved (main, D-RS-BU-01d): the bu calibration gap.** {t or 'See OPEN_ITEMS.csv.'}{eff}"


def probe_paragraph(g: GridRun) -> str:
    """The CTS / IFP probe paragraph: the largest swings and the independence counts."""
    s = probe_swings(g)
    rng = "; ".join(f"`{r.param}` ({r.dep_kind}) {signed(r.q16)} / {signed(r.q28)}" for r in s["range"].itertuples())
    own = "; ".join(f"`{r.param}` ({r.pin_kind}) {signed(r.q16)} / {signed(r.q28)}" for r in s["own"].itertuples())
    c = cts_counts(g)
    t = c["total"]
    return (
        f"**CTS / IFP dependence.** Grid cells carry cts_dependent, cts_dependent_params / kinds and the probe's swings "
        f"(grid/GRID_CTS_PROBE.csv, D-RS-GRID-42 / 42a). On the headline (relative months, q16 / q28) the largest range-pin swings "
        f"are: {rng or 'none'}. Like for like (our own derived central, or the CTS-relayed figure, against the kept value): "
        f"{own or 'none'} (the other {s['n_own'] - len(s['own'])} like-for-like pins move it by under 0.005 months). Quote these as the largest single-parameter swings among the CTS / IFP-set rows, not as a "
        f"share. Re-derivation from primary sources (validation/restructure/px/CTS_INDEPENDENCE_px*.csv, {c['rows']} rows, with later "
        f"lane rows under validation/restructure/CTS_INDEPENDENCE*.csv winning, e.g. the E undo): "
        f"independent {t.get('independent', 0)}, CTS as one of several {t.get('cts_as_one_of_several', 0)}, CTS only (no primary "
        f"found) {t.get('cts_only_no_primary_found', 0)}."
    )


def fade_paragraph(g: GridRun) -> str:
    """The service-fade paragraph."""
    f = fade(g, PAIRS[0][0])
    m = g.cfg.get("model", {})
    if not f["ok"]:
        return f"**Service fade** (model.service_mode = {m.get('service_mode')}): the no-fade and discrete twins are not in this run."
    p = f["paired"]
    paired = f" Paired (median of per-draw differences, seed 1 x 300, CHALLENGE_NUMBERS AN-08): about {p[0]}% / {p[1]}%." if p else ""
    q16, q28 = f["q16"], f["q28"]
    form = (
        "the OEM service fade at the strict per-row reach tiers, the default since D-RS-FADE-07 (main's note 219); continuous, "
        "the default before, is the slice fade_continuous"
        if m.get("fade_form") == "reach"
        else "the OEM service fade, continuous, uncalibrated; kept by D-RS-INT-FADE"
    )
    return (
        f"**Service fade** (model.service_mode = {m.get('service_mode')}, fade_form = {m.get('fade_form')}: {form}). On the "
        "headline pair with no reallocation (relative months), the "
        f"default's median is {f2(q16['default'])} at q16 / {f2(q28['default'])} at q28; with no service fade {f2(q16['none'])} / "
        f"{f2(q28['none'])}; with the discrete form {f2(q16['discrete'])} / {f2(q28['discrete'])}. The fade carries "
        f"{100 * q16['share']:.0f}% of the q16 median and {100 * q28['share']:.0f}% at q28 as a difference of medians.{paired} "
        "The discrete form is a floor only early."
    )


def timing_paragraph(g: GridRun) -> str:
    """The level-timing paragraph from the manifest."""
    t = g.manifest.get("timing", {})
    return (
        f"**Level timing** ({t.get('rule', 'D-RS-GRID-36')}): months and compute_pct at q<k> are at {t.get('china_months_compute_pct_q', '')}; "
        f"levels: {t.get('levels_q', '')}. Calendar horizons: {t.get('calendar', '')}."
    )


def responses_table(g: GridRun, head: str, label: str) -> list[str]:
    """The Markdown table of China's responses for one headline pair."""
    out = [f"| {label}: China's response | Relative delay, 16 quarters | 28 quarters | Status |", "|---|---|---|---|"]
    for lab, k, a, b in responses(g, head):
        out.append(f"| {lab} (`{k}`) | {band(a)} | {band(b)} | {a.status if a is not None else 'not in this run'} |")
    return out


def pending_lines(g: GridRun) -> list[str]:
    """Bullets on cell status and what this run did not build."""
    m = g.manifest
    out = [f"- Cells by status: {status_counts(g)}. A not_built cell carries its reason; nothing is blank or zero by default."]
    if m.get("pending"):
        out.append("- Not built in this run: " + "; ".join(m["pending"]) + ".")
    if m.get("gate0_pending"):
        out.append("- West cells marked provisional: gate0 pending the census ruling.")
    return out


# ---------------------------------------------------------------- the three documents


def figure_lines(figures) -> list[str]:
    """D-RS-FIG-01: the Figures section (links to <doc dir>/figures/), only when --figures wrote them."""
    if not figures:
        return []
    from .grid_figures import links

    return links(figures)


def model_card(g: GridRun, figures=None) -> list[str]:
    """docs/MODEL_CARD.md as lines."""
    return (
        [
            f"# Model card: {MODEL_NAME} (the MATCH Act's compute gap)",
            "",
            f"Generated by `python -m pipeline.reports.model_card` from the grid run's own files {g.stamp}. Do not edit by hand.",
            "",
            "## What it is",
            "",
            f"{MODEL_NAME[0].upper() + MODEL_NAME[1:]} estimates how far the MATCH Act's controls on semiconductor tools and servicing "
            "delay China's AI compute, against the West's own delay from China's retaliation. Its results are a grid "
            "(grid/GRID.csv): every library entry x combination x side x axis x line x horizon, each cell with a status, a grade and "
            "notes.",
            "",
            "## Headline",
            "",
        ]
        + headline_paragraph(g)
        + ["", "## What moved it", ""]
        + waterfall_paragraph(g)
        + [
            "",
            "## Structure the headline rests on",
            "",
            west_core_paragraph(g),
            "",
            wear_paragraph(g),
            "",
            fade_paragraph(g),
            "",
            timing_paragraph(g),
            "",
            "## China's responses",
            "",
        ]
        + responses_table(g, PAIRS[0][0], PAIRS[0][1])
        + [
            "",
            "Response-strength thirds and the p6 held slices are not computed for a grid run; the responses above are the grid's own cells.",
            "",
            NOT_COMPUTED,
            "",
            "## Evidence and its independence",
            "",
            probe_paragraph(g),
            "",
            "## Known limitations and open items at the freeze",
            "",
            f"From validation/restructure/docs/OPEN_ITEMS.csv ({len(g.open_items)} items):",
            "",
        ]
        + open_item_lines(g)
        + ["", "## Status of the cells", ""]
        + pending_lines(g)
        + [""]
        + figure_lines(figures)
    )


def decision_brief(g: GridRun, figures=None) -> list[str]:
    """docs/DECISION_BRIEF.md as lines."""
    h = headline(g)
    r16 = h["relative"]["q16"]
    lead = (
        f"S. 4281 with China's retaliation (TC) delays China's installed AI compute by a median {f2(r16.p50)} months more than the "
        f"West's, 16 quarters after the cut (5-95%: {f2(r16.p05)} to {f2(r16.p95)})."
        if r16 is not None
        else "The headline cell is not in this run."
    )
    return (
        [
            "# Decision brief",
            "",
            f"Generated by `python -m pipeline.reports.decision_brief` from the grid run's own outputs {g.stamp}. Do not edit by hand. "
            f"The model is {MODEL_NAME}.",
            "",
            "## 1. The question and the answer",
            "",
            lead + (" Pending canonical: the figures are the frozen grid's." if g.pending else ""),
            "",
        ]
        + headline_paragraph(g)
        + [""]
        + responses_table(g, PAIRS[0][0], PAIRS[0][1])
        + [""]
        + responses_table(g, PAIRS[1][0], PAIRS[1][1])
        + ["", "## 2. What it turns on", ""]
        + waterfall_paragraph(g)
        + [
            "",
            west_core_paragraph(g),
            "",
            wear_paragraph(g),
            "",
            fade_paragraph(g),
            "",
            probe_paragraph(g),
            "",
            timing_paragraph(g),
            "",
            "## 3. What would settle it",
            "",
            "The open items at the freeze (validation/restructure/docs/OPEN_ITEMS.csv):",
            "",
        ]
        + open_item_lines(g, 400)
        + ["", "## 4. How much to trust it", ""]
        + pending_lines(g)
        + ["- " + NOT_COMPUTED, ""]
        + figure_lines(figures)
    )


def voi_run() -> str:
    """The p6 run the evidence database's value-of-information tables were computed on: the run named by the commit that last wrote
    validation/results/worth_learning.csv (pipeline.validation.voi records no run id in its outputs)."""
    out = subprocess.run(["git", "log", "-1", "--format=%s", "--", "validation/results/worth_learning.csv"], cwd=ROOT, capture_output=True, text=True).stdout
    m = re.search(r"p6-[0-9a-f]{12}", out)
    return m.group(0) if m else "(not recorded: the last commit writing validation/results/worth_learning.csv names no run)"


def item_status(r) -> str:
    """An open item's status ("open at the freeze" when blank)."""
    st = str(getattr(r, "status", "") or "")
    return "open at the freeze" if st in ("", "nan", "open") else st


def gap_list_rows(g: GridRun) -> list[tuple[str, str, str]]:
    """Section 6 rows, one per open item: (question, what it decides, status)."""
    return [
        (
            str(r.item),
            " ".join(str(r.what).split())[:500],
            f"resolved: {g.run_id} is {g.label}" if resolved(g, r) else f"{item_status(r)}; owner {r.owner}; {r.decision_id}",
        )
        for r in g.open_items.itertuples()
    ]


def gap_list_sobol(g: GridRun) -> list[str]:
    """The gap list's note that the grid run has no Sobol indices, with the probe in their place."""
    return [
        "",
        f"**Sobol total-order indices:** not computed for the grid run {g.run_id} ({g.label}); the last indices are a p6 run's, "
        "pre-restructure, and are not quoted. The CTS / IFP probe (grid/GRID_CTS_PROBE.csv) gives single-parameter swings on the "
        "headline instead:",
        "",
        probe_paragraph(g),
    ]


# ---------------------------------------------------------------- command line


def args(argv: list[str] | None, what: str = "the docs"):
    """Parse the docs command line."""
    ap = argparse.ArgumentParser(description=f"write {what} from a grid run")
    ap.add_argument("--grid-run", help="the grid run id (default: the canonical run in evidence/tables/run_roles.csv)")
    ap.add_argument("--pending", action="store_true", help="render a run that is not (yet) canonical, labelled 'pending canonical'")
    ap.add_argument("--out-dir", help="write the three documents here as .txt (default: docs/ as .md)")
    ap.add_argument("--release", action="store_true", help="refuse a tree with uncommitted changes")
    if what == "the docs":
        ap.add_argument(
            "--waterfall",
            help="the waterfall CSV the docs explain the run with (default: the canonical validation/restructure/waterfall/WATERFALL.csv; D-RS-CAND-01)",
        )
        ap.add_argument(
            "--figures", action="store_true", help="also write the figures (pipeline.reports.grid_figures) into <doc dir>/figures/ and link them (D-RS-FIG-01)"
        )
    return ap.parse_args(argv)


def is_grid(grid_run: str | None) -> bool:
    """Grid mode: a grid run named, or the canonical run is a grid run."""
    return bool(grid_run) or bool(GRID_ID.match(canonical()[0]))


def write(lines: list[str], out: Path) -> None:
    """Write lines to a file and print its path."""
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines).rstrip("\n") + "\n")
    print(f"-> {out.relative_to(ROOT) if out.is_relative_to(ROOT) else out}")


def main(argv: list[str] | None = None) -> None:
    """Write the model card, decision brief and gap list from a grid run."""
    a = args(argv)
    from . import gap_list
    from .stamp import git_sha

    if a.release and git_sha().endswith("+uncommitted"):
        raise SystemExit(f"refused for release: the tree has uncommitted changes (code {git_sha()})")
    g = load(a.grid_run, a.pending, a.waterfall)
    d = Path(a.out_dir) if a.out_dir else ROOT / "docs"
    ext = ".txt" if a.out_dir else ".md"
    figs = None
    if a.figures:
        from .grid_figures import render

        figs = render(g, d / "figures")
    write(model_card(g, figs), d / f"MODEL_CARD{ext}")
    write(decision_brief(g, figs), d / f"DECISION_BRIEF{ext}")
    gap_list.main(["--grid-run", g.run_id, *(["--pending"] if g.pending else []), "--out", str(d / f"GAP_LIST{ext}")], grid=g)


if __name__ == "__main__":
    main()
