"""Superseded by numbers_check_1857.py (model build 1857fdc1), which holds every check this file made (G1-G4, G5, G7, G8, G9a/b).
Running this file runs that one, so cts_pack/numbers_check.csv is always the full set."""

import runpy
import sys
from pathlib import Path

sys.argv = [str(Path(__file__).with_name("numbers_check_1857.py"))] + sys.argv[1:]
runpy.run_path(sys.argv[0], run_name="__main__")
