"""The log-share cell attribution (dollar.Opts.cells, pipeline.retal.decomp) on synthetic rows: cells add up to the industry's
year-1 loss, the split is symmetric, and the option leaves every output unchanged."""

from dataclasses import replace

import numpy as np
import pytest

from pipeline.retal import dollar, params
from pipeline.retal.draws import central
from tests.test_retal_invariants import HAND, _spec, _table

TWO = dict(
    HAND,
    **{
        "rc.share.germanium.us": 0.5,
        "rc.stock.germanium.us": 4.0,
        "rc.reroute.germanium.us": 0.0,
        "rc.clock.reroute_q.germanium": 1.0,
        "rc.clock.sub_full_q.germanium": 1000.0,
        "rc.clock.sub_delay.germanium": 0.5,
        "rc.k.germanium": 0.5,
        "rc.enduse.germanium.us.io_334413": 1.0,
    },
)


def test_cells_add_up_and_split_symmetrically():
    sp = _spec(params.spec(), ["gallium", "germanium"])
    P = central(_table(TWO))
    res = dollar.run("H", P, sp, dollar.Opts(cells=True, weeks=52))
    a = res.cells[("US", "gallium", "334413")][0]
    b = res.cells[("US", "germanium", "334413")][0]
    go = res.industry[("US", "BEA2017_detail", "334413", "go")][0][len(res.years)] / 1.5 * 1000  # year-1 lost GO, table currency
    assert a + b == pytest.approx(go, rel=1e-5) and a == pytest.approx(b, rel=1e-6)
    # each loses 0.25 a week from week 8: f = 1 - 0.75^2 = 0.4375 of 1,000 a week for 44 weeks, split equally
    assert a + b == pytest.approx(44 * 437.5, rel=1e-5)
    assert res.cell_info[("US", "gallium", "334413")]["use_share"] == pytest.approx(1.0)


def test_cells_option_leaves_outputs_unchanged():
    sp = _spec(params.spec(), ["gallium", "germanium"])
    P = central(_table(TWO))
    a, b = dollar.run("H", P, sp), dollar.run("H", P, sp, dollar.Opts(cells=True))
    assert a.industry.keys() == b.industry.keys() and all(np.array_equal(a.industry[k], b.industry[k]) for k in a.industry)
    assert not a.cells and b.cells
    _ = replace


def test_anchor_summary_names_the_gaps():
    import pandas as pd

    from pipeline.retal import decomp

    a = pd.DataFrame(
        [
            dict(
                input="magnet",
                country="US",
                loss_va_bn_y1=40.0,
                imports_all_bn=0.4,
                china_import_share=0.9,
                china_imports_bn=0.36,
                loss_to_china_imports=40 / 0.36,
                hs6="850511",
            ),
            dict(
                input="mlcc",
                country="US",
                loss_va_bn_y1=60.0,
                imports_all_bn=0.0,
                china_import_share=0.165,
                china_imports_bn=0.0,
                loss_to_china_imports=float("nan"),
                hs6="853224",
            ),
            dict(
                input="optics_module",
                country="KR",
                loss_va_bn_y1=100.0,
                imports_all_bn=float("nan"),
                china_import_share=float("nan"),
                china_imports_bn=float("nan"),
                loss_to_china_imports=float("nan"),
                hs6="",
            ),
        ]
    )
    s = decomp.anchor_summary(a, "TAI", "v1", "registered")
    assert s["loss_covered_bn"] == 40.0 and s["china_imports_covered_bn"] == pytest.approx(0.36)
    assert s["multiple"] == pytest.approx(40 / 0.36) and s["covered_share_of_loss"] == pytest.approx(0.2)
    assert s["uncovered_inputs"] == "mlcc;optics_module" and s["zero_import_rows"] == "mlcc.US"
