"""Lane C2 (restructure): the harvest of the West core's new parameter rows (params_west_core/west_core.csv), for
pipeline.derivations.register_new. Every number is an evidence row's, or arithmetic on evidence rows written in `computed` args, or a
judgement with its reason. Run: python evidence/provenance/restructure/c2/make_harvest.py (writes harvest.csv beside it)."""
import csv
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
FILE, BLOCK = "params_west_core/west_core.csv", "west_core"
TAG = " [lane C2, restructure 2026-12-04, D-RS-C2-02]"
g = lambda x: f"{x:g}"   # noqa: E731
rows = []


def add(pid, unit, note, method, function, ids, args, reason, placeholder="n"):
    rows.append(dict(param_id=pid, file=FILE, block=BLOCK, unit=unit, placeholder=placeholder, ledger_id="", note=note + TAG,
                     source="direct", method=method, function=function, evidence_ids=";".join(ids), args=json.dumps(args),
                     reason=reason))


def computed(pid, unit, note, ids, inputs, formula, reason):
    names = {k: float(v[1]) for k, v in inputs.items()}
    vals = [eval(formula[k], {}, dict(names)) if formula.get(k, "") != "" else None for k in ("low", "central", "high")]  # noqa: S307 (own literals)
    s = ["" if v is None else g(v) for v in vals]
    add(pid, unit, note, "transformation", "computed", ids,
        dict(inputs=inputs, formula=formula, value_low=s[0], value_central=s[1], value_high=s[2]), reason)


# --- shipments: CTS Table A38 (TrendForce-based worldwide sales by US designers, B300e a year; point values) ----------------------
computed("west_core.sales.2022", "B300e per year", "US-designed AI accelerator sales, world, 2022 (only 2022Q4 enters: CTS counts chips sold since 2022Q4).",
         ["USC1-CTS-011"], {"s": ["USC1-CTS-011", 250000]}, {"central": "s"},
         "CTS Table A38, row 2022 (250,000 B300e by US designers), as quoted in USC1-CTS-011. Point (TrendForce-based); its error is west_core.sales_scale.")
for y, eid in ((2023, "USC1-CTS-011"), (2024, "USC1-CTS-012"), (2025, "USC1-CTS-013"), (2026, "USC1-CTS-014"), (2027, "USC1-CTS-015")):
    add(f"west_core.sales.{y}", "B300e per year",
        f"US-designed AI accelerator sales, world, {y}" + (" (TrendForce's Oct 2026 forecast under current controls)" if y >= 2026 else "") + ".",
        "transformation", "adopt_claim", [eid], {},
        f"CTS Table A38 (TrendForce-based), {y}: adopted as stated (point; grade B). The yearly error is west_core.sales_scale, common to all years.")
for y, eid, x in ((2022, "USC1-CTS-011", 11000), (2023, "USC1-CTS-011", 15000), (2024, "USC1-CTS-012", 68000), (2025, "USC1-CTS-013", 220000),
                  (2026, "USC1-CTS-014", 450000), (2027, "USC1-CTS-015", 1100000)):
    computed(f"west_core.cn_sales.{y}", "B300e per year", f"AI accelerator sales by Chinese designers, world, {y}: only in the base the end-location shares are read on.",
             [eid], {"s": [eid, x]}, {"central": "s"},
             f"CTS Table A38, row {y}, Chinese designers ({x:,} B300e), as quoted in {eid}. CTS's US share (75%) is of WORLD installed compute, "
             "which holds Chinese-designed chips too (installed in China), so the share is read on US- plus Chinese-designed installs. Not cut by the chain gates.")
computed("west_core.sales_scale", "multiplier", "Common scale on every year's sales (TrendForce's yearly totals' error). Midpoint central: drawn uniform.",
         ["USC1-CTS-020"], {"band": ["USC1-CTS-020", 0.25], "p": ["USC1-CTS-020", 0.8]},
         {"low": "1 - band / p", "central": "1", "high": "1 + band / p"},
         "CTS puts an 80% band of +-25% on TrendForce's yearly totals (USC1-CTS-020). A uniform draw over 1 +- 0.25 / 0.8 puts 80% of draws within +-25%. One scale for all years (the same source and method each year), so the stock's spread is not averaged away.")
add("west_core.ship_growth_yr", "share per year", "Growth of US-designed AI accelerator shipments (B300e) a year from 2028 (after TrendForce's 2027 forecast). Grade D.",
    "judgement", "judgement", ["USC1-SUPPLY-005", "USC1-ACCEL-037", "USC1-CTS-015"],
    {"value_low": "0", "value_central": "0.4", "value_high": "1"},
    "No forecast past 2027 in the sweep. Goldman's CoWoS wafers 2.73M (2027) to 3.48M (2028), +27% (USC1-SUPPLY-005), with compute per CoWoS wafer rising (CTS sales / Goldman wafers: 13.3 B300e in 2026, 17.2 in 2027, +29%) gives about +65%; Epoch's H100e added grew 2.5x a year to 2026 (USC1-ACCEL-037). Central 0.4 below both (capex and power walls after 2027); low 0 (a plateau), high 1 (a doubling a year). Grade D: a judgement past the evidence.")

# --- install lag, end-location shares -------------------------------------------------------------------------------------------
add("west_core.install_lag_q", "quarters", "Quarters from sale to installed (fractional: split over the two quarters around it).",
    "judgement", "judgement", ["USC1-CTS-019", "USC1-ACCEL-037"], {"value_low": "0.5", "value_central": "1", "value_high": "2"},
    "CTS counts 65% of a year's sales at its end, 'a lag of one quarter from sale to operation'; Epoch's Jan-Sep shares 59%, 62%, 68% in 2023-25 (USC1-CTS-019). At 2.5x a year (USC1-ACCEL-037) a one-quarter lag puts 65.9% of a year's sales in by its end. Range 0.5-2 quarters widened by judgement (fast cloud installs; sites waiting for power).")
computed("west_core.us_share", "share", "US share of the world's installs of US-designed AI accelerators (CTS: of world installed AI compute, end-2026).",
         ["USC1-CTS-002"], {"c": ["USC1-CTS-002", 0.75], "l": ["USC1-CTS-002", 0.67], "h": ["USC1-CTS-002", 0.8]},
         {"low": "l - (c - l)", "central": "c", "high": "h + (h - c)"},
         "CTS: US 75% (67-80%, p10-p90) of world installed AI compute at end-2026 (USC1-CTS-002). The stated p10-p90 is widened to bounds with twice its half-widths, so the PERT draw puts about 80% of draws in 0.67-0.80 (tests/test_west_core.py). Read as the share of US-designed chips' installs: CTS's world denominator also holds Chinese-designed chips (a few %), so this reads the US stock slightly low (D-RS-C2-03).")
# Replaced by west_core.allies_share in D-RS-C2-07 (edited in derivations.csv / parameter_rows.csv; this harvest is the record of the
# first registration and is not re-run).
computed("west_core.west_share", "share", "US + allies share of the world's installs (CTS's allies: no SE Asia, India, Middle East, Latin America).",
         ["USC1-CTS-004"], {"c": ["USC1-CTS-004", 84.7], "l": ["USC1-CTS-004", 79.1], "h": ["USC1-CTS-004", 88.1]},
         {"low": "(l - (c - l)) / 100", "central": "c / 100", "high": "(h + (h - c)) / 100"},
         "CTS: US and allies 84.7% (79.1-88.1%, p10-p90) of world installed AI compute at end-2026 (USC1-CTS-004). Widened to bounds as west_core.us_share. Held over time (no allied flow series).")
computed("west_core.us_flow_ratio.2027", "ratio", "US share of 2027 installs over its 2026 share (multiplies west_core.us_share for 2027 installs).",
         ["USC1-CTS-030"], {"y26": ["USC1-CTS-030", 0.84], "c": ["USC1-CTS-030", 0.82], "l": ["USC1-CTS-030", 0.7], "h": ["USC1-CTS-030", 0.87]},
         {"low": "l / y26", "central": "c / y26", "high": "h / y26"},
         "CTS: the US share of ex-China AI MW added is 84% in 2026 and 82% (70-87%) in 2027 (USC1-CTS-030); the ratio carries the fall to the share of installs.")
computed("west_core.us_flow_ratio.2028", "ratio", "US share of installs from 2028 over its 2026 share.",
         ["USC1-CTS-030"], {"y26": ["USC1-CTS-030", 84], "c": ["USC1-CTS-030", 76], "l": ["USC1-CTS-030", 63], "h": ["USC1-CTS-030", 84]},
         {"low": "l / y26", "central": "c / y26", "high": "h / y26"},
         "CTS: 76% (63-84%) in 2028 against 84% in 2026 (USC1-CTS-030); held after 2028.")
add("west_core.h100e_per_b300e", "H100e per B300e", "Conversion: one B300e (5,000 dense FP8 TFLOP/s) is about 2.5 H100e.", "transformation", "adopt_claim",
    ["USC1-CTS-018"], {}, "CTS (USC1-CTS-018). A definition of the unit, fixed.")

# --- chain: CoWoS / HBM / wafers ----------------------------------------------------------------------------------------------
for v, eid, x in (("skhynix", "USC1-SUPPLY-042", 50), ("samsung", "USC1-SUPPLY-043", 33), ("micron", "USC1-SUPPLY-044", 18)):
    computed(f"west_core.hbm_share.{v}", "share", f"{v}'s share of HBM supply (2026Q2; the three are normalised to sum to 1 where read).",
             [eid], {"s": [eid, x]}, {"central": "s / 100"},
             f"Counterpoint via press, 2026Q2: {x}% ({eid}; basis not stated, revenue likely). The cut on a vendor removes its share of HBM.")
add("west_core.hbm_spare", "share", "HBM supply above what the baseline's accelerator shipments use. Grade D.", "judgement", "judgement",
    ["USC1-SUPPLY-009", "USC1-SUPPLY-002"], {"value_low": "0", "value_central": "0.1", "value_high": "0.3"},
    "TSMC names packaging (CoWoS) as what limits its customers and calls the CoWoS supply-demand gap about 20% in 2026 (USC1-SUPPLY-002); its CEO also flags memory as a bottleneck (USC1-SUPPLY-009). So HBM is near-binding but not the binding gate: 0-30% headroom, central 10%. No per-vendor bit supply in the sweep (gap list).")
add("west_core.wafer_spare", "share", "TSMC AI logic wafer capacity above what the baseline's shipments use. Grade D.", "judgement", "judgement",
    ["USC1-SUPPLY-015", "USC1-SUPPLY-002"], {"value_low": "0", "value_central": "0.15", "value_high": "0.4"},
    "Logic wafers are not named as the limit (packaging is, USC1-SUPPLY-002) and 3nm capacity passes 5/4nm by end-2026 (USC1-SUPPLY-015): headroom 0-40%, central 15%. TSMC AI wafer starts are not public (gap list).")
add("west_core.n3_share", "share", "Share of 2027+ AI accelerator compute (B300e) on TSMC N3 (the rest N4-class). Grade D.", "judgement", "judgement",
    ["USC1-SUPPLY-015", "USC1-CTS-031"], {"value_low": "0.3", "value_central": "0.6", "value_high": "0.9"},
    "AI chips move from 4nm to 3nm in late 2025-2026 (USC1-SUPPLY-015; Rubin on 3nm, USC1-CTS-031). No node split of AI wafer starts in the sweep: 0.3-0.9, central 0.6. Read only for wafer cuts and the implied-wafer diagnostic.")
add("west_core.n3_eff", "ratio", "Compute per facility kW of N3-generation accelerators (Rubin) over N4 B300 (GB300 NVL72). Cohorts from 2027 carry kW per B300e / ((1 - n3_share) + n3_share x n3_eff); west.perf_growth_q resumes from 2028Q1. Grade D.",
    "judgement", "judgement", ["USC1-CTS-031", "USC1-CTS-032", "USC1-POWER-032"], {"value_low": "1.5", "value_central": "2.2", "value_high": "3.5"},
    "No rack power for Rubin in the sweep (a gap). CTS: Rubin gives about 85 B300e per 3nm wafer against 24 for B300 on 4nm (USC1-CTS-031/032), 3.5x the compute per wafer: the high end, if power per wafer held. A Rubin die draws more power than a B300 die, so the gain per kW is smaller; central 2.2 (NVIDIA's announced Rubin NVL144 of about 3.3x a GB300 NVL72's dense FP8 in a rack of about 1.5x the power, USC1-POWER-032's 142 kW the base: not ingested, so a judgement), low 1.5 (a modest node step). Without this step the 2027 cohorts carry 2026's kW per B300e less 5% a quarter, and the model's power build-out holds only about half of TrendForce's 2027 chips (D-RS-C2-03).")
add("west_core.b300e_per_wafer.n4", "B300e per wafer", "B300 compute per TSMC 4nm-class wafer.", "transformation", "adopt_claim", ["USC1-CTS-031"], {},
    "CTS: B300s give about 24 B300e per 4nm-class wafer (USC1-CTS-031). Diagnostic (implied wafers); fixed.")
add("west_core.b300e_per_wafer.n3", "B300e per wafer", "Rubin compute per TSMC 3nm wafer.", "transformation", "adopt_claim", ["USC1-CTS-032"], {},
    "CTS: Rubins about 85 B300e per 3nm wafer (USC1-CTS-032). Diagnostic (implied wafers); fixed.")

# --- power ---------------------------------------------------------------------------------------------------------------------
computed("west_core.kw_per_b300e", "kW facility per B300e", "Facility kW per B300e of 2026's chips (GB300 NVL72 rack / 72 GPUs x PUE 1.145-1.4); later cohorts less by west.perf_growth_q a quarter.",
         ["USC1-POWER-032", "USC1-POWER-013", "USC1-POWER-031"],
         {"rack": ["USC1-POWER-032", 142], "gpus": ["USC1-POWER-032", 72], "pue_lo": ["USC1-POWER-013", 1.145], "pue_hi": ["USC1-POWER-031", 1.4]},
         {"low": "rack / gpus * pue_lo", "central": "rack / gpus * (pue_lo + pue_hi) / 2", "high": "rack / gpus * pue_hi"},
         "NVIDIA: up to 142 kW per GB300 NVL72 rack of 72 GPUs (USC1-POWER-032, A; the rack includes CPUs and switches) x PUE 1.145 (LBNL, AI facilities 2024, USC1-POWER-013, A) to 1.4 (Epoch peak PUE, USC1-POWER-031, B). C1's envelope kw_per_b300e.facility. Midpoint central: uniform.")
computed("west_core.gw0.us", "GW facility", "US AI data-centre facility power at end-2026 from CTS's MW added 2023-26 x PUE (read only under model.west_core_power evidence).",
         ["USC1-CTS-029", "USC1-CTS-028", "USC1-CTS-027", "USC1-CTS-024", "USC1-POWER-013", "USC1-POWER-031"],
         {"c23": ["USC1-CTS-029", 1.12], "l23": ["USC1-CTS-029", 0.48], "h23": ["USC1-CTS-029", 2.1],
          "c24": ["USC1-CTS-028", 3.6], "l24": ["USC1-CTS-028", 1.4], "h24": ["USC1-CTS-028", 6.0],
          "c25": ["USC1-CTS-027", 7.0], "l25": ["USC1-CTS-027", 4.2], "h25": ["USC1-CTS-027", 9.5],
          "c26": ["USC1-CTS-024", 12.9], "l26": ["USC1-CTS-024", 7.3], "h26": ["USC1-CTS-024", 17.7],
          "pue_lo": ["USC1-POWER-013", 1.145], "pue_hi": ["USC1-POWER-031", 1.4]},
         {"low": "(l23 + l24 + l25 + l26) * pue_lo", "central": "(c23 + c24 + c25 + c26) * (pue_lo + pue_hi) / 2", "high": "(h23 + h24 + h25 + h26) * pue_hi"},
         "C1's us.ai_facility_power (envelope 15.3 | 31.3 | 49.4): CTS's US AI IT capacity added 2023-26 (p10 | median | p90 by year, summed: wider than CTS's own sum) x PUE 1.145-1.4. Nothing installed before 2023 is counted (small for AI). The default (west_core_power margin) does not read it; it is the gate's check (D-RS-C2-03).")

with open(HERE / "harvest.csv", "w", newline="") as f:
    cols = ["param_id", "file", "block", "unit", "placeholder", "ledger_id", "note", "source", "method", "function", "evidence_ids", "args", "reason"]
    w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
print(len(rows), "rows")
