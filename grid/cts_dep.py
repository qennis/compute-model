"""Which grid cells run through a parameter CTS / IFP sets (D-RS-GRID-38, D-RS-GRID-42).

load_status: the CTS-independence status (and cts_ifp_sets, our_central) of every parameter, read at build time from the
re-derivation files (validation/restructure/px/CTS_INDEPENDENCE*.csv, validation/restructure/CTS_INDEPENDENCE.csv), else the
coordinator's list (grid/inputs/cts_ifp_dependent_rows.csv, sole == True standing in for cts_only). A param is tagged if it is
cts_only or its cts_ifp_sets is not none (D-RS-GRID-42); its kind: cts_only, else cts_sets_<ends>. read_paths: each tagged param's
path (china, west, china_econ, west_econ, none) from grid/cts_read_paths.csv, then the block rule. annotate: the cts_dependent columns.
"""

from __future__ import annotations

import fnmatch
import hashlib
import re
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CTS_ONLY = "cts_only_no_primary_found"
STATUSES = ("independent", "cts_as_one_of_several", CTS_ONLY)
OPEN = "open"  # an interim row, not yet classified: does not override (D-RS-GRID-39)
STATUS_GLOBS = ("validation/restructure/px/CTS_INDEPENDENCE*.csv", "validation/restructure/CTS_INDEPENDENCE*.csv")
FALLBACK = Path("grid/inputs/cts_ifp_dependent_rows.csv")
ENDS = ("low", "central", "high")
INTERP = "interpretation"  # D-RS-GRID-42a (PX2's D-RS-PX2-07): the value is CTS-free, its reading (to the PRC = Chinese-owned) is CTS's
SET_TOKENS = ENDS + (INTERP,)
# the CTS-relayed figure an interpretation row is read against, from its re-derivation file's diff_and_why (D-RS-GRID-42a)
INTERP_XCHECK = re.compile(r"Chinese-owned (\d+(?:\.\d+)?)")
RANGE_PINS = ("range", "slice", "pm25", "")  # D-RS-GRID-40's pins ('' = a row the probe could not pin)
OWN_PIN = "own_central"  # D-RS-GRID-42: the kept central against the re-derivation's own central
INTERP_PIN = "interpretation"  # D-RS-GRID-42a: the kept value against the CTS-relayed cross-check
LIKE_PINS = (OWN_PIN, INTERP_PIN)  # the like-for-like pins (cts_own_central_* columns)
READ_PATHS = Path("grid/cts_read_paths.csv")
WEST_ECON_LINES = ("output_va", "gross_output", "supplier_va", "delayed_capex", "firm_loss")
CHINA_ECON_LINES = ("realloc_cost", "fade_loss", "idle_stockpile_cost", "export_revenue", "downstream_va")
# D-RS-AL-01, -01a, -01b: which West-core rows a West cell reads, by model.west_core_power (west_core_scope west, west_core_paths min;
# any other setting keeps the lists before). anchored: k = (1 + west.chip_margin) x GW0 / rated need, so GW and every cohort's kW
# scale together and GW0 (west_core.gw0.us) and kW per chip (west_core.kw_per_*) cancel, exact to rounding (<= 3e-14 relative),
# from compute, months and binding: GW0 is read only by the GW lines, kW by none (diagnostics only); margin: GW0 = rated need /
# (1 + margin), k = 1: gw0.us by none, kW only by the GW lines; evidence: gw0.us by every cell but the supply path, kW by every cell
# but the supply path and the GW lines. Under anchored and margin the power path's end-2026 scale is west.chip_margin. The supply
# path (installed, added_q, supply_capacity = the installed stock, D-RS-C2-09) reads neither under any mode. Extension (D-RS-AL-01b):
# b300e_per_wafer.* feed only the wafers diagnostic and us_flow_ratio.* only the US region (scope us), so no West cell reads them;
# the stock's rows (sales_scale, install_lag_q, cn_sales.*) reach the GW lines only through margin's rated need.
GW0_ROW = "west_core.gw0.us"
KW_ROWS = "west_core.kw_per_*"
NO_CELL_ROWS = ("west_core.b300e_per_wafer.*", "west_core.us_flow_ratio.*")
STOCK_ROWS = ("west_core.sales_scale", "west_core.install_lag_q", "west_core.cn_sales.*")
GW_LINES = ("installed_power", "power_short")
SUPPLY_LINES = ("installed", "added_q", "supply_capacity")
POWER_MODES = ("anchored", "margin", "evidence")


TIMES = Path("grid/inputs/cts_status_file_times.csv")  # release 1.0.0: each status file's last commit time in the project history


def _commit_time(path: Path, root: Path) -> float:
    """The file's last commit time: as recorded in TIMES (the release has one commit, so git cannot order the files), else git, else
    the file's mtime."""
    rec = Path(root) / TIMES
    if rec.exists():
        t = pd.read_csv(rec).set_index("path").commit_time
        rel = str(path.relative_to(root))
        if rel in t.index:
            return float(t[rel])
    try:
        out = subprocess.run(
            ["git", "log", "-1", "--format=%ct", "--", str(path.relative_to(root))], cwd=root, capture_output=True, text=True, check=True
        ).stdout.strip()
        if out:
            return float(out)
    except (subprocess.CalledProcessError, ValueError):
        pass
    return path.stat().st_mtime


def load_status(root: Path = ROOT) -> tuple[pd.DataFrame, dict]:
    """(status table: param, status, file, time; provenance). The coordinator's list (FALLBACK, sole == True as cts_only) is the
    base layer; a re-derivation row (validation/restructure/px/CTS_INDEPENDENCE*.csv: param_id or param, status, optional date) overrides it
    for its param, the latest winning (its date, else its file's last commit time); status "open" (not yet classified) does not
    override; two latest re-derivation rows with different statuses raise (D-RS-GRID-38, -39)."""
    root = Path(root)
    d = pd.read_csv(root / FALLBACK)
    rows = [
        pd.DataFrame(
            {
                "param": d["param_id"].astype(str),
                "status": np.where(d["sole"].astype(bool), CTS_ONLY, "cts_as_one_of_several"),
                "sets": "none",
                "our_central": np.nan,
                "xcheck": np.nan,
                "file": str(FALLBACK),
                "time": -np.inf,
            }
        )
    ]
    files = sorted({f for g in STATUS_GLOBS for f in root.glob(g)})
    n_open = 0
    for f in files:
        d = pd.read_csv(f)
        pc = "param" if "param" in d.columns else "param_id" if "param_id" in d.columns else None
        if pc is None or "status" not in d.columns:
            raise ValueError(f"{f}: a CTS-independence file needs columns param (or param_id) and status; has {list(d.columns)}")
        bad = sorted(set(d["status"].astype(str)) - set(STATUSES) - {OPEN})
        if bad:
            raise ValueError(f"{f}: unknown status {bad}; expected {STATUSES} or {OPEN!r}")
        ft = _commit_time(f, root)
        t = pd.to_datetime(d["date"], errors="raise").map(lambda x: x.timestamp()) if "date" in d.columns else pd.Series(ft, index=d.index)
        keep = d["status"].astype(str) != OPEN
        n_open += int((~keep).sum())
        sets = d["cts_ifp_sets"].fillna("none").astype(str).str.strip() if "cts_ifp_sets" in d.columns else pd.Series("none", index=d.index)
        badsets = sorted({x for v in sets for x in v.split(";")} - set(SET_TOKENS) - {"none"})
        if badsets:
            raise ValueError(f"{f}: unknown cts_ifp_sets token(s) {badsets}; expected ';'-joined {SET_TOKENS} or none")
        oc = pd.to_numeric(d["our_central"], errors="coerce") if "our_central" in d.columns else pd.Series(np.nan, index=d.index)
        why = d["diff_and_why"].fillna("").astype(str) if "diff_and_why" in d.columns else pd.Series("", index=d.index)
        xc = pd.Series(
            [float(m.group(1)) if (INTERP in st.split(";") and (m := INTERP_XCHECK.search(w))) else np.nan for st, w in zip(sets, why)], index=d.index
        )
        rows.append(
            pd.DataFrame(
                {
                    "param": d.loc[keep, pc].astype(str),
                    "status": d.loc[keep, "status"].astype(str),
                    "sets": sets[keep],
                    "our_central": oc[keep],
                    "xcheck": xc[keep],
                    "file": str(f.relative_to(root)),
                    "time": t[keep],
                }
            )
        )
    st = pd.concat(rows, ignore_index=True)
    src = {
        "source": ("lanes over the coordinator's list" if files else "coordinator's list only (sole == True as cts_only)"),
        "files": {r: hashlib.sha256((root / r).read_bytes()).hexdigest() for r in sorted(set(st.file) | {str(FALLBACK)})},
        "open_rows_ignored": n_open,
    }
    latest = st.groupby("param")["time"].transform("max")
    top = st[st.time == latest]
    clash = top.groupby("param")["status"].nunique()
    if (clash > 1).any():
        p = clash[clash > 1].index[0]
        raise ValueError(f"CTS-independence status conflict for {p}: {top[top.param == p][['status', 'file']].to_dict('records')}")
    out = top.drop_duplicates("param").sort_values("param").reset_index(drop=True)
    out["kind"] = [kind_of(s_, k_) for s_, k_ in zip(out.status, out.sets)]
    src["cts_only"] = sorted(out.param[out.status == CTS_ONLY])
    tg = out[out.kind != ""]
    src["tagged"] = dict(zip(tg.param, tg.kind))  # D-RS-GRID-42: cts_only or cts_sets_<ends>
    oc = tg[tg.sets.str.split(";").map(lambda x: "central" in x) & tg.our_central.notna()]
    src["own_central"] = {p: float(v) for p, v in zip(oc.param, oc.our_central)}
    xc = tg[tg.sets.str.split(";").map(lambda x: INTERP in x) & tg.xcheck.notna()]
    src["interpretation"] = {p: float(v) for p, v in zip(xc.param, xc.xcheck)}  # D-RS-GRID-42a
    src["interpretation_without_xcheck"] = sorted(set(tg.param[tg.sets.str.split(";").map(lambda x: INTERP in x)]) - set(xc.param))
    src["from_lanes"] = int((out.file != str(FALLBACK)).sum())
    return out, src


def kind_of(status: str, sets: str) -> str:
    """A param's tag kind (D-RS-GRID-42): cts_only (status first), else cts_sets_<ends> ('+'-joined, low / central / high order) where
    CTS / IFP sets an end, else '' (not tagged)."""
    if status == CTS_ONLY:
        return "cts_only"
    ends = [e for e in SET_TOKENS if e in str(sets).split(";")]
    return "cts_sets_" + "+".join(ends) if ends else ""


def read_paths(params, draw_names, root: Path = ROOT) -> dict[str, tuple[str, str]]:
    """{param: (path, reason)}: grid/cts_read_paths.csv's first matching pattern, else: not in the grid's draw table -> none,
    else china (every other drawn row feeds the China core)."""
    rules = pd.read_csv(Path(root) / READ_PATHS)
    names = set(draw_names)
    out = {}
    for p in params:
        hit = next(((r.path, r.reason) for r in rules.itertuples() if fnmatch.fnmatchcase(p, r.pattern)), None)
        if hit is None:
            hit = (
                ("china", "a row of the grid's draw table outside the West and econ blocks: read by the China core")
                if p in names
                else ("none", "not in the grid's draw table (not read by any grid run)")
            )
        elif hit[0] in ("china", "west") and p not in names:
            hit = ("none", f"not in the grid's draw table (its block would be {hit[0]})")
        out[p] = hit
    return out


def cell_paths(side: str, axis: str, line: str) -> frozenset:
    """The model paths a cell's value runs through (D-RS-GRID-38)."""
    if side == "relative":
        return frozenset({"china", "west"})
    if side == "china":
        return frozenset({"china", "china_econ"}) if axis == "usd" and line in CHINA_ECON_LINES else frozenset({"china"})
    if axis == "usd" and line == "toolmaker_revenue":
        return frozenset({"china"})
    if axis == "usd" and line in WEST_ECON_LINES:
        return frozenset({"west_econ"})
    return frozenset({"west"})


def west_core_read(param: str, side: str, axis: str, line: str, mode: str | None) -> bool:
    """Whether a cell (side, axis, line) reads West-core row `param` under model.west_core_power `mode` (D-RS-AL-01, -01a, -01b; the
    rules above GW0_ROW). Rows the rules do not name, and every row under no mode (None: the rule before), are read as their path
    says."""
    if mode is None:
        return True
    if mode not in POWER_MODES:
        raise ValueError(f"west_core_power {mode!r}: expected one of {POWER_MODES}")
    m = lambda pats: any(fnmatch.fnmatchcase(param, x) for x in ((pats,) if isinstance(pats, str) else pats))  # noqa: E731
    gw_cell = side == "west" and axis == "gw" and line in GW_LINES
    supply_cell = side == "west" and axis == "h100e" and line in SUPPLY_LINES
    if m(NO_CELL_ROWS):
        return False
    if m(STOCK_ROWS):
        return not gw_cell or mode == "margin"
    if param == GW0_ROW:
        return gw_cell if mode == "anchored" else (not supply_cell) if mode == "evidence" else False
    if m(KW_ROWS):
        return gw_cell if mode == "margin" else (not supply_cell and not gw_cell) if mode == "evidence" else False
    return True


def annotate(
    df: pd.DataFrame,
    paths: dict[str, tuple[str, str]],
    kinds: dict[str, str],
    probe: pd.DataFrame | None = None,
    power_mode: str | dict[str, str] | None = None,
) -> pd.DataFrame:
    """df with the cts_dependent columns (D-RS-GRID-38, -42): the tagged params on the cell's paths and their kinds, and from the
    pin probe's table the range-type swing (D-RS-GRID-39) and the own-central swing (D-RS-GRID-42). power_mode (D-RS-AL-01): the
    model.west_core_power the cell's combo runs under, one for all cells or {combo: mode} (a combo not listed: no mode); under
    any mode a cell does not list a West-core row it does not read (west_core_read). None: the rule before."""
    by_path: dict[str, list[str]] = {}
    for p, (path, _) in paths.items():
        by_path.setdefault(path, []).append(p)
    modes = [power_mode.get(c) for c in df.combo] if isinstance(power_mode, dict) else [power_mode] * len(df)
    key = list(zip(df.side, df.axis, df.line, modes))
    params = {}
    for s, a, ln, md in dict.fromkeys(key):
        params[(s, a, ln, md)] = ";".join(sorted(p for path in cell_paths(s, a, ln) for p in by_path.get(path, []) if west_core_read(p, s, a, ln, md)))
    par = pd.Series([params[k] for k in key], index=df.index)
    built = df.status != "not_built"
    par = par.where(built, "")
    dep = par != ""
    kin = par.map(lambda x: ";".join(kinds[p] for p in x.split(";")) if x else "")
    pr = None if probe is None or probe.empty else probe
    if pr is not None and "pin_kind" not in pr.columns:
        pr = pr.assign(pin_kind="range")
    rng = None if pr is None else pr[pr.pin_kind.fillna("").isin(RANGE_PINS)]
    own = None if pr is None else pr[pr.pin_kind.fillna("").isin(LIKE_PINS)]
    swing, sparam, sreason = swings(df, par, dep, rng, covered=None if pr is None else set(pr.combo))
    oswing, oparam, oreason = swings(
        df, par, dep, own, covered=None if pr is None else set(pr.combo), have=set() if own is None else set(own.param), none_reason="no_own_central"
    )
    out = df.copy()
    out["cts_dependent"] = dep.astype(bool)
    out["cts_dependent_params"] = par
    out["cts_dependent_kinds"] = kin
    out["cts_dependent_swing"] = swing
    out["cts_swing_param"] = sparam
    out["cts_swing_reason"] = sreason
    out["cts_own_central_swing"] = oswing
    out["cts_own_central_param"] = oparam
    out["cts_own_central_reason"] = oreason
    return out


PROBE_KEY = ["combo", "side", "axis", "line", "level", "horizon"]


def swings(
    df: pd.DataFrame, par: pd.Series, dep: pd.Series, probe: pd.DataFrame | None, covered: set | None = None, have: set | None = None, none_reason: str = ""
):
    """Per cell: the largest |swing| among its tagged params in the probe rows for its combo, side, axis, line, level and horizon
    (signed as found), that param, and a reason code where there is none (D-RS-GRID-39). `covered`: the combos the whole probe
    covers (default: probe's own); `have` / `none_reason` (D-RS-GRID-42): a dependent cell none of whose params is in `have` gets
    none_reason (no_own_central)."""
    swing = pd.Series(np.nan, index=df.index)
    sparam = pd.Series("", index=df.index, dtype=object)
    reason = pd.Series("not_dependent", index=df.index, dtype=object)
    reason[df.status == "not_built"] = "not_built"
    if covered is None:
        covered = set() if probe is None else set(probe.combo)
    if probe is None or probe.empty or not covered:
        reason[dep] = "probe_not_covering_combo"
        if have is not None:
            reason[dep & ~par.map(lambda x: bool(set(x.split(";")) & have))] = none_reason
        return swing, sparam, reason
    reason[dep & ~df.combo.isin(covered)] = "probe_not_covering_combo"
    reason[dep & df.combo.isin(covered)] = "probe_not_covering_metric"
    if have is not None:
        reason[dep & ~par.map(lambda x: bool(set(x.split(";")) & have))] = none_reason
    pr = probe.reset_index(drop=True)  # a unique index (idxmax below)
    pr["abs"] = pr.swing.abs()
    groups = {k: g for k, g in pr.groupby(PROBE_KEY)}
    cand = dep & df.combo.isin(covered)
    for i in np.flatnonzero(cand.to_numpy()):
        r = df.iloc[i]
        g = groups.get(tuple(r[c] for c in PROBE_KEY))
        if g is None:
            continue
        g = g[g.param.isin(par.iat[i].split(";"))]
        if g.empty:
            continue
        gv = g[g["abs"].notna()]
        if gv.empty:
            reason.iat[i] = "no_range"
            continue
        top = gv.loc[gv["abs"].idxmax()]
        swing.iat[i], sparam.iat[i], reason.iat[i] = float(top.swing), str(top.param), ""
    return swing, sparam, reason
