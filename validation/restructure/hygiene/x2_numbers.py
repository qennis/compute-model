"""D-RS-HYG-01 item 3 (X2, report only): west_core.cn_sales.2026's high under the alternatives for the 910C's and the 950DT's
H100e a unit. Reads Epoch's timelines CSV (capture C-efd7a5221d1a2772, PX1B-P-042-g1's) and chip-types CSV (S-b2d3844e16, Q4-4-001's)
from paths given on the command line; prints the cases. No file of the model is read or written.
Usage: python validation/restructure/hygiene/x2_numbers.py TIMELINES.csv CHIP_TYPES.csv
"""

import sys

import pandas as pd

H100E_PER_B300E = 2.52653  # PX1B's factor (make_claims_px1b.py)
K = 1.35  # CTS's other-designers factor (D1E-CTS-025)
CENTRAL = 450_000  # west_core.cn_sales.2026 low = central (USC1-CTS-014-g1)
UNITS = {"950PR": 750_000, "910C": 430_000, "950DT": 320_000}  # Epoch's 2026 median by chip (RHBM2-013 / RVOL-009)

t = pd.read_csv(sys.argv[1])
ct = pd.read_csv(sys.argv[2]).set_index("Name")
hua = t[(t["Chip manufacturer"] == "Huawei")]
camb = t[(t["Chip manufacturer"] == "Cambricon") & t["Start date"].str.startswith("2026")]
ratio = {}
for y in ("2024", "2025", "2026"):
    r = hua[hua["Start date"].str.startswith(y) & hua["Name"].str.contains("910C")]
    ratio[y] = r["Compute estimate in H100e (median)"].sum() / r["Number of Units"].sum()
spec910c = float(ct.loc["Ascend 910C", "H100e"])
spec950pr = float(ct.loc["Ascend 950PR", "H100e"])
print(f"910C H100e a unit: chip_types {spec910c:.4f}; timelines 2024 {ratio['2024']:.4f}, 2025 {ratio['2025']:.4f}, 2026 {ratio['2026']:.4f}")
print(f"950PR chip_types {spec950pr:.4f}; 950DT in chip_types: {'Ascend 950DT' in ct.index}")
camb_h1 = camb["Compute estimate in H100e (median)"].sum() / H100E_PER_B300E
h1 = hua[hua["Start date"].str.startswith("2026")]
h1_b300e = h1["Compute estimate in H100e (median)"].sum() / H100E_PER_B300E
h1_units = h1["Number of Units"].sum()


def high(h100e_hua: float, cambricon: float) -> tuple[float, float, int]:
    """The B300e equivalents and cn_sales.2026's high for the given H100e figures."""
    e = h100e_hua / H100E_PER_B300E + cambricon
    return h100e_hua / H100E_PER_B300E, e, int(max(CENTRAL, round(e * K, -3)))


def mix(pr=0.505, c=0.76, dt=0.505):
    """H100e a unit for the given mix of 950PR, 910C and 950DT."""
    return UNITS["950PR"] * pr + UNITS["910C"] * c + UNITS["950DT"] * dt


cases = [
    ("A filed (PX1B-P-043): 0.505 / 0.76 / 0.505, Cambricon H1", mix(), camb_h1),
    ("B 910C at the timelines' 2026 ratio", mix(c=ratio["2026"]), camb_h1),
    ("C CSV H1 actual + remaining H2 units at 0.505 (Fable X2)", None, camb_h1),
    ("D 950DT at shipped products' FP8 0.80 PF (Atlas 650E, Q4-4-021)", mix(dt=0.80e15 / 1979e12), camb_h1),
    ("E 950DT at shipped 0.919 PF (Atlas 950 SuperPoD / 850E, Q4-4-022/-023)", mix(dt=0.919e15 / 1979e12), camb_h1),
    ("F B + Cambricon at H1 x 2", mix(c=ratio["2026"]), 2 * camb_h1),
    ("G B + E + Cambricon H1 x 2", mix(c=ratio["2026"], dt=0.919e15 / 1979e12), 2 * camb_h1),
    ("H B + D + Cambricon H1 x 2", mix(c=ratio["2026"], dt=0.80e15 / 1979e12), 2 * camb_h1),
]
for name, h, cb in cases:
    if h is None:
        hb = h1_b300e + (sum(UNITS.values()) - h1_units) * 0.505 / H100E_PER_B300E
        e = hb + cb
        print(
            f"{name}: Huawei {hb:,.0f} B300e (H1 {h1_b300e:,.0f} on {h1_units:,} units), +Cambricon {cb:,.0f} = {e:,.0f}; high {int(max(CENTRAL, round(e * K, -3))):,}"
        )
        continue
    hb, e, hi = high(h, cb)
    print(f"{name}: Huawei {h:,.0f} H100e = {hb:,.0f} B300e, +Cambricon {cb:,.0f} = {e:,.0f}; high {hi:,}")
