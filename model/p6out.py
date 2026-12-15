"""Outputs of the p6 step (config block phase6): the p5 tables at every slice of p (the chance a set-up after a major interruption is
not restored without ASML: low, central, high) and of SMIC's operating point (defect-limited, litho-limited), each in a folder of its
own and never averaged; the full headline grid in one table; the effect of each change in phase6.chain on the same draws (the chain);
and the yield-curve checks: the rest's loss, the AI subfleet's relative loss, and the donor pool's timing under full priority."""

from datetime import datetime

import numpy as np
import pandas as pd

from econ.china_econ.rest import fade_rows

from . import p5out, phase2
from .p2out import _q
from .scenarios import variant_cfg

LEAD = ("central", "defect")


def slice_cfg(cfg, p, op):
    """The config at one slice: setup_p p and SMIC operating point op."""
    return dict(cfg, model=dict(cfg["model"], setup_p=p, smic_op=op))


def _inline(cfg):
    """The config run inside one worker process: its ensemble's batch blocks run in that process (no pool within a pool)."""
    return dict(cfg, morris=dict(cfg["morris"], workers=1))


def _slice(table, cfg, grid, out, p, op, inline=False):
    """One slice: the p5 tables in a folder of its own; returns its rows of the combined tables (head, fold, rest, fade)."""
    pc = cfg["phase6"]
    d = out / f"slice_p-{p}_op-{op}"
    d.mkdir()
    print(f"[{datetime.now():%Y-%m-%d %H:%M:%S}] p6 slice p {p}, operating point {op}", flush=True)
    c = slice_cfg(cfg, p, op)
    res = p5out.write(table, _inline(c) if inline else c, grid, d, block="phase6", full=(p, op) == LEAD)
    tag = dict(p=p, smic_op=op)
    fades = fade_rows(res["stack"], pc["policies"], tag)  # built by econ.china_econ.rest
    return res["head"].assign(**tag), res["fold"].assign(**tag), res["rest_cost"].assign(**tag), fades


def _chain_keep():
    H = phase2.HEAD
    return [f"relative_{m}" for m in phase2.MEASURES] + [f"delay_china_{H}", "rest_loss", "fade_loss_ai", "fade_loss_rest"]


def _chain_base(cfg):
    pc = cfg["phase6"]
    return slice_cfg(dict(cfg, phase2=dict(pc, report={"chain": pc["chain_pairs"]})), *LEAD)


def _chain_step(table, cfg, grid, step, inline=False):
    """One step of the chain: its ensemble at the lead slice, only the series the chain table reads."""
    print(f"[{datetime.now():%Y-%m-%d %H:%M:%S}] p6 chain step {step}", flush=True)
    c = variant_cfg(_chain_base(cfg), step)
    _, _, stack, _ = phase2.ensemble(table, _inline(c) if inline else c, grid, keep=_chain_keep() + ["short_*"])
    return stack


_CTX: tuple = ()


def _init(*ctx):
    global _CTX
    _CTX = ctx


def _task(task):
    """A worker's share of the p6 outputs: one slice, or one chain step's ensemble. Its own context
    (scenarios._CONTEXT is the ensemble's, which the inline batch blocks set)."""
    table, cfg, grid, out = _CTX
    return _slice(table, cfg, grid, out, *task[1:], inline=True) if task[0] == "slice" else _chain_step(table, cfg, grid, task[1], inline=True)


def write(table, cfg, grid, out):
    """The six slices and the chain. With the batch layer (model.bseries) every slice and every chain step runs in a process of its own
    at once (each computes its ensemble in its own process, in batch blocks), and the combined tables are put together in the slices'
    order; MATCH_BATCH=0 runs them one after another, each ensemble over the pool. The same numbers either way."""
    from . import bseries

    pc = cfg["phase6"]
    slices = [(p, op) for p in pc["slices"]["p"] for op in pc["slices"]["smic_op"]]
    if bseries.enabled():
        tasks = [("slice", p, op) for p, op in slices] + [("chain", step) for step in pc["chain"]]
        with bseries.pool(min(bseries.workers(cfg), len(tasks)), initializer=_init, initargs=(table, cfg, grid, out)) as pool:
            res = pool.map(_task, tasks, chunksize=1)
        parts, stacks = res[: len(slices)], dict(zip(pc["chain"], res[len(slices) :]))
    else:
        parts = [_slice(table, cfg, grid, out, p, op) for p, op in slices]
        stacks = {step: _chain_step(table, cfg, grid, step) for step in pc["chain"]}
    # The full grid, one row per slice x case x policy x series x quarter (quantiles and shares over thresholds)
    pd.concat([x[0] for x in parts], ignore_index=True).to_csv(out / "headline_grid6.csv", index=False)
    pd.concat([x[1] for x in parts], ignore_index=True).to_csv(out / "fold_by_country6.csv", index=False)
    pd.concat([x[2] for x in parts], ignore_index=True).to_csv(out / "rest_cost6.csv", index=False)
    pd.concat([f for x in parts for f in x[3]], ignore_index=True).to_csv(out / "fade_loss6.csv", index=False)
    chain_table(cfg, stacks, out)


def chain(table, cfg, grid, out):
    """The effect of each change on the same draws (common random numbers): each step of phase6.chain is run on
    phase6.chain_pairs, at the lead slice (p central, defect-limited)."""
    return chain_table(cfg, {step: _chain_step(table, cfg, grid, step) for step in cfg["phase6"]["chain"]}, out)


def chain_table(cfg, stacks, out):
    """chain6.csv from the chain steps' stacks (step -> pair -> series -> draws x quarters), in the steps' order."""
    pc = cfg["phase6"]
    H = phase2.HEAD
    keep = _chain_keep()
    rows = []
    for step in pc["chain"]:
        stack = stacks[step]
        groups = [s for s in next(iter(stack.values())) if s.startswith("short_")]
        prev = pc["chain"][pc["chain"].index(step) - 1] if step != pc["chain"][0] else None
        for (a, r), ser in stack.items():
            for s in keep + groups:
                if s not in ser:
                    continue
                rows.append(pd.DataFrame(dict(step=step, allied=a, retaliation=r, series=s, part="level", **_q(ser[s]))))
                if prev and s in stacks[prev][a, r]:
                    rows.append(
                        pd.DataFrame(dict(step=step, allied=a, retaliation=r, series=s, part=f"less {prev} (paired)", **_q(ser[s] - stacks[prev][a, r][s])))
                    )
                if s.startswith("short_"):
                    rows.append(
                        pd.DataFrame(
                            dict(
                                step=step,
                                allied=a,
                                retaliation=r,
                                series=s,
                                part="share of draws with over 10% of the gap unfilled",
                                q_since_cut=np.arange(ser[s].shape[1]),
                                p50=(ser[s] > 0.1).mean(axis=0),
                            )
                        )
                    )
    res = pd.concat(rows, ignore_index=True)
    res.to_csv(out / "chain6.csv", index=False)
    show = res[(res.series == f"relative_{H}") & res.q_since_cut.isin([8, 16, 28]) & res.allied.isin(["M", "M-full", "M-fold"])]
    print(show.pivot_table(index=["allied", "retaliation", "part", "step"], columns="q_since_cut", values="p50", sort=False).round(1).to_string())
    return res
