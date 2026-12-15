# runs/

Single-model run folders (`p6-<hash>`, `smic6-<hash>`): config, parameter table, output tables and charts of one run of
`python -m model.run`. Release 1.0.0 ships none: the article's numbers come from the results grid (`grid/`, run
`grid-20261209-bb59b233`, re-built as `grid-20261214-54dd2256`) and the figure lanes' runs (`validation/restructure/artfig2/data/final/`),
and only runs made after this release will be added here. `evidence/tables/runs.csv` and `run_roles.csv` keep the register of the
earlier runs; tests that read an earlier run's folder skip, and say so.
