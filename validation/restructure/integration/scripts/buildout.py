"""Run a module (-m name) or script with the West build-out pinned (D-RS-C2-14: configs/toy.yaml's variant west_core_buildout, the
default before the West core) and west.gate0 at its pre-D-RS-C2-G0 range 0.08|0.13|0.2, so the earlier gates' *_gate0old outputs
can be reproduced on the tree whose default is the West core.
usage: python buildout.py -m <module> args... | python buildout.py <script.py> args..."""

import runpy
import sys

import yaml

from model import core

_lp, _sl = core.load_params, yaml.safe_load


def load_params(d):
    """load_params with west.gate0 pinned at its pre-D-RS-C2-G0 range."""
    t = _lp(d)
    if "west.gate0" in t.index:
        t.loc["west.gate0", ["value_low", "value_central", "value_high"]] = ["0.08", "0.13", "0.2"]
    return t


def safe_load(stream):
    """yaml.safe_load with the west_core_buildout variant laid over configs/toy.yaml's model settings."""
    x = _sl(stream)
    if isinstance(x, dict) and isinstance(x.get("model"), dict) and "variants" in x and "west_core_buildout" in x["variants"]:
        x["model"] = {**x["model"], **x["variants"]["west_core_buildout"]}  # configs/toy.yaml only
    return x


core.load_params = load_params
yaml.safe_load = safe_load
if __name__ == "__main__":
    if sys.argv[1] == "-m":
        mod = sys.argv[2]
        sys.argv = [mod] + sys.argv[3:]
        runpy.run_module(mod, run_name="__main__", alter_sys=True)
    else:
        path = sys.argv[1]
        sys.argv = [path] + sys.argv[2:]
        runpy.run_path(path, run_name="__main__")
