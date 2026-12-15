# Q4 model handoff: China's AI chip stock, retirement, scarcity response, per-chip growth

Verifier, 2026-10-15. Proposals only: the model and `params/` are untouched. Unit: H100e (Epoch 8-bit metric; H100 = 1, H20 0.15, A100/A800 0.315, 910B 0.34, 910C 0.76-0.79, 950PR 0.505; `work/r4/h100e_table.csv`). Claim ids refer to `claims.csv` (Q4) and `Q6/claims.csv` (Q6). Arithmetic: `work/scripts/V_build_stock.py`, output in `work/stock_derivations.txt`. Ranges: P10-P90 are Monte Carlo with independent rows; the "envelope" sets every input low or high together. Proposed ranges sit between the two, because the big errors (Epoch's method, IDC vs Epoch, the projection for 2026H2) are correlated.

## 1. Definition: frontier-usable (FU) compute
Accelerators in clusters of at least N, owned or rented by organisations that train or serve frontier-class models, plus compute rented abroad (counted FU, flagged as the most revocable stream; Q6). Make N a structural switch `conv.fu_threshold` with three values:

| N | rationale (verified) |
|---|---|
| 1,000 | Post-training and serving fit in 128-512 accelerators: DeepSeek-V4-Flash SFT on 128 910C (Q4-2-039), V3 serving replica 352 H800 (Q4-2-029), MiniMax-M1 RL on 512 H800 (Q4-2-027). 千卡 is also where CAICT/press locate the idle local centres (Q4-2-041). |
| **2,000 (central)** | The smallest publicly documented pretraining cluster for a released Chinese frontier base model: DeepSeek-V3, 2,048 H800 (Q4-2-001, A). (Kimi K2's 256 H800 is a minimum parallel group, not its cluster, Q4-2-028.) |
| 10,000 | The 万卡 class. Documented frontier-scale runs sit at 8-12k (ByteDance 9,600 and 12,288 GPUs, Q4-2-011/-010; Pangu Ultra 8,192 Ascend, Q4-4-015) and Baidu lit a 32k P800 cluster (Q4-2-012, C); MIIT counts 42 万卡 clusters at end-2025 (Q4-2-031). |

## 2. Starting stock: `conv.N_Z0_quarters`
Stock at 2027Q1 in quarters of 2027Q1 domestic output (0.30 / 0.36 / 0.50M H100e a quarter, Q4-D-006). The MC column is the per-draw ratio (the output draw's median is ~0.38M); the envelope pairs low stock with high output and the reverse.

| reading | MC P50 (P10-P90) | envelope | **proposed low / central / high** | grade |
|---|---|---|---|---|
| all chips, in China + offshore (old definition, all-in) | 16.4 (14.0-19.2) | 6.1-35 | **9 / 16 / 28** | C/D |
| all chips, in China only | 12.1 (10.3-14.2) | 4.1-27 | 7 / 12 / 22 | C |
| **FU incl. offshore, N = 2k** | 10.4 (8.7-12.4) | 3.4-27 | **5 / 10 / 20** | D |
| FU incl. offshore, N = 1k | 11.5 (9.5-13.6) | 3.7-29 | 6 / 11 / 22 | D |
| FU incl. offshore, N = 10k | 8.0 (6.6-9.7) | 2.8-20 | 4 / 8 / 15 | D |
| FU in China only, N = 2k | 6.1 (5.0-7.4) | 1.4-19 | 3 / 6 / 13 | D |

Behind it (Q4-D-001): in-China stock 2.30M H100e at end-2025 (Epoch-tracked vendors alone 1.82M), 2.91M by mid-2026, 4.65M at 2027Q1 (MC P50; central-row sums are ~7% lower because the triangles are right-skewed; 2026H2 is a projection, D). Offshore rented 1.0 / 1.64 / 2.34M at 2027Q1: 1.37M at the four Epoch-tracked sites in Oct 2026 (Q6-D-001) plus 5/12 of a year of Q6's additions, with the low cut to 1.0M because Epoch's tenant tags are only 'likely'/'speculative'. This is an extrapolation (D), and it is about half the FU total at N = 10k. Composition at end-2026: domestic 61%, smuggled 27%, licensed Nvidia 12%. FU share of the in-China stock (Q4-D-002): **0.60 / 0.50 / 0.30 at N = 1k / 2k / 10k** (envelope 0.41-0.79, 0.35-0.70, 0.20-0.45); R2's top-down route gives 0.63 / 0.55 / 0.20. The routes differ in method but share anchors (IDC's internet share, Epoch's sites), so their agreement at 1k and 2k is weaker evidence than two independent sources; at 10k they differ.

**Pair it with the inflow.** If the headline stock is FU, the new chips that enter it must be FU too. Add `conv.fu_share_new`, the share of new domestic output that lands in FU clusters: **N = 1k 0.4 / 0.6 / 0.8; 2k 0.35 / 0.5 / 0.7; 10k 0.26 / 0.35 / 0.5** (grade D; Huawei's stream shares, because domestic output is Huawei-dominated and state-funded centres must buy domestic chips, Q4-3-030). The ratio that sets dilution is then N_Z0^FU / fu_share_new: about 20 quarters at N = 2k against 16 on the all-chips reading. Offshore and the hyperscalers' Nvidia fleets are FU-rich, while new domestic output is not. If the model cannot carry the extra row, use N_Z0 = FU stock / FU inflow directly: about 20 (8-40) at N = 2k.

Variant `stock_idc_high`: IDC counts ~1.4-1.6 times Epoch's cards into China on a like-for-like basis (Q4-D-007), mostly Nvidia (2.2M cards in 2025 against ~0.8M China-market Nvidia in Epoch). At an assumed 0.15 / 0.36 / 0.73 H100e per excess card, that adds ~0.2 / 0.5 / 1.0M H100e (D) and raises the all-chips N_Z0 by ~1.4 quarters at the central.

**Age mix** (`conv.stock_growth_q`, `stock_age: young`): vintages at end-2026 are 2026 44%, 2025 36%, 2024 15%, 2023 4%, earlier 1% (central). A geometric spread (1+g)^-age fits this at **g = 0.19 a quarter** (weighted log least squares; g = 0.13-0.18 reproduces the 2026 share within 6 points): propose **0.12 / 0.17 / 0.24**, against the current 0.15. Grade C (`work/stock_derivations.txt`, AGE FIT). The even spread overstates old chips several-fold.

## 3. Retirement: split `conv.rho` into two mechanisms

| new row | low / central / high | grade | basis |
|---|---|---|---|
| `conv.rho_phys`: unrepaired physical loss, per quarter, all ages | **0.0005 / 0.001 / 0.003** | B (central) / C | Replacement 0.0008-0.0009 a quarter (Delta A100; Blue Waters 2.9% in 35 q; SOURCING_LEADS, primary). Fault events are 1.6-25 times higher (Fire-Flyer 0.0014-0.0084, Q4-3-025; Acme in China 0.0109, Q4-3-002; C4 0.012-0.029, Q4-3-005; Llama 3 0.0227, Q4-3-001); the 0.88 repair share is Delta's, applied to the others as an assumption. The low (0.0005) is an assumption. No Ascend rate exists. |
| `conv.life_econ_q`: economic life, quarters (hazard 1/L) | **20 / 28 / 40** (h_e 0.05 / 0.036 / 0.025) | C | A Chinese GPU lessor's own impairment forecast turns operating profit negative in year 5 (Q4-3-032); reading that as fleet age ~24-28 q at retirement assumes the servers were ~2 years old and that operating break-even triggers retirement. P4/P40/V100 instances still on sale in Chinese clouds 9-10 years after launch (Q4-3-006/007/026, A; censored). Alibaba stopped selling an A100 SKU at ~19-22 q (Q4-3-035; stop-sale, not scrapping). Azure 26-37 q (record). Accounting lives 3-8 years are lower bounds, and Chinese filers are lengthening them (3->7, 4->5, 3-4->3-5; Q4-3-039/042/010). |

Functional form: N_{a+1,t+1} = N_{a,t} x (1 - h_p) x (1 - h_e(a)), with h_e(a) a logistic step centred on L_e (SD ≈ L_e/4) to avoid cliffs. If one row must stay, rho = h_p + 1/L_e = **0.026 / 0.037 / 0.053** (now 0.01 / 0.03 / 0.083). With the young stock, economic exits stay small until the 2024-25 vintages (51% of compute) reach L_e: 2030-31 at 28 q, 2029 at 20 q. The 2023 and earlier vintages (~5%) go first, from 2027-28 at 20 q.

## 4. Scarcity response: `conv.keep_share` (keep), `conv.life_max_q` (keep)
- `keep_share` **0 / 0.25 / 0.6**, unchanged, now grade **B for direction, C for size**. For: old chips rent near or above compute parity (A100 6.6 yuan per card-hour against H200 22.9, a ratio of 0.29, slightly below the BF16 ratio of 0.315; against H100 ~14.9, 0.44, above it, from a second SMM page I did not reopen; Q4-3-028), used A100 servers at 1.16M yuan (Q4-3-029), cloud AI compute prices up 5-34% (Q4-3-037), lessor prices recovering from 2026Q1 (Q4-3-033), and a repair trade (Q4-3-041). Against: retail list prices for V100, A800 and H800 fell in 2025-26 (Q4-3-024), and state-funded centres under 30% built must remove foreign chips (Q4-3-030). The size is capped by the old chips' low compute and high power per FLOP (record).
- Apply it to **economic retirement only**: physical loss continues under scarcity. As a life stretch, L_e x (1 + λ s_t) with λ = k/(1-k) = 0 / 0.33 / 1.5. Net hazard under full scarcity: 0.0105 / 0.028 / 0.053 (Q4-D-004).
- `life_max_q` 35 / 40 / 60 stays: Tencent still sells P4 instances at ~38 q (Q4-3-006).

## 5. Compute growth per chip: `conv.chip_growth_q`
The row means compute per chip *made* (yield, node, design, wafer share). Q4 measures the design part:

| reading | low / central / high per quarter | grade | basis |
|---|---|---|---|
| per package, Ascend | 0.03 / 0.10 / 0.19 | C | Shipped mix +13%/q (2024->25), +3%/q (2025->26H1) (Q4-4-047). 910B->910C +22%/q per package, but that is two dies. 910C->950 fell ~11%/q per package: 950DT product pages give 0.43-0.49 PF BF16 and 0.80-0.92 PF FP8 per NPU (Q4-4-021/022/023), against the 910C's ~0.78 PF BF16. Roadmap FP8 950->970 +13%/q (Q4-4-003); 960DT pulled forward to 2027Q1 (Q4-4-008). |
| **per die / per wafer, Ascend** | **0.00 / 0.05 / 0.09** | C | 910B->910C per die +2.9%/q; 910C die -> 950 die over 3.5 q +5.6%/q (product-page FP8) to +8.5%/q (keynote FP8), if the 950 is single-die (not published; INT8 vs FP8 not like for like). |
| Nvidia, for comparison | 0.086-0.125 per generation (BF16); 0.12 measured (MLPerf) | A | Q4-4-016..019, -026, -032, -033, -042 |

Recommendation: because the MATCH lever binds on wafers, use the per-die design rate plus the yield terms already in the row's note (Goldman 0.05 a quarter to 2030, Morgan Stanley 0.11 to 2027; B9), not package growth. Adding design 0.00 / 0.05 / 0.09 to yield 0.03 / 0.05 / 0.11 gives **0.03 / 0.10 / 0.20**, against the current 0.01 / 0.07 / 0.13. The high end double-counts if the fab block already grows yield. Keep `conv.growth_late_share`. Near term, the 910C->950 transition holds growth per shipped Ascend low (2026); Huawei's doubling-per-generation roadmap applies from 2027.

Measured effective performance: a 910C package serves DeepSeek-R1 at 0.89-0.90 of an H100 (Huawei-run benchmark, Q4-4-012/013, B). H100e (0.76) is therefore not optimistic for Ascend inference.

## 6. Use and idle rows under the FU definition
- `conv.use_share` for the FU fleet: **0.3 / 0.8 / 0.95** (C). For the high and central: China Mobile reports in-network resource use above 90% (Q4-2-046); clusters sell out (B13); rents are rising (Q4-3-028/037). For the low: ChinaTalk's demand-side model needs a minimum installed base of only ~0.56M H100e (~0.37M actively used; Q4-2-040), about 0.24 of the FU stock in China. That is a demand floor, not a measurement.
- New `conv.use_share_scattered` (outside FU): **0.2 / 0.3 / 0.4** (B in B13; the Q4 additions are C): CAICT 36.8%, Inspur ~30% (B13), and a 千卡 centre below 30% (Q4-2-041). The CAICT pool is only ~0.43M card-equivalents (Q4-2-047), so its rate describes the scattered fleet, not the whole.
- `conv.idle_usable`: within the FU fleet, idle capacity is the same class of chip, so **0.5 / 0.8 / 1**. Add `conv.scattered_usable` **0 / 0.1 / 0.3** (D) for the excluded pool (aggregators sublet scattered GPUs; small clusters can serve inference but not frontier training).
- `conv.use_share_end` (FU) 0.8 / 0.9 / 0.97 by 2030 (D).

## 7. Boundaries
- **Q6** owns non-fab flows from 2027Q1 and the rules; the offshore stock at 2027Q1 (1.64M) sits inside N_Z0 here, so Q6's 2026 additions must not be re-added.
- The TSMC die bank and foreign HBM are inside Huawei's rows (memo rows in `vintage_stock.csv`).
- Smuggled chips are 27% of the in-China stock at end-2026, and they sit in FU clusters at only 0.4 (N = 2k, D). This is the largest single judgement in the FU share.
