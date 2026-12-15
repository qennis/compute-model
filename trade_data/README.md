# trade_data/

The trade-data pull of 2026-10-08 and its analysis: `scripts/` (pull, load, analysis, mirror trade; `scripts/common.py` also
loads `.env` keys for `pipeline.evkit.unblock` and `pipeline.corpus.west_edinet`), `out/` (stockpiling tests, litho imports from
the Netherlands, shares; `out/ledger_updates.csv` is legacy evidence), `REPORT.md`, `HS_MAPPING.md`, `MIRROR.md`, `clean_v2/` (the second pull's cleaned tables).
The raw API responses are in `raw/trade/` (gitignored, hashed in `raw/manifests/trade.csv`); `clean/` is rebuilt from
them by the scripts (gitignored; `pipeline.raw.verify_trade_rebuild` checks the rebuild).
