"""Lane PILZ bandwidth: the per-draw exports of run_bandwidth.py -> validation/pilz/bandwidth/{RESULTS,BANDWIDTH_PATHS,H1_GAP}.csv.
Usage: python validation/pilz/bandwidth/src/summarise.py DIR RUN_LABEL"""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

D, RUN = Path(sys.argv[1]), sys.argv[2]
OUT = Path(__file__).resolve().parents[1]
d = pd.concat([pd.read_parquet(f) for f in sorted(D.glob("draws_s*.parquet"))], ignore_index=True)
meta = json.loads((D / "meta.json").read_text())
N = len(d)
VAR = {"tier": "old", "full": "new"}
rows = []


def q(x):
    x = np.asarray(x, float)
    return dict(zip(("p05", "p50", "p95"), np.percentile(x, [5, 50, 95])))


def add(key, quantity, variant, date, unit, x, note=""):
    rows.append(dict(key=key, quantity=quantity, variant=variant, date=date, unit=unit, **q(x), n_draws=len(x), run_or_sha=RUN, note=note))


M = "months behind China's no-new-controls path"
for y in ("2028", "2030"):
    for met, qty, nt in (("C", "delay, installed compute (H100e; the article's delay_ndaa key)", "lag of C (installed compute), bseries.lag, as artfig2 a2_a4_a7"),
                         ("TBs", "delay, installed memory bandwidth (TB/s)", "lag of China's installed TB/s (pipeline.levels.bandwidth, owned + rented abroad)"),
                         ("NZ", "delay, installed chip stock (H100e, N_Z)", "lag of the counted stock N_Z (levels basis)")):
        k = f"delay_ndaa_{'tbs_' if met == 'TBs' else 'nz_' if met == 'NZ' else ''}{y}"
        for f, v in VAR.items():
            add(k, qty, v, f"end-{y}Q4", M, d[f"delay_{met}_{f}_{y}"], nt + "; ndaa_fy27_final, static China")
        add(k, qty, "diff", f"end-{y}Q4", "months (new - old, paired per draw)", d[f"delay_{met}_full_{y}"] - d[f"delay_{met}_tier_{y}"], "paired per draw")
for lev, lab in (("base", "no new controls"), ("ndaa", "NDAA package")):
    for y in ("2026", "2027", "2028", "2029", "2030"):
        for m_, u in (("h100e", "M H100e"), ("tbs", "M TB/s")):
            k = f"cn_installed_{m_}_{lev}_{y}"
            for f, v in VAR.items():
                add(k, f"China installed {m_} ({lab})", v, f"end-{y}", u, d[f"cn_{m_}_{lev}_{f}_{y}"], "owned (FU) + rented abroad; end-2026 = the run's t=0 level")
            add(k, f"China installed {m_} ({lab})", "diff", f"end-{y}", u, d[f"cn_{m_}_{lev}_full_{y}"] - d[f"cn_{m_}_{lev}_tier_{y}"], "paired per draw")
for reg in ("us", "west"):
    for y in ("2026", "2027", "2028", "2029", "2030"):
        for m_, u in (("h100e", "M H100e"), ("tbs", "M TB/s")):
            add(f"{reg}_installed_{m_}_{y}", f"{reg.upper()} installed {m_} (West core, no new controls; same old and new)", "both", f"end-{y}", u, d[f"{reg}_{m_}_{y}"], "the West core's installed chips (supply path)")
        for f, v in VAR.items():
            for m_ in ("h100e", "tbs"):
                add(f"ratio_{reg}_cn_{m_}_{y}", f"{reg.upper()} / China installed {m_} (no new controls)", v, f"end-{y}", "ratio (per draw)", d[f"{reg}_{m_}_{y}"] / d[f"cn_{m_}_base_{f}_{y}"])
for y in ("2026", "2030"):
    for f, v in VAR.items():
        add(f"cn_tbs_per_h100e_{y}", "China installed TB/s per H100e (no new controls)", v, f"end-{y}", "TB/s per H100e", d[f"cn_tbs_base_{f}_{y}"] / d[f"cn_h100e_base_{f}_{y}"])
    add(f"us_tbs_per_h100e_{y}", "US installed TB/s per H100e", "both", f"end-{y}", "TB/s per H100e", d[f"us_tbs_{y}"] / d[f"us_h100e_{y}"])
for y in ("2027", "2030"):
    for f, v in VAR.items():
        add(f"cn_made_{y}", f"China domestic AI-chip output during {y} (every chip, no new controls)", v, y, "M H100e", d[f"cn_made_{f}_{y}"])
        add(f"cn_nonhbm_share_{y}", f"non-HBM share of domestic chips made in {y} (physical, bandwidth basis)", v, y, "share", d[f"cn_nonhbm_share_{f}_{y}"])
        add(f"cn_hbmshort_share_{y}", f"HBM-short (fitted) share of domestic chip output in {y}", v, y, "share", d[f"cn_hbmshort_share_{f}_{y}"])
if "rate0_full" in d:
    rr = d["rate0_full"] / d["rate0_tier"]
    add("rate0_ratio_full_tier", "t=0 domestic output in model units (rate0), new / old (paired)", "diff", "2027Q1", "ratio", rr,
        note=(f"mean {rr.mean():.3f}. Under full the non-HBM (fitted) chips at t=0 count whole, so rate0 rises while the end-2026 stock and "
              "2027Q1 output stay fixed in M H100e (conv.output_mh100e_q, whose evidence (Epoch, Q4-1-006 / CONVOUT-EPR-001) counts the "
              "950PR at full compute); each later model unit is then worth fewer M H100e, which is why China's 2030 H100e and TB/s fall "
              "slightly under the new rule (D-PILZ-BANDWIDTH-04a)"))
pd.DataFrame(rows).to_csv(OUT / "RESULTS.csv", index=False)

# paths: China (old / new, baseline and NDAA) and US / West, by year end, both metrics
P = [r for r in rows if r["key"].startswith(("cn_installed_", "us_installed_", "west_installed_")) and r["variant"] != "diff"]
pd.DataFrame(P).to_csv(OUT / "BANDWIDTH_PATHS.csv", index=False)

# H1: CTS counts chips without HBM as full compute. The CTS figures are read from the captured evidence rows for CTS Table G4's
# "A and B. Chips from Chinese fabs, no new controls (B300e sold)" line (PBW-C-001 2027, PBW-C-004 2030; capture C-0cb1973876a911b4),
# converted at 1 B300e = 5,000 / 1,979 H100e (8-bit dense, PBW-S-018 / PBW-S-012).
_ev = pd.read_csv(Path(__file__).resolve().parents[4] / "evidence/tables/evidence.csv", dtype=str).set_index("evidence_id")
B300E_H100E = 5000 / 1979
CAVEAT = ("; caveat: CTS's 2027 value is TrendForce's Huawei+Cambricon forecast x 1.35 for all Chinese designers (D1E-CTS-025, "
          "PT-CTS-017), so it may include chips made abroad (in 2026 CTS has 31% made abroad)")
cts = {}
for y, eid in (("2027", "PBW-C-001"), ("2030", "PBW-C-004")):
    r = _ev.loc[eid]
    v, lo, hi = (float(r[k]) / 1e6 for k in ("value", "low", "high"))
    cts[y] = (v * B300E_H100E, f"CTS Table G4, chips from Chinese fabs sold in {y}, no new controls: {v:g}M ({lo:g}-{hi:g}M) B300e x "
              f"{B300E_H100E:.5f} H100e/B300e ({eid}; capture C-0cb1973876a911b4)" + (CAVEAT if y == "2027" else ""))
H = []
for y in ("2027", "2030"):
    old, new, nocap, off = (d[f"cn_made_{k}_{y}"] for k in ("tier", "full", "nocap", "hbmcapoff"))
    ref, rn = cts[y]
    for lab, x in (("old (tier)", old), ("new (full, demand limit)", new), ("new without the demand limit", nocap), ("old with the HBM cap off (every logic chip whole)", off)):
        H.append(dict(measure=f"made in China during {y}", variant=lab, unit="M H100e", **q(x), cts_central=ref, gap_to_cts_p50=ref - np.median(x),
                      share_of_old_gap_closed=(np.median(x) - np.median(old)) / (ref - np.median(old)), n_draws=N, run_or_sha=RUN, note=rn))
for y in ("2026", "2027", "2030"):
    old, new, nocap = d[f"cn_h100e_base_tier_{y}"], d[f"cn_h100e_base_full_{y}"], d[f"cn_h100e_base_nocap_{y}"]
    off = d[f"cn_h100e_base_hbmcapoff_{y}"]
    for lab, x in (("old (tier)", old), ("new (full, demand limit)", new), ("new without the demand limit", nocap), ("old with the HBM cap off", off)):
        H.append(dict(measure=f"China installed stock end-{y} (FU, with rented abroad)", variant=lab, unit="M H100e", **q(x), cts_central=np.nan, gap_to_cts_p50=np.nan,
                      share_of_old_gap_closed=np.nan, n_draws=N, run_or_sha=RUN, note="end-2026 is anchored on observed output and stock (conv.N_Z0_quarters x conv.output_mh100e_q) under either rule"))
    H.append(dict(measure=f"China installed stock end-{y}", variant="new - old (paired)", unit="M H100e", **q(new - old), cts_central=np.nan, gap_to_cts_p50=np.nan, share_of_old_gap_closed=np.nan, n_draws=N, run_or_sha=RUN, note=""))
    H.append(dict(measure=f"China installed stock end-{y}", variant="demand limit's bite: new - new without limit (paired)", unit="M H100e", **q(new - nocap), cts_central=np.nan, gap_to_cts_p50=np.nan, share_of_old_gap_closed=np.nan, n_draws=N, run_or_sha=RUN, note=""))
pd.DataFrame(H).to_csv(OUT / "H1_GAP.csv", index=False)
(OUT / "RUN_META.json").write_text(json.dumps(dict(meta, run_label=RUN), indent=1))
print(len(rows), "results rows;", N, "draws")
