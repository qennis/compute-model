"""Policy bridge: run library policy entries through the China core and the West core (unchanged), on the shared draw index.

A policy entry becomes the engines' inputs only through library.to_model_inputs: hits.china is the China block's c_A, model_flags go
to the config's `model:` block (cfg_model), hits.west would be c_Z. The core is the batch layer the canonical run uses
(model.bseries.series, the same function phase2.ensemble runs), on a config whose scenario block holds the library's entries
instead of configs/toy.yaml's named texts. Nothing in model/ or configs/ is read for the entry's definition.

timing / leakage: no policy entry here writes a non-default value (the defaults are the scenario.* rows the engines read already), so
nothing is mapped; an entry that writes one is refused here rather than silently ignored.
triggers: carried to the grid's combo by the caller; the engines do not evaluate them (the coupled responses are handled elsewhere).

API:
    module_table() -> this module's own params rows (library/params/a1_policies.csv), drawn as module "a1_policies" on the index
    library(ctx_rows=...) -> the loaded library with those rows in its context
    lead_cfg(cfg=None) -> configs/toy.yaml at the phase-6 lead slice (setup_p central, smic_op defect), as the canonical headline
    jobs_for(lib, ids, cfg) -> [(cfg_k, [(id, 'R0')])]: one engine config per distinct cfg_model
    months(P, cfg_k, grid, pairs) -> {(id, r): {series: (N, K+1)}} delay series (months), per draw
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from library import default_context, load_library, refuse_unmapped, to_model_inputs

ROOT = Path(__file__).resolve().parents[2]
MODULE = "a1_policies"
MODULE_TABLE = ROOT / "library" / "params" / "a1_policies.csv"
R0 = "R0"
MEASURES = ("installed", "used_trend", "used_flat")
KEEP = tuple(f"{s}_{m}" for m in MEASURES for s in ("delay_china", "delay_west", "relative"))
GRID_LINE = {"installed": "delay_installed", "used_trend": "delay_in_use_trend", "used_flat": "delay_in_use_flat"}


def module_table() -> pd.DataFrame:
    """This module's own rows, in the params/ format (core.PARAM_COLUMNS), indexed by param."""
    from model import core

    df = pd.read_csv(MODULE_TABLE, dtype=str, keep_default_na=False)
    assert list(df.columns) == core.PARAM_COLUMNS, f"{MODULE_TABLE}: unexpected columns {list(df.columns)}"
    assert not df.param.duplicated().any()
    return df.set_index("param")


def library(root: str | Path | None = None):
    """The policy library, with this module's params rows in its context."""
    ctx = default_context(extra_rows=tuple(module_table().index))
    return load_library(root, ctx) if root else load_library(ctx=ctx)


def lead_cfg(cfg: dict | None = None) -> dict:
    """The lead slice's config (central setup, SMIC defect)."""
    cfg = cfg or yaml.safe_load((ROOT / "configs/toy.yaml").read_text())
    return dict(cfg, model=dict(cfg["model"], setup_p="central", smic_op="defect"))  # model.p6out.slice_cfg(cfg, *LEAD)


def inputs(entry: dict):
    """to_model_inputs, refusing what the engines would not read: a timing / leakage value other than the defaults,
    a West or west_econ hit on a policy (none here)."""
    mi = refuse_unmapped(to_model_inputs(entry), entry["id"])  # the library's guard (D-RS-RELCLEAN-02b), also applied by grid.build
    if mi.c_Z or mi.west_econ:
        raise ValueError(f"{entry['id']}: a policy with West hits (lane A2's engine path)")
    return mi


def _key(d: dict) -> str:
    return yaml.safe_dump(d, sort_keys=True)


def jobs_for(lib, ids, cfg: dict, retal: dict | None = None) -> list[tuple[dict, list]]:
    """Group the entries by their cfg_model; each group is one engine config whose scenario block is {id: c_A} and whose `model:`
    block is the base config's updated with the entry's model_flags (as model.scenarios.variant_cfg applies a named variant).
    retal: {retaliation id: c_Z} paired with every entry beside R0 (to_model_inputs(retaliation entry).c_Z; a policy's sunset
    passes to its paired retaliation in the core, as before)."""
    retal = retal or {}
    groups: dict[str, tuple[dict, dict]] = {}
    for i in ids:
        mi = inputs(lib.get(i))
        k = _key(mi.cfg_model)
        groups.setdefault(k, (mi.cfg_model, {}))[1][i] = dict(mi.c_A)
    out = []
    for cfg_model, allied in groups.values():
        names = list(allied)
        pairs = [(a, r) for a in names for r in (R0, *retal)]
        block = {"headline": names[0], "allied": allied, "retaliation": {R0: {}, **retal}, "report": {"a1": [list(x) for x in pairs]}}
        out.append((dict(cfg, model=dict(cfg["model"], **cfg_model), phase2=block), pairs))
    return out


def set_cut_high(table) -> None:
    """phase2.ensemble's process-wide K (the latest cut quarter), set the same way."""
    from model import phase2
    from model.core import ranged

    phase2._CUT_HIGH["v"] = ranged(table).get("scenario.cut_start_q", (0, 0, float(table.value_central["scenario.cut_start_q"])))[2]


def months(P: dict, cfg: dict, grid, pairs) -> dict:
    """bseries.series on the batch parameter set P: the delay series only, (N, K+1) months by quarter since the cut."""
    from model import bseries

    out, _ = bseries.series(P, cfg, grid, pairs)
    return {pair: {s: x for s, x in ser.items() if s in KEEP} for pair, ser in out.items()}


def block(P: dict, a: int, b: int) -> dict:
    """Draws a..b-1 of a batch parameter set."""
    out = {k: (v[a:b] if isinstance(v, np.ndarray) and v.ndim and len(v) == P["_N"] else v) for k, v in P.items() if k != "_N"}
    out["_N"] = b - a
    return out
