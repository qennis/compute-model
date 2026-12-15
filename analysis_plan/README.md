# analysis_plan/

The rigour records: what was decided before results, and every change since.

| File | What |
|---|---|
| `analysis_plan.yaml` | the pre-registered claims, definitions and robustness rule; frozen by hash (`frozen.json`; `make plan` checks it) |
| `deviations.yaml` | every deviation from the plan (D001 ...): date, change, reason, whether results were seen first, the plan's hash after it |
| `decisions.yaml` | the hill-climb decision register (D-HC-01 ...; was `docs/hillclimb/DECISIONS.md`): each entry verbatim; read by `pipeline.validation.elicitation_targets` |
| `prereg/` | pre-registrations of held-out tests (`IMPORT_BACKTEST.md`, `YMTC_Y24.md`), executed as registered |

All append-only. A change to the plan needs a deviation recording its new SHA-256 (`CONVENTIONS.md`).
