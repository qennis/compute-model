# params_retal/

Parameter tables (CSV) for the retaliation build's dollar step (`pipeline/retal/`, plan section `retaliation_cost`, deviations
D288-D297), beside `params/`. **Generated: do not edit by hand.** Each row comes from its derivation in
`evidence/tables/derivations.csv`, registered from the audited harvests in `evidence/provenance/hillclimb/rederive/S3/`
(`harvest_rc.csv`, `harvest_prices.csv`, `harvest_s4add.csv`) by `python -m pipeline.derivations.register_new`; change the
derivation, then `python -m pipeline.derivations.generate --write`; `make params` checks they regenerate byte for byte.

The model does not read this folder (`model.core.load_params` reads `params/`), so these rows never enter a model run's draws. Rows
whose note starts "SENSITIVITY ONLY:" are never drawn in a headline. Notes cite records by the paths they had when written;
`python -m pipeline.audit.path_mapping <path>` gives where a cited file is now.
