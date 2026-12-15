"""D-RS-B4A-01: B4w's off-proof (validation/restructure/b4w/offproof.py) under a chosen model.fleet_wear.

B4w's dump runs the grid's configuration (grid.build.setup), whose model.fleet_wear is the default. This wrapper sets
model.fleet_wear in that configuration first (shared | by_group | anchored), then runs B4w's dump or compare unchanged, so that
shared and by_group can each be dumped on the tree before B4a (dce4c50b) and on B4a, and compared leaf by leaf.

    python validation/restructure/b4a/offproof.py --fleet-wear by_group dump OUT.npz [--seed 1] [--n 2000]   # from the tree's root
    python validation/restructure/b4a/offproof.py compare A.npz B.npz CSV
    python validation/restructure/b4a/offproof.py hash A.npz A.csv                  # leaf, dtype, shape, sha256 of the raw bytes
    python validation/restructure/b4a/offproof.py hashcmp A.csv B.csv CSV          # two hash lists, leaf by leaf

hash / hashcmp keep the proof within the disk the machine has (a 2,000-draw dump is about 1.5 GB): a dump is reduced to one SHA-256
per leaf (with its dtype and shape) and deleted; equal hashes are byte-identical leaves, a stricter test than compare's (which
takes NaN equal to NaN whatever its bits).
"""

from __future__ import annotations

import runpy
import sys
from pathlib import Path

ROOT = Path.cwd()
sys.path.insert(0, str(ROOT))


def _hash(npz, csv):
    import hashlib

    import numpy as np
    import pandas as pd

    A = np.load(npz, allow_pickle=True)  # our own dump

    def raw(a):  # an object array (the info columns as text) by its text, not its pointers
        return "\x1f".join(map(str, a.ravel())).encode() if a.dtype == object else np.ascontiguousarray(a).tobytes()

    rows = []
    for k in A.files:
        a = A[k]
        rows.append(dict(leaf=k, dtype=str(a.dtype), shape="x".join(map(str, a.shape)), size=int(a.size), sha256=hashlib.sha256(raw(a)).hexdigest()))
    pd.DataFrame(rows).to_csv(csv, index=False)
    print(f"{len(rows)} leaves hashed -> {csv}")


def _hashcmp(a, b, csv):
    import pandas as pd

    A, B = pd.read_csv(a).set_index("leaf"), pd.read_csv(b).set_index("leaf")
    rows = []
    for k in sorted(set(A.index) | set(B.index)):
        if k not in A.index or k not in B.index:
            rows.append(dict(leaf=k, status="missing in " + ("A" if k not in A.index else "B"), size=0))
            continue
        x, y = A.loc[k], B.loc[k]
        same = (x.dtype, x.shape, x.sha256) == (y.dtype, y.shape, y.sha256)
        rows.append(dict(leaf=k, status="identical" if same else "DIFFERS", size=int(x["size"])))
    d = pd.DataFrame(rows)
    d.to_csv(csv, index=False)
    print(d.status.value_counts().to_string(), f"\nvalues: {int(d['size'].sum()):,}")


def main():
    """Command-line entry point: hash, hashcmp, or B4w's dump / compare under a chosen fleet_wear."""
    argv = sys.argv[1:]
    if argv[:1] == ["hash"]:
        return _hash(*argv[1:])
    if argv[:1] == ["hashcmp"]:
        return _hashcmp(*argv[1:])
    fw = None
    if argv[:1] == ["--fleet-wear"]:
        fw, argv = argv[1], argv[2:]
    if fw is not None:
        from grid import build as gb

        orig = gb.setup

        def setup(*a, **k):
            cfg0, table, grid, lib = orig(*a, **k)
            return dict(cfg0, model=dict(cfg0["model"], fleet_wear=fw)), table, grid, lib

        gb.setup = setup
    sys.argv = [str(ROOT / "validation/restructure/b4w/offproof.py")] + argv
    runpy.run_path(sys.argv[0], run_name="__main__")


if __name__ == "__main__":
    main()
