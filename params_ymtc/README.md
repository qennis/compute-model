# params_ymtc/

Parameter tables (CSV) the model reads for the YMTC episode replay, beside `params/`. **Generated: do not edit by hand.** Each row comes from its
derivation in `evidence/tables/derivations.csv`: change the derivation, then `python -m pipeline.derivations.generate --write`;
`make params` (part of `make check`) checks they regenerate byte for byte.

The CSVs are inputs of the episode replays (`workflow/Snakefile`, REPLAY_INPUTS): a change reruns them. Their notes cite records by the paths those records had
when written; `python -m pipeline.audit.path_mapping <path>` gives where a cited file is now.
