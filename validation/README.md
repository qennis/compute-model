# validation/

Inputs and results of the checks on the model. Most files are written by `make reproduce` (`workflow/Snakefile`).

| Path | What |
|---|---|
| `results/` | backtests (SMIC, four episodes, YMTC years 2-4, imports), history matching, calibration, prior predictive, reconciliation, value of information, variance shares, elicitation targets (Parquet gitignored) |
| `reproduction/` | each pipeline run compared file by file with the reference run (`pipeline.runs.compare`); the CSVs feed the database |
| `replication/` | reduced-draw replications on other platforms (`make replication`) |
| `forecasts.yaml`, `forecasts.frozen.json`, `forecast_ensembles*.csv` | registered forecasts, frozen by hash (`make forecasts`) |
| `census/`, `audit/`, `audit_phase7/`, `evkit/` | the census of load-bearing evidence rows and the evidence audits (verdicts by independent checkers) |
| `elicitation/` | the expert questionnaire (`questionnaire.yaml`) and its answer keys |
| `robustness/spec_classes.csv` | each robustness specification classed live or superseded |
| `perf/` | the performance work's final timing |
