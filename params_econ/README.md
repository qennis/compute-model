# params_econ/

Parameter tables (CSV) for the restructure's dollar lines that no existing engine computes (SPEC_v1 section 3a). **Generated: do
not edit by hand.** Each row comes from its derivation in `evidence/tables/derivations.csv`; change the derivation, then
`python -m pipeline.derivations.generate --write`.

- `replacement_cost.csv` (block replacement_cost; restructure lane B2, decisions D-RS-B2-01..03): the price path of
  `pipeline/econ/replacement_cost.py`, registered from `evidence/provenance/restructure/b2/harvest_b2.csv` by
  `python -m pipeline.derivations.register_new`.

Neither the model's cores (`model.core.load_params` reads `params/`) nor the retaliation dollar step (`params_retal/`, whose
registry test requires every row there to be read or listed) reads this folder.
