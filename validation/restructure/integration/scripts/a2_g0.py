"""Run tests/check_a2_months_repro.py with west.gate0 pinned at its pre-D-RS-C2-G0 range (0.08|0.13|0.2): attribution only."""

import runpy
import sys
from model import core

_lp = core.load_params


def load_params(d):
    """load_params with west.gate0 pinned at its pre-D-RS-C2-G0 range."""
    t = _lp(d)
    if "west.gate0" in t.index:
        t.loc["west.gate0", ["value_low", "value_central", "value_high"]] = ["0.08", "0.13", "0.2"]
    if "W2R" in __import__("os").environ.get("PIN", ""):
        import importlib.util

        spec = importlib.util.spec_from_file_location("twr", "tests/test_west_retal.py")
        m = importlib.util.module_from_spec(spec)
        src = open("tests/test_west_retal.py").read()
        i = src.index("W2R_BEFORE = {")
        j = src.index("}", src.index('"west.wf6.reroute"', i)) + 1
        W = eval(src[i + len("W2R_BEFORE = ") : j])
        for r, v in W.items():
            if r in t.index:
                t.loc[r, ["value_low", "value_central", "value_high"]] = list(v)
    return t


core.load_params = load_params
if __name__ == "__main__":
    sys.argv = ["tests/check_a2_months_repro.py"] + sys.argv[1:]
    runpy.run_path("tests/check_a2_months_repro.py", run_name="__main__")
