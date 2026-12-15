"""PHASE8_STATUS.md's headline (pipeline.reports.phase8_status; phase 8, 4.3): the all-chips stock beside the frontier-usable one."""

import pandas as pd

from pipeline.reports.phase8_status import ALL_CHIPS, headline


def _grid() -> pd.DataFrame:
    rows = []
    for regime, allied, ret in (("hold", "M", "TC"), ("fold", "M-fold", "TCf")):
        for s, base in (("relative_installed", 10.0), (ALL_CHIPS, 13.0), ("relative_used_trend", 8.0)):
            for p in ("central", "low", "high"):
                for op in ("defect", "litho"):
                    for q in (8, 16, 28):
                        rows.append(
                            dict(
                                regime=regime,
                                policy="none",
                                allied=allied,
                                retaliation=ret,
                                series=s,
                                p=p,
                                smic_op=op,
                                q_since_cut=q,
                                p05=base - 5,
                                p50=base + q / 8,
                                p95=base + 5,
                            )
                        )
    return pd.DataFrame(rows)


def test_every_installed_table_has_the_all_chips_stock_beside_it():
    text = "\n".join(headline(_grid(), pd.DataFrame(), "run-x"))
    assert "16 q, all chips" in text and "frontier-usable / all chips" in text
    row = next(x for x in text.splitlines() if x.startswith("| hold | none |") and "/" in x)
    assert "12.0 / 15.0" in row  # p central at 16 quarters: frontier-usable 10 + 2, all chips 13 + 2


def test_without_the_series_the_status_says_so():
    H = _grid()
    text = "\n".join(headline(H[H.series != ALL_CHIPS], pd.DataFrame(), "run-x"))
    assert "is not in this run's outputs" in text
