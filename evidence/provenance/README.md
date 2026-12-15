# evidence/provenance/

Records that a parameter, the model, a test, an evidence row or the analysis plan cites: block readings, verifier write-ups
(`verify.md`), re-derivation blocks (`hillclimb/rederive/<TAG>/`: proposals, verdicts, applied changes), ingest files, the
Comtrade responses behind evidence rows PWX-* (`writeup/v3/tonight/v2/_scratch/MINI/ct/`). They lived under `docs/` until the
cleanup of 2026-11-16 (D-HC-71, deviation D296).

**The path rule:** a record cited as `docs/<path>` is at `evidence/provenance/<path>`. The citing text is never edited (the
parameter notes are run-hash inputs); `python -m pipeline.audit.path_mapping docs/<path>` prints where a file is now
(`archive/PATH_MAPPING.csv`). `python -m pipeline.derivations.apply_rederive <TAG>` reads and writes `hillclimb/rederive/<TAG>/`.
Append-only: do not edit a record here; add a new one.
