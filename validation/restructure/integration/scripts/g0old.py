"""Run a module (-m name) or script with west.gate0 pinned at its pre-D-RS-C2-G0 range 0.08|0.13|0.2 (attribution only).
usage: python g0old.py -m <module> args... | python g0old.py <script.py> args..."""

import runpy
import sys
from model import core

_lp = core.load_params


def load_params(d):
    """load_params with west.gate0 pinned at its pre-D-RS-C2-G0 range."""
    t = _lp(d)
    if "west.gate0" in t.index:
        t.loc["west.gate0", ["value_low", "value_central", "value_high"]] = ["0.08", "0.13", "0.2"]
    return t


core.load_params = load_params
if __name__ == "__main__":
    if sys.argv[1] == "-m":
        mod = sys.argv[2]
        sys.argv = [mod] + sys.argv[3:]
        runpy.run_module(mod, run_name="__main__", alter_sys=True)
    else:
        path = sys.argv[1]
        sys.argv = [path] + sys.argv[2:]
        runpy.run_path(path, run_name="__main__")
