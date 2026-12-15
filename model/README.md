# model/

The MATCH model: a stock-and-flow Monte Carlo of China's and the West's AI compute under US chip export controls and Chinese
retaliation. Entry point: `python -m model.run --config configs/toy.yaml --steps <steps> --run-id <id>` (the pipeline runs the
canonical steps in `workflow/config.yaml`; `make reproduce`).

**Hashed input.** Every `model/*.py` file goes into the run id (`workflow/Snakefile`, `content_id`): any edit, a comment included,
gives a new run folder. Change the model only on purpose, with a FIX or deviation entry (`CONVENTIONS.md`).

| Module | What |
|---|---|
| `run.py` | entry point; the steps (`p6`, `p6robust`, `p6sens`, `p8bheadline`, `p8bcounsel`, `hcdepth`, `hcheld`, chains, backtests) |
| `core.py` | parameter loading (`params/*.csv`), time grid, Weibull cohorts, the headline |
| `china.py`, `west.py` | the China block (tool fleets, part pools, chips, compute) and the West block (power and inputs) |
| `phase2.py`, `scenarios.py`, `reach.py`, `cert.py` | bill texts and retaliation scenarios, servicing reach, certification |
| `batch.py`, `bchina.py`, `bchina_jit.py`, `bwest.py`, `bseries.py`, `sides.py` | the batch engine (many draws at once; numba kernels) |
| `p2out.py` ... `p8bout.py`, `depthslices.py`, `heldslices.py` | the run's output tables and charts by phase |
| `verdicts.py`, `mcerror.py`, `ties.py` | robustness verdicts, Monte Carlo error, threshold ties |

How the model works: `docs/ODD.md`. Tests: `tests/`.
