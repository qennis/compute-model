"""Lane PX2c (D-RS-PX2C-01 item 3): PX2-D-NW0-3's bracket with the 2022 owner share 0.90 / 0.95 / 1.00 (the 2023-26 band) in place of
0.77 / 0.95 / 1.00 (Table 37's value share). The bracket (research/PX2/derive_fleet.py, route chinese_owned_v05) is linear in each
period's share: N = sum_period to_china[period] x share[period], with 2022's to-China count S[2022] = 21.06 (Table 8 x 20-F, route S).
So only the low moves, by S[2022] x (0.90 - 0.77). Appends routes own_share_v2c / chinese_owned_v2c to research/PX2/fleet_derivation.csv
(earlier rows unchanged; re-runnable). Run from the repository root."""
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
F = ROOT / "research/PX2/fleet_derivation.csv"
d = pd.read_csv(F)
d = d[~d.route.isin(["own_share_v2c", "chinese_owned_v2c"])]
g = lambda per, route: d[(d.period.astype(str) == per) & (d.route == route)].iloc[0]
v05 = g("N_W0", "chinese_owned_v05")
s22 = float(g("2022", "S").value)
o22 = g("2022", "own_share_v05")
assert (float(o22.low), float(o22.value), float(o22.high)) == (0.77, 0.95, 1.0), o22
OWN = {"pre2019": (0.25, 0.40, 0.65), "2019-21": (0.55, 0.70, 0.90), "2022": (0.90, 0.95, 1.00), "2023-26": (0.90, 0.95, 1.00)}
new = dict(period="N_W0", route="chinese_owned_v2c", value=float(v05.value) + s22 * (OWN["2022"][1] - 0.95),
           low=float(v05.low) + s22 * (OWN["2022"][0] - 0.77), high=float(v05.high) + s22 * (OWN["2022"][2] - 1.00))
rows = [new] + [dict(period=p, route="own_share_v2c", value=b, low=a, high=c) for p, (a, b, c) in OWN.items()]
d = pd.concat([d, pd.DataFrame(rows)], ignore_index=True)
d.to_csv(F, index=False, float_format="%.4f")
print(new)
