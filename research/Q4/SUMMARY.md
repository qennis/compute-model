# Q4 summary: China's AI chip stock and how it changes

**Team.** Four Sonnet researchers; Opus verifier. 184 candidates, all re-opened in Chrome: 175 accepted, 7 corrected, 2 rejected (duplicates), plus 7 verifier derivations. Usable claims by grade: A 73, B 35, C 71, D 3. A Q6 team (non-fab flows) ran alongside; its results are in `Q6/`.

## What is known, by grade
- **A (primary, opened):**
  - Cambricon sold 117,436 chips and boards (all product lines) in 2025; top five customers 88.7%.
  - MetaX sold 38,595 GPU boards in 2025.
  - Nvidia China revenue FY2020-22 (all products).
  - DeepSeek-V3 was pretrained on 2,048 H800; Fire-Flyer 2 has 10,000 A100; ByteDance trains on 9,600-12,288 GPUs; Pangu Ultra on 8,192 Ascend NPUs.
  - MIIT: 42 万卡 clusters at end-2025; 788 EFLOPS (FP16) in mid-2025.
  - Huawei: >300 Atlas 900 A3 SuperPoDs by Sep 2025, >1,000 by Sep 2026; 960DT pulled forward to 2027Q1.
  - 950DT per-NPU specs from Huawei's product pages.
  - Failure events in Chinese clusters (Acme 0.011, Fire-Flyer 0.001-0.008 a GPU-quarter) and the Llama 3 paper (0.023).
  - Useful lives in 18 Chinese filings plus the tax rule: mostly 3-5 years at the large clouds (Baidu 3-6, Tencent 2-10); lessors 5-8 years; several lengthening.
  - Chinese clouds still sell P4/P40/V100 instances.
- **B:**
  - Epoch's China-market unit series: 910B 400k / 200k in 2024 / 2025; Nvidia 1.81M units (0.40M H100e) to end-2025; smuggled 0.66M H100e cumulative.
  - IDC: 2.7M cards (2024), ~4.0M (2025), 2.0M (H1 2026).
  - A100 rents near compute parity: slightly below it against H200 (0.29 vs 0.315), above it against H100 (0.44).
  - CloudMatrix: a 910C package serves DeepSeek-R1 at 0.89-0.90 of an H100 (Huawei-run).
- **C/D:**
  - 910C volumes (Epoch 600k vs Bloomberg ~300k in 2025).
  - Every number for 2026H2.
  - Smuggling after 2025.
  - The frontier-usable shares (judgement on verified anchors).
  - Economic life (one lessor's forecast plus censored observations).

## The stock
- **In China:** 2.3M H100e at end-2025, 2.9M by mid-2026, ~4.65M at 2027Q1 (Monte Carlo medians; P10-P90 4.2-5.1; envelope 2.1-8.2). Central-row sums run ~7% lower.
- **Offshore:** 1.0 / 1.64 / 2.34M H100e rented abroad at 2027Q1 (extrapolated from 1.37M at four Epoch-tracked sites in Oct 2026; D).
- **Composition at end-2026:** domestic 61%, smuggled 27%, licensed Nvidia 12%.
- **Age:** 80% of the compute is under two years old.
- **As quarters of 2027Q1 domestic output** (0.30 / 0.36 / 0.50M H100e a quarter): 16 all-in (9-28), 12 in China only.
- **IDC vs Epoch:** IDC's card counts run ~1.4-1.6 times Epoch's flows on a like-for-like basis, mostly in Nvidia cards. Unresolved; it is an upside variant (+0.2-1.0M H100e at assumed per-card values).

## The frontier-usable share and its sensitivity to the threshold
Share of the in-China stock in clusters of at least N, owned or rented by frontier labs and hyperscalers. Two routes, different in method but sharing some anchors. Shares are corner envelopes; stocks are MC P50 (P10-P90):

| N | route B (by stream) | route A (top-down, MIIT EFLOPS) | FU stock incl. offshore, 2027Q1 | N_Z0 (quarters) |
|---|---|---|---|---|
| 1,000 | 0.60 (0.41-0.79) | 0.63 (0.42-0.88) | 4.4M (3.9-4.9) | 6 / 11 / 22 |
| **2,000** | **0.50 (0.35-0.70)** | 0.55 (0.37-0.82) | 4.0M (3.5-4.5) | **5 / 10 / 20** |
| 10,000 | 0.30 (0.20-0.45) | 0.20 (0.11-0.36) | 3.1M (2.7-3.5) | 4 / 8 / 15 |

- **Sensitivity.** Moving N from 1k to 2k changes little (the 1k-2k band is thin). Moving to 10k cuts the in-China FU stock roughly in half.
- **Offshore weight.** At N = 10k, offshore rental is about half the FU total, which makes that definition the one most exposed to a remote-access rule.
- **Inflow.** Because new domestic output lands in FU clusters at only ~0.5 (N = 2k), the effective stock-to-inflow ratio in FU terms is ~20 quarters. On the all-chips reading it is 16.

## Retirement and scarcity
- **Physical loss:** 0.001 a quarter (0.0005-0.003). Faults are frequent but almost all repaired.
- **Economic life:** 28 quarters (20-40).
- **Timing:** with a young stock, economic exits stay small until the 2024-25 vintages (half the compute) reach their economic life around 2030-31 (2029 at the short end).
- **`keep_share` 0 / 0.25 / 0.6:** the direction is now grade B. It should apply to economic retirement only.

## Per-chip growth
- Per package, Ascend compute *fell* from the 910C to the 950 (BF16 0.43-0.49 vs ~0.78 PF).
- Shipped mix per Ascend grew 13% a quarter in 2024-25 but only 3% in 2025-26.
- The roadmap promises a doubling per generation (FP8 +13-19% a quarter to 2028).
- Per die the history is +3% a quarter (910B->910C) and +6-9% (910C->950, if single-die).
- For a wafer-bound model: design 0.00 / 0.05 / 0.09 a quarter plus the yield terms already in the row's note, about 0.03 / 0.10 / 0.20 in total (current 0.01 / 0.07 / 0.13).

## Biggest remaining uncertainties
1. Where smuggled chips sit (27% of the stock; FU share 0.2-0.65), and the offshore stock at 2027Q1, which is extrapolated and about half the FU total at N = 10k.
2. 2026H2 Ascend volumes and the 910C/950 split (projection only).
3. The IDC-Epoch gap.
4. Who owns the >1,000 SuperPoDs.
5. Ascend failure rates and the economic life of Chinese fleets: no direct data.
6. 950/960 die counts, which decide per-wafer growth.
