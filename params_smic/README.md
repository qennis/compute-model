# params_smic/

Parameter tables (CSV) the model reads for the SMIC backtest, beside `params/`. **Generated: do not edit by hand.** Each row comes from its
derivation in `evidence/tables/derivations.csv`: change the derivation, then `python -m pipeline.derivations.generate --write`;
`make params` (part of `make check`) checks they regenerate byte for byte.

The CSVs are SMIC-backtest-id inputs: a change, notes included, gives a new backtest id. Their notes cite records by the paths those records had
when written; `python -m pipeline.audit.path_mapping <path>` gives where a cited file is now.
