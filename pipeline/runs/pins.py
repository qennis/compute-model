"""Named old states that tests pin explicitly (D-RS-INT-38).

pre_0a0b: the model state before the rulings 0a and 0b were merged (integration 62ce67a8, parameter-table version 830cb6901174):
  - 0a (fadeswitch, D-RS-FADE-07): model.fade_form continuous, the default before (variant fade_form_continuous);
  - D-RS-COV239-01a: model.realloc_coverage free (the rule before that ruling);
  - 0b (eundo, D-RS-EUNDO-01): west_core.sales.2022-2027 at their values before the undo, as written in 3659a55d^1:params/west_core.csv
    (parameter-table version 3438e74dba1d's rows): value_low, value_central, value_high.
  - D-RS-LAGFIX-06c: model.lag_rule lagfix02, the delay lookup before LAGFIX-06.
  - D-RS-CUTSTART-01: model.cut_start_floor none, the cut-start draw before the statutory floor.
pre_lagfix06 (D-RS-LAGFIX-06c, D-RS-A5COMBO-01): the _cov239c state: model.lag_rule lagfix02 and model.cut_start_floor none, nothing else.
A test that pins this state reproduces its old block bit for bit; the values are checked against the git blob by tests/test_pins.py.
"""
from __future__ import annotations

PRE_0A0B_COMMIT = "3659a55d^1"
PRE_0A0B_VARIANT = "fade_form_continuous"
PRE_0A0B_ROWS = {
    "west_core.sales.2022": ["", "120000", ""],
    "west_core.sales.2023": ["", "502000", ""],
    "west_core.sales.2024": ["", "1.89e+06", ""],
    "west_core.sales.2025": ["", "5.568e+06", ""],
    "west_core.sales.2026": ["", "1.2226e+07", ""],
    "west_core.sales.2027": ["2.13e+07", "2.72e+07", "3.94e+07"],
    "conv.rho_phys": ["0.0005", "0.001", "0.003"],          # D-RS-MDSWEEP-01a widened the high to 0.004 (D-RS-MDSWEEP-01c)
}
PRE_0A0B_EXTRA = {"realloc_coverage": "free",        # D-RS-COV239-01a: model keys the state predates beyond the variant
                  "cut_start_floor": "none",          # D-RS-CUTSTART-01: the cut-start draw before the statutory floor
                  "lag_rule": "lagfix02"}             # D-RS-LAGFIX-06c: and the delay lookup before LAGFIX-06
# pre_lagfix06 (D-RS-LAGFIX-06c, D-RS-A5COMBO-01): the default state just before LAGFIX-06 and the cut-start floor (the _cov239c
# snapshot): the delay lookup before and the draw before, nothing else
PRE_LAGFIX06_EXTRA = {"lag_rule": "lagfix02", "cut_start_floor": "none"}
PINS = ("pre_0a0b", "pre_lagfix06")


def apply_cfg(cfg: dict, pin: str | None) -> dict:
    """The config under the pin (the old flags as a configs/toy.yaml variant)."""
    if not pin:
        return cfg
    _known(pin)
    if pin == "pre_lagfix06":
        return dict(cfg, model=dict(cfg["model"], **PRE_LAGFIX06_EXTRA))
    from model.scenarios import variant_cfg
    c = variant_cfg(cfg, PRE_0A0B_VARIANT)
    # D-RS-COV239-01a: the state predates the ruling on coverage under reallocation (realloc_coverage free, the rule before);
    # a no-op on every key but that one
    return dict(c, model=dict(c["model"], **PRE_0A0B_EXTRA))


def apply_table(table, pin: str | None):
    """The parameter table under the pin (the old rows, every column but the values unchanged)."""
    if not pin:
        return table
    _known(pin)
    if pin == "pre_lagfix06":                          # no row differs
        return table
    t = table.copy()
    for row, vals in PRE_0A0B_ROWS.items():
        assert row in t.index, row
        t.loc[row, ["value_low", "value_central", "value_high"]] = vals
    return t


def _known(pin: str) -> None:
    if pin not in PINS:
        raise ValueError(f"unknown pin {pin!r} (known: {PINS})")
