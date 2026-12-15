"""v2 customs pull driver (corpus agent TR, 2026-10-26). One stage at a time, serially:

    nice -n 15 python run_v2.py comtrade [--max-calls N]   # pull_v2: China-reported + KOR/SGP/MYS mirrors (Comtrade)
    nice -n 15 python run_v2.py census                      # US exports to / imports from CN+HK, HS10
    nice -n 15 python run_v2.py estat                       # Japan 9-digit exports to / imports from CN+HK
    nice -n 15 python run_v2.py comext                      # EU27/NL/DE CN8 exports to / imports from CN+HK
    nice -n 15 python run_v2.py coverage                    # docs/corpus/coverage_trade.csv

Clean tables go to trade_data/clean_v2/ (parquet); a per-stage log of calls to clean_v2/log_<stage>.json.
Rerunning a stage reads the raw cache and fetches only what is missing.
"""
from __future__ import annotations

import json
import sys

from common import CLEAN_V2


def _save(name: str, df, log) -> None:
    CLEAN_V2.mkdir(exist_ok=True)
    df.to_parquet(CLEAN_V2 / f"{name}.parquet", index=False)
    (CLEAN_V2 / f"log_{name}.json").write_text(json.dumps(log, indent=0, default=str))
    print(name, len(df), "rows;", df.groupby(["reporter", "flow"]).period.agg(["min", "max"]).to_string())


def main(argv: list[str]) -> None:
    stage = argv[0]
    if stage == "comtrade":
        import pull_v2
        pull_v2.main(["run", *argv[1:]])
    elif stage == "census":
        import census
        log: list = []
        _save("census_us_v2", census.pull_v2(log), log)
    elif stage == "estat":
        import estat
        log = []
        _save("estat_japan_v2", estat.pull_v2(log), log)
    elif stage == "comext":
        import comext
        log = []
        _save("comext_v2", comext.pull_v2(log), log)
    elif stage == "coverage":
        import coverage_v2
        coverage_v2.main()
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
