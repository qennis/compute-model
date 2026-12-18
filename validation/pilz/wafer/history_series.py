# Observed China domestic AI-chip output 2024-26 (H100e, dense 8-bit, H100 = 1,979 TFLOP/s), the TSMC die bank
# allocation, and the China-fab-only series. Pure arithmetic on evidence rows; no model code. Writes the three CSVs.
# Run: cd <repo> && UV_PROJECT_ENVIRONMENT=.venv-uv uv run --frozen python <this file>
import csv, os
import numpy as np

OUT = os.environ.get("PW5_HISTORY_OUT", os.path.join(os.path.dirname(os.path.abspath(__file__)), "history"))
N = 200_000
rng = np.random.default_rng(20261217)
B300E = 5000 / 1979  # CTS: 1 B300e (8-bit) = 5,000 TFLOP/s = 2.5265 H100e

# per-unit H100e (dense 8-bit / 1979): Epoch sales CSV (S-9942f87292) and IFP (ROUT-003)
H_910B = 35378.75 / 100000   # 0.354 (Epoch MC over 560-800 TOPS INT8; Q4-4-028)
H_910C = 115147.25 / 150000  # 0.768 (Epoch; IFP 0.76, ROUT-003)
H_590 = 8277 / 31995         # 0.259 (Epoch; 512 TOPS INT8)
H_950 = 0.505                # ROUT-003 (1 PFLOP/s FP8); binned 804-1,034 TFLOPS -> 0.41-0.52 (RASC-004)


def split(c, lo, hi, z, q=1.645):
    """split-lognormal: lo/hi at the z=-q/+q quantiles"""
    return np.where(z < 0, c * np.exp(z * np.log(c / lo) / q), c * np.exp(z * np.log(hi / c) / q))


def split_share(c, lo, hi, z, q=1.2816):
    """split-normal for a share with lo/hi at p10/p90, clipped to [0,1]"""
    return np.clip(np.where(z < 0, c + z * (c - lo) / q, c + z * (hi - c) / q), 0, 1)


Z = lambda: rng.standard_normal(N)
pct = lambda x: (float(np.percentile(x, 5)), float(np.percentile(x, 50)), float(np.percentile(x, 95)))

# ---------------- observed Huawei H100e ----------------
# 2024: Epoch rows (910B 4x100k, 910C 4x12.5k) 180,111 (128,958-259,943); CTS/TrendForce H+C 50,500 B300e = 127.6k H100e
#       incl. Cambricon 6.5k -> Huawei ~121k: used as the low end.
hw24 = split(180111, 121000, 259943, Z())
# 2025: IDC 812k units (RMISS-007/Q4-1-019) x Epoch 2025 mix 0.660 H100e/unit = 536k; Epoch 527,855 (436,580-639,576);
#       SemiAnalysis 805k (152k 910B + 653k 910C) = 553k; CTS/TrendForce H+C 165,900 B300e = 419k - Cambricon 28k = 391k (low).
mix25 = (4 * 16816.5 + 4 * 115147.25) / 800000
hw25 = split(812000 * mix25, 391000, 639576, Z())
# 2026H1: IDC 572k units (RMISS-006) x Epoch H1 mix (407,092 H100e / 565,971 units = 0.719) = 411k; Epoch 164k-698k.
mix26h1 = (202416 + 134944 + 69732) / (256783 + 171188 + 138000)
hw26h1 = split(572000 * mix26h1, 164000, 698000, Z())
# 2026H2: Huawei says >1M Ascend units in 2026 (PW5H-001) -> H2 >= 428k units; WSJ/Epoch 1.5M (RVOL-008, Q4-1-038) -> 928k.
#         units central 530k (FY ~1.1M); H100e per unit 0.55 (0.45-0.70: 950PR/DT 0.41-0.52 plus residual 910C 0.77).
u26h2 = split(530000, 430000, 928000, Z())
m26h2 = split(0.55, 0.45, 0.70, Z())
hw26h2 = u26h2 * m26h2
hw26 = hw26h1 + hw26h2

# ---------------- Cambricon (SMIC N+2; Epoch revenue model anchored on annual report, A) ----------------
cb24 = split(6468, 5500, 7500, Z())
cb25 = split(28458, 25871, 38805, Z())
# 2026: H1 Epoch 24,763 (95,717 units); Q3 from revenue 3.531bn RMB (ROUT-009) at H1 ASP (5.996bn / 95,717 = 62.6k RMB)
#       = 56.4k units = 14.6k H100e; Q4 not yet reported: Q3 x (0.6-1.5).
q3u = 95717 * 3530828294.64 / 5996000000
cb26 = split(24763, 22400, 27500, Z()) + q3u * H_590 * (1 + split(1.0, 0.6, 1.5, Z())) * split(1.0, 0.9, 1.2, Z())

# ---------------- other Chinese designers (not in the China-fab central: foundries mixed / unknown) -----------
hc24 = hw24 + cb24
ot24 = hc24 * split(0.35, 0.15, 0.70, Z())                     # CTS multiplier 1.35 (1.15-1.70), D1E-CTS-025
ot25 = split(722000, 600000, 840000, Z()) * split(0.22, 0.12, 0.30, Z())  # IDC 1.65M domestic - Huawei - Cambricon
ot26 = split(191000, 96000, 383000, Z())                        # IFP 2026 (forecast; ROUT-001 table)

# ---------------- TSMC die bank ----------------
bank = rng.uniform(2.9e6, 3.3e6, N)          # SemiAnalysis "more than 2.9M" (RASC-023); CSIS ">2M" 910B dies (RASC-025)
surv = rng.uniform(0.75, 1.0, N)              # 910C packaging survival (CSIS 0.75, RASC-026) to 1.0
used23 = split(74000, 40000, 120000, Z())     # CTS 2023 H+C 11,300 B300e x 92% abroad / 0.354 per 910B die
# share of Huawei H100e on TSMC dies (CTS Table A28 p10/median/p90 share of Chinese-designed compute made abroad)
# D-PILZ-WAFER-01 (debate amendment): the three years' shares rest on one CTS method (Table A28, PW5H-003, PW5H-005), so they are
# drawn on a common factor with correlation RHO (env PW5_TSMC_RHO, default 0.7; 0 = independent, the scratch version).
RHO = float(os.environ.get("PW5_TSMC_RHO", "0.7"))
zc = Z()
Zc = lambda: np.sqrt(RHO) * zc + np.sqrt(1 - RHO) * Z()  # noqa: E731
s24 = split_share(0.85, 0.50, 0.95, Zc())
s25 = split_share(0.79, 0.40, 0.90, Zc())
# 2026, method A: CTS "stockpiled dies ~28% of Huawei + Cambricon compute sold in 2026" -> of Huawei alone x (H+C)/H
s26A = split_share(0.28, 0.10, 0.50, Zc()) * (hw26 + cb26) / hw26
f910c24 = 4 * 9649 / 180111; f910c25 = 4 * 115147.25 / 527855   # H100e share of 910C in Epoch's mix
dies = lambda h, f: h * (1 - f) / H_910B + h * f / H_910C * 2 / surv
t24 = hw24 * s24; t25 = hw25 * s25
d24 = dies(t24, f910c24); d25 = dies(t25, f910c25)
rem26 = bank - used23 - d24 - d25               # dies left at 1 Jan 2026
# 2026, method B: the whole remainder goes into 910Cs in 2026 (Epoch: stockpile fully spent in 2026; SemiAnalysis run-out
#   mid-2026), capped by 910C H100e shipped in 2026 (Epoch H1 337,360 (109k-613k) + H2 0-60k)
c910_26 = split(337360, 109000, 613000, Z()) + rng.uniform(0, 60000, N)
t26A = hw26 * s26A
t26B = np.minimum(np.maximum(rem26, 0) * surv / 2 * H_910C, c910_26)
pickA = rng.random(N) < 0.5
t26 = np.where(pickA, t26A, t26B)
d26 = t26 / H_910C * 2 / surv
over = (used23 + d24 + d25 + d26) > bank

# ---------------- outputs ----------------
fab_hc = {2024: hw24 + cb24 - t24, 2025: hw25 + cb25 - t25, 2026: hw26 + cb26 - t26}
fab_hc26A = hw26 + cb26 - t26A; fab_hc26B = hw26 + cb26 - t26B
obs_hc = {2024: hw24 + cb24, 2025: hw25 + cb25, 2026: hw26 + cb26}
obs_all = {2024: hw24 + cb24 + ot24, 2025: hw25 + cb25 + ot25, 2026: hw26 + cb26 + ot26}

if __name__ == "__main__":
    r = lambda t: tuple(round(v, -3) for v in t)
    print("mix25 %.3f mix26h1 %.3f q3 units %.0f" % (mix25, mix26h1, q3u))
    for y in (2024, 2025, 2026):
        print(y, "obs H+C", r(pct(obs_hc[y])), "all", r(pct(obs_all[y])), "fab H+C", r(pct(fab_hc[y])),
              "growth" if y > 2024 else "")
    print("2026 fab A", r(pct(fab_hc26A)), "B", r(pct(fab_hc26B)))
    print("H1 26", r(pct(hw26h1)), "H2 26", r(pct(hw26h2)), "hw26", r(pct(hw26)), "cb26", r(pct(cb26)))
    for nm, x in (("d24", d24), ("d25", d25), ("rem26", rem26), ("d26", d26), ("t24", t24), ("t25", t25),
                  ("t26A", t26A), ("t26B", t26B), ("t26", t26)):
        print(nm, r(pct(x)))
    print("P(over bank)", over.mean(), "P(rem26<0)", (rem26 < 0).mean())
    print("growth fab 25/24", [round(v, 2) for v in pct(fab_hc[2025] / fab_hc[2024])],
          "26/25", [round(v, 2) for v in pct(fab_hc[2026] / fab_hc[2025])])
    print("growth obs 25/24", [round(v, 2) for v in pct(obs_hc[2025] / obs_hc[2024])],
          "26/25", [round(v, 2) for v in pct(obs_hc[2026] / obs_hc[2025])])
    # packages from TSMC dies per year (910B one die, 910C two dies)
    pk = lambda h, f: h * (1 - f) / H_910B + h * f / H_910C
    for y, h, f, d in ((2024, t24, f910c24, d24), (2025, t25, f910c25, d25), (2026, t26, 1.0, d26)):
        globals()["pk%d" % y] = (pct(d), pct(pk(h, f)), pct(h))
    np.savez(os.path.join(OUT, "history_draws.npz"), **{f"fab_hc_{y}": fab_hc[y] for y in fab_hc},
             **{f"obs_hc_{y}": obs_hc[y] for y in obs_hc}, **{f"obs_all_{y}": obs_all[y] for y in obs_all})
    with open(os.path.join(OUT, "diebank.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["year", "tsmc_dies_used_low", "tsmc_dies_used_central", "tsmc_dies_used_high", "packages_low",
                    "packages_central", "packages_high", "h100e_low", "h100e_central", "h100e_high", "basis", "ids"])
        basis = {
            2024: "share of Huawei H100e on TSMC dies = CTS Table A28 share made abroad 85% (50-95% p10-p90) x Huawei observed; 910B one die, 910C (21% of H100e) two dies / packaging survival 0.75-1.0",
            2025: "CTS share made abroad 79% (40-90%) x Huawei observed; 910C 87% of H100e (Epoch mix) at two dies / survival 0.75-1.0",
            2026: "50/50 mix of A: CTS 'stockpiled dies ~28% (10-50%) of Huawei+Cambricon compute in 2026' and B: all dies left at 1 Jan 2026 (bank U(2.9M,3.3M) - 2023 use - 2024 - 2025) packaged as 910C in 2026, capped at 910C H100e shipped in 2026 (Epoch H1 337k + H2 0-60k); 910C only",
        }
        ids = {2024: "RASC-023;RASC-025;RASC-026;D1E-CTS-027;PW5H-003;Q4-1-001;Q4-1-002;RVOL-004",
               2025: "RASC-023;RASC-026;PW5H-003;Q4-1-003;Q4-1-004;RVOL-004;RMISS-004;RVOL-001;RVOL-002",
               2026: "PW5H-004;PW5H-005;RASC-024;RASC-036;B9b-006;Q4-1-005;ROUT-006;PW5H-007"}
        for y in (2024, 2025, 2026):
            d, p, h = globals()["pk%d" % y]
            w.writerow([y, *[round(v, -3) for v in d], *[round(v, -3) for v in p], *[round(v, -3) for v in h],
                        basis[y], ids[y]])
        w.writerow(["2023", *[round(v, -3) for v in pct(used23)], "", "", "", "", "", "",
                    "CTS 2023 H+C 11,300 B300e x 92% abroad, as 910B dies (one die each)", "PW5H-003"])
        w.writerow(["check", "", "", "", "", "", "", "", "", "",
                    "dies left 1 Jan 2026 p5/p50/p95 = %s; P(2023-26 use > bank) = %.2f; CTS says a fifth to two-fifths (0.58-1.16M) left at start-2026 (PW5H-004)" % (r(pct(rem26)), over.mean()), "PW5H-004;RASC-036"])
    with open(os.path.join(OUT, "china_fab_observed.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["year", "series", "low_h100e_p5", "central_h100e_p50", "high_h100e_p95", "how_derived"])
        how = "Huawei observed + Cambricon observed - Huawei H100e on TSMC dies (diebank.csv), Monte Carlo 200k draws, independent inputs; Huawei and Cambricon only (both SMIC); other designers excluded (foundries mixed: Kunlunxin Samsung, Enflame TSMC)"
        for y in (2024, 2025, 2026):
            w.writerow([y, "china_fab_huawei_cambricon", *[round(v, -3) for v in pct(fab_hc[y])], how])
        w.writerow([2026, "china_fab_huawei_cambricon_methodA_CTS28pct", *[round(v, -3) for v in pct(fab_hc26A)], "2026 TSMC share from CTS only"])
        w.writerow([2026, "china_fab_huawei_cambricon_methodB_bankexhaust", *[round(v, -3) for v in pct(fab_hc26B)], "2026 TSMC = all remaining bank as 910C (capped)"])
        for y in (2024, 2025, 2026):
            w.writerow([y, "observed_huawei_cambricon_all_fabs", *[round(v, -3) for v in pct(obs_hc[y])], "Huawei + Cambricon observed, TSMC dies included"])
        for y in (2024, 2025, 2026):
            w.writerow([y, "observed_all_designers_all_fabs", *[round(v, -3) for v in pct(obs_all[y])], "plus other designers (2024 CTS x0.35; 2025 IDC units x 0.22 H100e; 2026 IFP forecast 191k)"])
        cts = {2024: 10226, 2025: 47033, 2026: 307768}
        lo = {2024: 3000, 2025: 20000, 2026: 170000}; hi = {2024: 36000, 2025: 142000, 2026: 480000}
        for y in (2024, 2025, 2026):
            w.writerow([y, "cross_check_CTS_made_in_china_all_designers", round(lo[y] * B300E, -3), round(cts[y] * B300E, -3),
                        round(hi[y] * B300E, -3), "CTS Table A28 central / A37 p10-p90 (B300e x 2.5265); 80% interval, not 90%; 2026 forecast made late 2026"])
        for a, b in ((2024, 2025), (2025, 2026)):
            g = pct(fab_hc[b] / fab_hc[a])
            w.writerow([f"{b}/{a}", "growth_ratio_china_fab_H+C", round(g[0], 2), round(g[1], 2), round(g[2], 2), "per-draw ratio"])
            g = pct(obs_hc[b] / obs_hc[a])
            w.writerow([f"{b}/{a}", "growth_ratio_observed_H+C", round(g[0], 2), round(g[1], 2), round(g[2], 2), "per-draw ratio"])
