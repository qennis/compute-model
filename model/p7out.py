"""The paired chain of effects (steps p7chain, p8chain, p8bchain; docs/history/TOY_MODEL_PHASE7.md B.3, G.3): from a reference run to
the current model, one step per adopted research block, decision and fix, on the same draws, at the lead slice (p central,
defect-limited).

A step is a set of model settings (a named variant) and a parameter table. The table is the one the phase-6 canonical run used
(phase7.reference_run/params_used.csv) with the rows of every change up to and including the step taken from the current tables;
phase7.changes_file (configs/phase7_changes.yaml) lists the rows each change introduced or changed (the research blocks' rows are
written there from the adopted proposals by pipeline.evidence.proposals, the decisions' and fixes' by hand). Draws are paired by
parameter name (each parameter has its own random stream, model.core.sample), so a step moves a draw only through the rows and
settings it changes. The first step (the phase-6 model) must reproduce the reference run's lead slice draw for draw: its values are
compared with the reference's per-draw outputs (chain7_check.csv). A row that differs from the reference but belongs to no change
is listed in chain7_unattributed.csv (the tests require none).

The same code runs phase 8's chain (configs/toy.yaml phase8, files chain8*.csv: model.run --steps p8chain) from phase 7's
canonical run, and phase 8b's (configs/toy.yaml phase8b, files chain8b*.csv: --steps p8bchain) from phase 8's; `key` names the config
block and `tag` the files' prefix."""

from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from . import phase2
from .core import PARAM_COLUMNS
from .p2out import _q
from .p6out import LEAD, slice_cfg
from .scenarios import variant_cfg

VALUES = ["value_low", "value_central", "value_high"]
ROOT = Path(__file__).resolve().parents[1]


def reference_table(cfg, key="phase7"):
    """The parameter table the reference (phase-6 canonical) run used, as model.core.load_params returns one."""
    ref = pd.read_csv(ROOT / cfg[key]["reference_run"] / "params_used.csv", dtype=str, keep_default_na=False).set_index("param")
    return ref[PARAM_COLUMNS[1:]]


def change_rows(cfg, key="phase7"):
    """Change id -> the parameter rows it introduced or changed."""
    doc = yaml.safe_load(open(ROOT / cfg[key]["changes_file"])) or {}
    return {k: list(v or []) for k, v in (doc.get("changes") or {}).items()}


def step_tables(table, cfg, key="phase7"):
    """[(step, its parameter table)] in chain order, and the rows of `table` that differ from the reference (or are new) but belong
    to no change. A step's table is cumulative: the reference with the rows of every change of this and the earlier steps.
    `old_rows` (config key, used by phase8b): rows a step's structure reads before the change that brings in their values, at their
    old values {row: [low, central, high]} until that change (the row's other columns from `table`)."""
    ref, rows = reference_table(cfg, key), change_rows(cfg, key)
    old = cfg[key].get("old_rows") or {}
    listed = {r for rs in rows.values() for r in rs}
    missing = sorted(r for r in listed | set(old) if r not in table.index)
    assert not missing, f"{cfg[key]['changes_file']} names rows that are not in the parameter tables: {missing}"
    out, done = [], []
    for st in cfg[key]["chain"]:
        unknown = [c for c in st.get("changes", []) if c not in rows]
        assert not unknown, f"chain step {st['step']}: unknown changes {unknown}"
        done += st.get("changes", [])
        t = ref.copy()
        for c in done:
            for r in rows[c]:
                t.loc[r] = table.loc[r]
        brought = {r for c in done for r in rows[c]}
        for r, v in old.items():
            if r not in brought:
                t.loc[r] = table.loc[r]
                t.loc[r, VALUES] = [_text(x) for x in v]
        out.append((st, t))
    same = table.index.intersection(ref.index)
    differ = [r for r in same if tuple(table.loc[r, VALUES]) != tuple(ref.loc[r, VALUES])]
    unattributed = sorted(r for r in differ + list(table.index.difference(ref.index)) if r not in listed)
    return out, unattributed


def _text(x):
    """A value as the parameter tables write it (1.0 -> "1")."""
    return f"{float(x):g}"


def check_first_step(stack, cfg, out, key="phase7", tag="chain7"):
    """The first step against the reference run's own per-draw outputs at the lead slice (claim quarters): the largest absolute
    difference by pair and series. Zero means the chain starts from the reference run exactly."""
    path = ROOT / cfg[key]["reference_run"] / "outputs" / "draws.parquet"
    if not path.exists():
        print(f"chain: {path} not here (gitignored, made by pipeline.runs.outputs): the first step is not checked")
        return None
    o = pd.read_parquet(path)
    o = o[o.slice == "p-central_op-" + LEAD[1]]
    rows = []
    for (a, r), ser in stack.items():
        for s in ("relative_installed", "delay_china_installed", "rest_loss"):
            g = o[(o.allied == a) & (o.retaliation == r) & (o.series == s)]
            if g.empty or s not in ser:
                continue
            w = g.pivot(index="draw", columns="q_since_cut", values="value").sort_index()
            x = ser[s][:, w.columns.to_numpy()]
            rows.append(dict(allied=a, retaliation=r, series=s, draws=len(w), max_abs_diff=float(np.nanmax(np.abs(x[: len(w)] - w.to_numpy())))))
    res = pd.DataFrame(rows)
    res.to_csv(out / f"{tag}_check.csv", index=False)
    print(f"chain: the first step against {path.parent.parent.name}: largest difference {res.max_abs_diff.max():.3g} over {len(res)} pair-series")
    return res


def chain(table, cfg, grid, out, key="phase7", tag="chain7"):
    """Each step of <key>.chain on <key>.chain_pairs at the lead slice: levels and the paired difference from the step before,
    by pair, series and quarter since the cut (<tag>.csv)."""
    pc = cfg[key]
    H = phase2.HEAD
    keep = [f"relative_{m}" for m in phase2.MEASURES] + [f"delay_china_{H}", "rest_loss", "fade_loss_ai", "fade_loss_rest"]
    base = slice_cfg(dict(cfg, phase2=dict(cfg[pc["block"]], report={"chain": pc["chain_pairs"]})), *LEAD)
    steps, unattributed = step_tables(table, cfg, key)
    pd.DataFrame(dict(param=unattributed)).to_csv(out / f"{tag}_unattributed.csv", index=False)
    if unattributed:
        print(f"chain: {len(unattributed)} rows differ from the reference but belong to no change: {unattributed[:10]}")
    stacks, rows, prev = {}, [], None
    for st, t in steps:
        name = st["step"]
        print(f"chain step {name} (settings: {st.get('variant', 'default')})")
        _, _, stack, _ = phase2.ensemble(t, variant_cfg(base, st.get("variant", "default")), grid)
        stacks[name] = stack
        if prev is None:
            check_first_step(stack, cfg, out, key, tag)
        for (a, r), ser in stack.items():
            for s in keep:
                if s not in ser:
                    continue
                rows.append(pd.DataFrame(dict(step=name, allied=a, retaliation=r, series=s, part="level", **_q(ser[s]))))
                if prev and s in stacks[prev][a, r]:
                    rows.append(
                        pd.DataFrame(dict(step=name, allied=a, retaliation=r, series=s, part=f"less {prev} (paired)", **_q(ser[s] - stacks[prev][a, r][s])))
                    )
        prev = name
    res = pd.concat(rows, ignore_index=True)
    res.to_csv(out / f"{tag}.csv", index=False)
    show = res[(res.series == f"relative_{H}") & res.q_since_cut.isin([8, 16, 28]) & res.allied.isin(["M", "M-full", "M-fold"])]
    print(show.pivot_table(index=["allied", "retaliation", "part", "step"], columns="q_since_cut", values="p50", sort=False).round(2).to_string())
    return res
