# workflow/

The Snakemake pipeline behind `make reproduce`: `Snakefile` (rules, run ids, threads and memory) and `config.yaml` (the reference
run and backtest every new run is compared with, the canonical steps, validation draws).

- The run id is a hash of what the model reads (`model/*.py`, `configs/toy.yaml`, `params/*.csv`,
  `evidence/tables/parameter_grades.csv`, `uv.lock`): the same inputs give the same folder, `runs/<RUN_ID>/`.
- A run folder that already holds files is moved to `build/replaced_runs/` before its run, so `git status runs/` shows any file
  that did not come out the same.
- Usage: `make reproduce [CORES=4 MEM_MB=10000]`; a single target: `uv run snakemake -s workflow/Snakefile <target>`.
