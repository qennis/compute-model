"""Compare two flags_off_dump.py files: every output array the reference has, max |difference| and exact equality; the drawn rows
both have. Writes CSV rows: label,array,n_values,max_abs_diff,bit_identical.

Usage: python flags_off_compare.py REF.npz NEW.npz LABEL >> OUT.csv"""

import sys

import numpy as np


def main():
    ref, new, label = np.load(sys.argv[1]), np.load(sys.argv[2]), sys.argv[3]
    outs = [k for k in ref.files if not k.startswith("P:")]
    draws = [k for k in ref.files if k.startswith("P:") and k in new.files]
    for k in outs:
        a, b = ref[k], new[k]
        same = a.shape == b.shape and np.array_equal(a, b, equal_nan=True)
        d = float(np.nanmax(np.abs(a - b))) if a.shape == b.shape else float("nan")
        print(f"{label},{k},{a.size},{d:.3g},{same}")
    bad = [k for k in draws if not np.array_equal(ref[k], new[k], equal_nan=True)]
    print(f"{label},drawn rows in both ({len(draws)}),{len(draws)},{len(bad)} differ,{not bad}")


if __name__ == "__main__":
    main()
