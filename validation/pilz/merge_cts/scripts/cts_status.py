"""WORK/CTS_STATUS.csv for build_comparison.py (INDEPENDENCE.csv): the build's CTS-dependency status per parameter,
grid.cts_dep.load_status() of the tree the grid was built from, columns param, status, sets, kind (the 9 Dec file's columns).

usage (from the tree root): python <repo>/validation/pilz/merge_cts/scripts/cts_status.py WORK/CTS_STATUS.csv"""

import sys

if len(sys.argv) != 2 or sys.argv[1] in ("-h", "--help"):
    print(__doc__)
    sys.exit(0 if sys.argv[1:] in (["-h"], ["--help"]) else 2)
sys.path.insert(0, ".")
from grid import cts_dep  # noqa: E402

out, _ = cts_dep.load_status()
out[["param", "status", "sets", "kind"]].fillna("").to_csv(sys.argv[1], index=False)
print(len(out), "params ->", sys.argv[1])
