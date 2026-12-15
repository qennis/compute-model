"""docs/perf/PLAN_2026-10-29.md, item 3: voi's fits split into K shards (pipeline.validation.voi --shard i/K) and merged (--from-shards K).
The partition covers every fit task exactly once, the same way every time; the outputs assembled from the shards' results are the same
bytes as those of the pool (here on a small synthetic run: two blocks, a copula group held fixed, a decision whose EVPI is +0.0)."""

import numpy as np
import pandas as pd
import pytest

from pipeline.validation import voi


def _synthetic(n: int = 150, seed: int = 3):
    rng = np.random.default_rng(seed)
    factor, corr = rng.uniform(0, 1, n), rng.uniform(0.3, 0.9, n)
    P = pd.DataFrame(
        {
            "litho.a": rng.uniform(size=n),
            "litho.b": rng.normal(size=n),
            "realloc.c": rng.uniform(size=n),
            "conv.d": rng.uniform(size=n),
            "west.e": 0.7 * factor + 0.3 * rng.uniform(size=n),
            "west.f": 0.5 * factor + 0.5 * rng.uniform(size=n),
            "sample.g.factor": factor,
            "sample.g.corr": corr,
        }
    )
    y = 4 * P["litho.a"].to_numpy() + 3 * P["west.e"].to_numpy() + rng.normal(0, 1, n) - 3
    Y = {("M", "TC", 4): y, ("M", "TC", 8): y + P["realloc.c"].to_numpy()}
    base = dict(allied="M", retaliation="TC", fa=9, ma=1)
    decs = [
        dict(base, kind="claim", q=4, months=0.5, name="claim"),
        dict(base, kind="claim", q=8, months=1e6, name="claim none"),
        dict(allied="M", retaliation="TC", kind="policy", q=8, c=0.0, name="policy"),
    ]
    EVPI = {d["name"]: voi.evpi(d, Y[d["allied"], d["retaliation"], d["q"]]) for d in decs}
    common = {"g": {"factor": "sample.g.factor", "corr": "sample.g.corr"}}
    members = {"west.e": ("g", 0), "west.f": ("g", 1)}
    cond = voi.setup_conditional(P, Y, decs, EVPI, ["g"], common, members)
    return P, Y, decs, EVPI, common, members, cond


def _compute(P, Y, decs, EVPI, common, members, cond, out):
    """The compute stage's fits and the outputs main() writes from them (per parameter, floors, conditional, groups), into out."""
    voi.OUT = out
    out.mkdir(parents=True, exist_ok=True)
    with voi._pool((P, Y, decs)) as ex:
        rows = [r for rs in voi._pmap(ex, voi._param_row, list(P.columns), chunksize=8) for r in rs]
        floors = voi._pmap(ex, voi._floor, range(voi.PERMUTATIONS))
    RC, CC, SC = voi.conditional(P, Y, decs, EVPI, cond)
    R = pd.DataFrame(rows)
    R.to_csv(out / "rows.csv", index=False)
    pd.DataFrame(floors).to_csv(out / "floors.csv", index=False)
    for name, T in (("RC", RC), ("CC", CC), ("SC", SC)):
        T.to_csv(out / f"{name}.csv", index=False)
    score = R.groupby("param").evppi.mean()
    voi.groups(P, Y, decs, EVPI, score, cond, common, members, SC)
    return {f.name: f.read_bytes() for f in sorted(out.iterdir())}


def test_the_shards_cover_every_fit_task_once_and_the_same_way_every_time():
    P, Y, decs, EVPI, common, members, cond = _synthetic()
    tasks = voi.fit_tasks(P, decs, cond, members)
    zero = voi.zero_decisions(decs, Y)
    assert zero == {"claim none"}
    keys = [voi._key(fn, t) for fn, t in tasks]
    assert len(set(keys)) == len(keys)  # a task's name is unique: the merge finds each by it
    for k in (1, 2, 3, 4, 7):
        parts = [voi.shard_tasks(tasks, decs, zero, i, k) for i in range(1, k + 1)]
        flat = [n for p in parts for n in p]
        assert sorted(flat) == list(range(len(tasks)))  # union: every task; no task twice
        assert parts == [voi.shard_tasks(voi.fit_tasks(P, decs, cond, members), decs, zero, i, k) for i in range(1, k + 1)]
        costs = [voi.task_cost(fn, t, decs, zero) for fn, t in tasks]
        loads = [sum(costs[n] for n in p) for p in parts]
        assert max(loads) <= sum(costs) / k + max(costs) + 1e-12  # the greedy bound: no part above its share plus one task
    with pytest.raises(ValueError):
        voi.shard_tasks(tasks, decs, zero, 0, 3)
    # the partition itself, on costs with ties: deterministic, and by position among equal costs
    assert voi.partition([1.0, 3.0, 1.0, 2.0, 1.0], 2) == voi.partition([1.0, 3.0, 1.0, 2.0, 1.0], 2) == [1, 0, 0, 1, 1]


def test_the_outputs_from_the_shards_are_the_bytes_of_the_pool(tmp_path, monkeypatch):
    monkeypatch.setattr(voi, "PERMUTATIONS", 6)
    monkeypatch.setattr(voi, "WORKERS", 2)
    monkeypatch.setattr(voi, "OUT", voi.OUT)
    P, Y, decs, EVPI, common, members, cond = _synthetic()
    pool = _compute(P, Y, decs, EVPI, common, members, cond, tmp_path / "pool")
    k = 3
    for i in range(1, k + 1):
        voi.run_shard(P, Y, decs, cond, members, i, k, tmp_path / "shards")
    expected = voi.fingerprint(P, Y, decs, cond, voi.fit_tasks(P, decs, cond, members))
    monkeypatch.setattr(voi, "_PRE", voi.load_shards(tmp_path / "shards", k, expected))
    merged = _compute(P, Y, decs, EVPI, common, members, cond, tmp_path / "merged")
    assert {"voi_groups.csv", "voi_groups_conditional.csv", "voi_structural.csv", "rows.csv", "RC.csv"} <= set(pool)
    assert merged == pool
    # the merge refuses shards made from other draws or for another split, and an incomplete set
    with pytest.raises(SystemExit):
        voi.load_shards(tmp_path / "shards", k, "another fingerprint")
    pd.to_pickle({**pd.read_pickle(voi.shard_file(tmp_path / "shards", 3, k)), "results": {}}, voi.shard_file(tmp_path / "shards", 3, k))
    with pytest.raises(SystemExit):
        voi.load_shards(tmp_path / "shards", k, expected)
