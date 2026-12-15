"""Migration gate: every migrated policy entry reproduces, at the same draws, the numbers its configs/toy.yaml text gives.

  old  the pre-restructure path: configs/toy.yaml's scenario block (phase6 or phase2, by name; variants by name) -> the batch core
       (model.bseries.series, what phase2.ensemble runs) on core.sample(table, n, seed): the canonical run's draws (seed 1).
  new  the library path: library/policies/<id>.yaml -> library.to_model_inputs -> the same core, on the shared draw index
       (draws.batch_values: draw (s, i) = draw i of a run at seed s).
  compare  every delay series (China, West, relative; installed, in use trend, in use flat) at every quarter since the cut, per draw:
       bit for bit (np.array_equal, NaN equal to NaN). Writes validation/restructure/a1/REPRO_A1.csv.

Each path runs in its own process (bchina's P-keyed memo never crosses them). Usage:
  python -m pipeline.restructure.a1_repro old  --out <dir> [--seed 1 --n 1000]
  python -m pipeline.restructure.a1_repro new  --out <dir> --index <draw_parameters.parquet> [--seed 1 --n 1000]
  python -m pipeline.restructure.a1_repro compare --out <dir>
  new policies (no config text): new --ids <id,...> --tag newpol --no-tc (arrays for the grid, pipeline.restructure.a1_grid)
"""

from __future__ import annotations

import argparse
import time
from pathlib import Path

import numpy as np
import pandas as pd

from pipeline.restructure import policy_run as pr

# library id -> (config block, scenario name, config variant applied to the whole config or None)
OLD = {
    "match_s4281": ("phase6", "M", None),
    "match_s4281_adopt": ("phase6", "S4281", None),
    "match_s4281_chips": ("phase6", "M+chips", None),
    "match_s4281_jpresist": ("phase6", "M+JPresist", None),
    "match_conc_impl": ("phase6", "M+conc-impl", None),
    "match_conc_chips": ("phase6", "M+conc-chips", None),
    "match_fold": ("phase6", "M-fold", None),
    "match_fold_allies": ("phase6", "M-fold-allies", None),
    "match_fold_p4": ("phase6", "M-fold-p4", None),
    "match_fold_nlsolo": ("phase6", "M-fold-NLsolo", None),
    "match_nlsolo": ("phase6", "M-NLsolo", None),
    "match_jpsolo": ("phase6", "M-JPsolo", None),
    "match_nlsolo_reimp": ("phase6", "M-NLsolo-reimp", None),
    "match_jpsolo_reimp": ("phase6", "M-JPsolo-reimp", None),
    "match_exec_ignore": ("phase6", "M-execignore", None),
    "match_exec_late": ("phase6", "M-execlate", None),
    "match_exec_partial": ("phase6", "M-execpartial", None),
    "match_ndaa6040": ("phase6", "M", "vehicle_sa6691"),
    "match_ndaa6040_text_measures": ("phase6", "M", "ndaa_text_measures"),
    "match_ndaa6040_all_measures": ("phase6", "M", "ndaa_all_measures"),
    "match_rasa": ("phase6", "M", "rasa_bill"),
    "match_measures_all": ("phase6", "M", "measures_all"),
    "text_s4281": ("phase2", "S4281", None),
    "text_s4281_svc": ("phase2", "S4281-svc", None),
    "text_sa6691": ("phase2", "SA6691", None),
    "text_housesub": ("phase2", "HouseSub", None),
    "text_hr8170": ("phase2", "HR8170", None),
    "text_housesub_lapse": ("phase2", "HouseSub-lapse", None),
    "text_hr8170_lapse": ("phase2", "HR8170-lapse", None),
    "text_s4281_chips": ("phase2", "S4281+chips", None),
    "text_s4281_jpresist": ("phase2", "S4281+JPresist", None),
    "text_jpresist_alone": ("phase2", "JPresist-alone", None),
    "text_s4281_conc_impl": ("phase2", "S4281+conc-impl", None),
    "text_s4281_conc_chips": ("phase2", "S4281+conc-chips", None),
    "text_s4281_concession": ("phase2", "S4281+concession", None),
}
BLOCK = 250
FIXTURES = pr.ROOT / "tests" / "fixtures" / "library"
TC = "retal_tc"  # the fixture of phase6.retaliation['TC'] (the library entry is defined elsewhere): tests a text's sunset handoff


def setup():
    """The lead config with the high cut, its params table and the quarter grid."""
    from model.core import apply_overrides, load_params, make_grid

    cfg = pr.lead_cfg()
    table = apply_overrides(load_params(pr.ROOT / cfg["params_dir"]), cfg.get("overrides"))
    pr.set_cut_high(table)
    return cfg, table, make_grid(cfg["horizon"])


def old_jobs(cfg):
    """[(engine cfg, [(scenario name, 'R0')], {pair: library id})] grouped by (block, variant)."""
    from model.scenarios import variant_cfg

    groups: dict = {}
    for i, (blk, name, var) in OLD.items():
        groups.setdefault((blk, var), []).append((name, i))
    out = []
    for (blk, var), items in groups.items():
        block = cfg[blk]
        if "TC" not in block["retaliation"]:  # phase2 has no truce collapse: phase6's text, as the fixture copies it
            block = dict(block, retaliation={**block["retaliation"], "TC": cfg["phase6"]["retaliation"]["TC"]})
        c = variant_cfg(dict(cfg, phase2=block), var or "default")
        pairs = [(n, r) for n, _ in items for r in (pr.R0, "TC")]
        out.append((c, pairs, {(n, r): i + ("" if r == pr.R0 else f"+{TC}") for n, i in items for r in (pr.R0, "TC")}))
    return out


def new_jobs(cfg, ids, with_tc=True):
    """The jobs that run the library's entries (with the TC fixture when asked)."""
    from library import default_context, load_library, to_model_inputs

    lib = pr.library()
    retal = {TC: to_model_inputs(load_library(FIXTURES, default_context()).get(TC)).c_Z} if with_tc else {}
    return [(c, pairs, {pq: pq[0] + ("" if pq[1] == pr.R0 else f"+{pq[1]}") for pq in pairs}) for c, pairs in pr.jobs_for(lib, ids, cfg, retal)]


def run(jobs, P, grid, n):
    """China months for every job, block by block over the draws."""
    res: dict = {}
    for a in range(0, n, BLOCK):
        Pb = pr.block(P, a, min(n, a + BLOCK))
        for c, pairs, ids in jobs:
            t = time.time()
            out = pr.months(Pb, c, grid, pairs)
            for pair, ser in out.items():
                for s, x in ser.items():
                    res.setdefault(f"{ids[pair]}|{s}", []).append(x)
            print(f"  draws {a}+{Pb['_N']}: {len(pairs)} texts in {time.time() - t:.1f} s", flush=True)
            del out
    return {k: np.concatenate(v) for k, v in res.items()}


def main(argv=None):
    """Run the old or new path, or compare their arrays."""
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["old", "new", "compare"])
    ap.add_argument("--out", required=True)
    ap.add_argument("--index")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--n", type=int, default=1000)
    ap.add_argument("--ids", default="")
    ap.add_argument("--tag", default="", help="file prefix in place of the mode (new policies' arrays: newpol)")
    ap.add_argument("--no-tc", action="store_true", help="R0 only (entries with no config text to pair)")
    a = ap.parse_args(argv)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    if a.mode == "compare":
        return compare(out)
    cfg, table, grid = setup()
    if a.mode == "old":
        from model.batch import values_batch
        from model.core import sample, sampling_args

        params, X = sample(table, a.n, a.seed, *sampling_args(cfg))
        P = values_batch(table, params, X)
        jobs = old_jobs(cfg)
    else:
        import draws

        _, P = draws.batch_values(a.index, table, module=pr.MODULE, seeds=[a.seed])
        P = pr.block(P, 0, a.n)
        ids = [x for x in a.ids.split(",") if x] or list(OLD)
        jobs = new_jobs(cfg, ids, with_tc=not a.no_tc)
    t = time.time()
    res = run(jobs, P, grid, a.n)
    np.savez(out / f"{a.tag or a.mode}_s{a.seed}_n{a.n}.npz", **res)
    print(f"{a.mode}: {len(res)} series in {time.time() - t:.0f} s -> {out}")


def compare(out: Path):
    """Compare the old and new arrays key by key and write the differences."""
    rows = []
    for fo in sorted(out.glob("old_s*_n*.npz")):
        fn = out / fo.name.replace("old_", "new_")
        o, n = np.load(fo), np.load(fn)
        for k in o.files:
            combo, s = k.split("|")
            i, _, r = combo.partition("+")
            x, y = o[k], n[k]
            same = x.shape == y.shape and np.array_equal(x, y, equal_nan=True)
            d = np.nanmax(np.abs(x - y)) if x.shape == y.shape else np.inf
            blk, name, var = OLD[i]
            rows.append(
                dict(
                    entry=i,
                    paired=r or pr.R0,
                    config=f"{blk}.allied[{name}]" + (f" + variants.{var}" if var else ""),
                    series=s,
                    draws=x.shape[0],
                    quarters=x.shape[1],
                    bit_for_bit=same,
                    max_abs_diff=float(d),
                    p50_q16=float(np.median(y[:, 16])),
                    sample=fo.stem.replace("old_", ""),
                )
            )
    df = pd.DataFrame(rows)
    df.to_csv(out / "REPRO_A1.csv", index=False)
    print(df.groupby("entry").bit_for_bit.all().value_counts().to_dict(), "entries bit for bit;", int((~df.bit_for_bit).sum()), "series differ")
    return df


if __name__ == "__main__":
    main()
