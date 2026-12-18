"""No-retaliation export view for the CTS pack (D-PILZ-MERGE-PACKS-01).

python noretal_twin.py SRC_EXPORT OUT_DIR [--check-only]

The CTS pack's NDAA rows (FY27 NDAA package, Sec. 10323) were read from the +retal_tc combos, so their US / West side carried the
truce collapse while the NDAA article (A15) uses the no-retaliation US. This writes OUT_DIR: a view of SRC_EXPORT (every combo
directory symlinked, never copied or edited) plus one constructed combo:

  match_ndaa10323   = match_ndaa10323+retal_tc with the retaliation removed from the West side:
                      us_* / west_* *_shocked arrays dropped (readers fall back to the unshocked *_baseline line),
                      delay_west_installed and d_west = 0 where defined (NaN pattern kept),
                      relative_installed = delay_china_installed.
                      Every China array is untouched.

The rule is checked first on the FY27 NDAA package, whose real no-retaliation combo ndaa_fy27_final is in the export: applying it
to ndaa_fy27_final+retal_tc must reproduce ndaa_fy27_final bit for bit (same keys, every array equal incl. NaN positions), for
every seed. It stops otherwise. The package itself is not constructed: OUT_DIR/ndaa_fy27_final links to the real combo.
manifest.json is copied with a 'noretal_view' note.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

WEST_LEVER = ("delay_west_installed", "d_west")


def strip_retaliation(z: dict) -> dict:
    """The no-retaliation twin of one seed's arrays (see module docstring)."""
    out = {}
    for k, v in z.items():
        if k.startswith(("us_", "west_")) and k.endswith("_shocked"):
            continue
        out[k] = v
    for k in WEST_LEVER:
        a = z[k]
        out[k] = np.where(np.isnan(a), np.nan, 0.0).astype(a.dtype)
    out["relative_installed"] = z["delay_china_installed"].copy()
    return out


def load(p: Path) -> dict:
    with np.load(p) as f:
        return {k: f[k] for k in f.files}


def check_rule(src: Path, seeds) -> int:
    """Rule applied to ndaa_fy27_final+retal_tc == ndaa_fy27_final, every seed, every key. Returns the number of arrays compared."""
    n = 0
    for s in seeds:
        got = strip_retaliation(load(src / "ndaa_fy27_final+retal_tc" / f"s{s}.npz"))
        ref = load(src / "ndaa_fy27_final" / f"s{s}.npz")
        if set(got) != set(ref):
            sys.exit(f"rule check: key sets differ at seed {s}: {sorted(set(got) ^ set(ref))}")
        for k in ref:
            if got[k].dtype != ref[k].dtype or not np.array_equal(got[k], ref[k], equal_nan=ref[k].dtype.kind == "f"):
                sys.exit(f"rule check FAILED: seed {s} key {k}")
            n += 1
    return n


def main(src: Path, out: Path, check_only=False):
    m = json.loads((src / "manifest.json").read_text())
    seeds = m["seeds"]
    n = check_rule(src, seeds)
    print(f"rule check PASS: strip_retaliation(ndaa_fy27_final+retal_tc) == ndaa_fy27_final, {n} arrays over seeds {seeds}")
    if check_only:
        return
    if out.resolve() == src.resolve():
        sys.exit("refuse: OUT_DIR is the source export")
    out.mkdir(parents=True, exist_ok=True)
    for d in sorted(p for p in src.iterdir() if p.is_dir()):
        link = out / d.name
        if not link.exists():
            link.symlink_to(d.resolve())
    tw = out / "match_ndaa10323"
    tw.mkdir(exist_ok=True)
    for s in seeds:
        z = strip_retaliation(load(src / "match_ndaa10323+retal_tc" / f"s{s}.npz"))
        np.savez(tw / f"s{s}.npz", **z)
    m["noretal_view"] = (
        "D-PILZ-MERGE-PACKS-01: view of " + str(src) + " for the CTS pack. Combo dirs are symlinks to it; match_ndaa10323 is "
        "constructed from match_ndaa10323+retal_tc by validation/pilz/merge_packs/src/noretal_twin.py (West-side *_shocked arrays "
        "dropped so the US / West read their unshocked lines, delay_west_installed = d_west = 0, relative_installed = "
        "delay_china_installed; China arrays untouched). The rule reproduces ndaa_fy27_final from ndaa_fy27_final+retal_tc bit for bit."
    )
    combos = m.get("combos")
    if isinstance(combos, dict):
        combos["match_ndaa10323"] = "Sec. 10323 without retaliation: constructed twin (see noretal_view)"
        combos["ndaa_fy27_final"] = "FY27 NDAA package without retaliation (the export's own combo; US / West unshocked)"
    (out / "manifest.json").write_text(json.dumps(m, indent=1))
    print(f"wrote {out} (symlinks + match_ndaa10323)")


if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    main(Path(a[0]).expanduser(), Path(a[1]).expanduser() if len(a) > 1 else Path("/nonexistent"), "--check-only" in sys.argv)
