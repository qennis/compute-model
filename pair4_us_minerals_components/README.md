# pair4_us_minerals_components/

One of the four adversarial research pairs of 2026-10-08 (protocol in `_shared/`): an advocate and a skeptic each kept a ledger
(`ledger_advocate.csv`, `ledger_skeptic.csv`), debated (`debate/`), and settled a combined ledger (`ledger_combined.csv`) and
a memo. **Read-only legacy evidence:** the ledgers were migrated into `evidence/tables/evidence.csv` (`tests/test_evidence.py`
checks every row is stored verbatim; `pipeline.evidence.migrate_legacy`).
