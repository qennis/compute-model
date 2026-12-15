# draws/

The shared draw index (restructure SPEC_v1 §2). Both cores and both econ modules use one draw index.

- A draw is `draw_id = (seed, i)`: 5 seeds (1-5) × 2,000 draws = 10,000.
- Every module reads its parameter draws from one file, `draw_parameters.parquet`.
- Cells are per-draw quantities. Differences and shares are taken per draw, then summarised.

## The scheme

- **Shared rows.** These are every ranged row of `params/`, drawn once with `model.core.sample` under the config's sampling
  arguments: families, copula groups and tied rows. `core.sample` keys each row's stream by `(seed, crc32(row))`. Draw `(s, i)` is
  position `i` of that stream. So draw `(s, i)` is bit for bit draw `i` of a run made today with `stochastic.seed: s`, at any draw
  count above `i` (tested).
- **Module rows.** These are a module's own table, such as the dollar engine's. Row `r` of module `m` at draw `(s, i)` is position
  `i` of `default_rng([s, crc32(m), crc32(r)])`, mapped through the row's family. Adding a module, a row or draws changes no other
  value (tested).
- **Tied module rows.** `module_options={m: {"tied": {row: anchor}}}` gives a row its anchor's quantile, mapped through its own
  range (comonotonic, as `core.sample`'s `tied`).
- **The dollar step** (`--dollar-step NAME`, or `dollar_step_table()` with `streams: "legacy"`) is drawn exactly as
  `pipeline.retal.draws.draw` draws it today: `core.sample` on its headline table, with the config's ties plus its own. Those ties
  are the `.loo_rbN` twins and the three US telecom optical-module rows. The draws match the step's bit for bit (tested).
- **Variants that change the draws** are run on their own draws, not on this index. Examples: `cut_start_pert` and
  `draws_uniform`.
- **A legacy module** reproducing a frozen number may keep its own generator for that check. One example is the v2 engine, which
  uses `default_rng(seed)` sequentially. The module must still align its i-th draw of seed s with `draw_id (s, i)`, and it logs the
  move to the index as a change.

## Build

```sh
python -m draws.index build/draws/                   # all 5 x 2,000 draws; about 6 s, about 130 MB
python -m draws.index build/draws/ --module west_econ=params_retal     # with a module's own table
```

The file has the columns `seed`, `i`, one column per shared row, and one column per module row (`<module>::<row>`). Its
metadata gives the seeds, the draw count, the modules and their rows, and hashes of the table and the sampling arguments.

## API (import from `draws`)

```python
import draws

draws.draw_ids()  # DataFrame[seed, i], seed-major
draws.build(out, cfg=None, table=None, seeds=draws.SEEDS, n=draws.N_PER_SEED, modules={"west_econ": table})
df = draws.read(path, rows=None, module="west_econ", seeds=None)  # index (seed, i); module rows under bare names
ids, P = draws.batch_values(path, table)  # the cores' batch parameter set (model.batch.values_batch format)
draws.meta(path)
```

`batch_values` refuses a table with a ranged row that the index lacks, rather than leaving it silently at its central value.
`read` and `batch_values` keep the order of `draw_ids()` (or of the `seeds` asked for), so a module's per-draw arrays line up row by row with every other
module's. Tests: `tests/test_draw_index.py`.
