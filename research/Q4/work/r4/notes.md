# R4 notes (running log). Date 2026-10-15. Own Chrome tab 174387266 (closed at end). 48 candidates (R4-001..R4-048).

## Searches / opens (hit / dead end)
- Epoch chip_types.csv + timelines_by_chip.csv fetched in-page: HIT -> R4-001, R4-002, R4-035, R4-036, R4-047 (rows saved in r4/epoch_timelines_rows.txt). NOTE: navigating a tab to a .csv URL may trigger a download; I fetch() from an epoch.ai page instead. Returning location.href with a query string gets BLOCKED by the Chrome tool.
- Epoch AI chip sales methodology page (Huawei section): HIT -> R4-028 (resolves 910B conflict).
- huawei.com HC2025 Eric Xu keynote: HIT -> R4-003..005. Jiemian relay of 910C slide: R4-006. TrendForce 17 Sep 2026: R4-007. Malay Mail copy of Huawei HC2026 press release: R4-008/009. C114 report + full text of Wang Tao HC2026 keynote: HIT -> R4-039.
- Epoch "Will Huawei catch up to Nvidia by 2030?": R4-010/011.
- arXiv 2506.12708 (CloudMatrix384): R4-012..014, R4-029 (derived INT8 TFLOPS). arXiv 2504.07866 Pangu Ultra: R4-015. arXiv 2505.04519 Pangu Ultra MoE: R4-040. arXiv 2407.21783 Llama 3 Table 4: R4-041.
- Nvidia: A100/H100/H200/HGX pages (R4-016..019), V100 datasheet PDF via pdf.js (R4-032), Vera Rubin NVL72 page (R4-033), DGX B200 page (R4-034), MLPerf Training v3.0 blog (R4-042), MLPerf v5.0 blog (R4-026). V100 product page redirects to generic page (use datasheet PDF).
- hiascend.com product pages: HIT for 950-series (R4-021..023); the ?tag= parameter does NOT select products (SPA shows default), so Atlas 800T A2/A3 pages are not reachable. e.huawei.com A3 / 800 training pages: 404 / NoSuchKey.
- Flopper.io (aggregator): 800T A3 (R4-030), 910B (R4-031), MetaX C500 (R4-043), Biren BR100 (R4-044). Flopper says Huawei NEVER published a chip-level 910B spec and Cambricon has not published an MLU590 datasheet.
- Cambricon MLU370 (China Daily, R4-037). Aijian Securities note (R4-038, D). Baidu World 2025 chips (R4-045). T-Head Zhenwu 810E (R4-046). Moore Threads S4000 vendor page: 48 GB, 768 GB/s only (no FLOPS), not made a candidate; S5000 in R4-027.
- Reuters via Malay Mail Baidu 910B order (R4-048).
- Bing search in my tab returned garbage (unrelated results) once; WebSearch worked.

## Leads not yet opened / not found
- Kunlunxin P800/M100/M300 per-chip FLOPS: no primary found. TechInsights P800 teardown (paywalled): techinsights.com/node/61526. Hygon DCU (K100 AI / BW), T-Head PPU FLOPS, Enflame, Moore Threads S4000 FLOPS: not found in a primary source.
- Source for Epoch's Ascend 970 = 14 PFLOPS FP4 and 980 = 28 PFLOPS (HC2026 keynote does not state them; maybe IEEE ISCAS 2026 keynote slides): not found.
- 910C / 910B die sizes and whether the 950 is one or two compute dies: not found (needed to convert package growth into per-wafer growth).
- MLPerf result tables themselves (MLCommons) and any third-party MLPerf-style Ascend benchmark: not found; only Nvidia blog summaries and Huawei self-reported results.
- SemiAnalysis CloudMatrix piece paywalled beyond R4-025 (public part used).
- IDC via C114 (https://www.c114.com.cn/4app/3542/a1319049.html: Nvidia China AI-chip share falling, Huawei closing in) and guancha 2026-04-02 (Nvidia 55% share of 2025 domestic accelerator market) and Benzinga/Gulf News Oct 2026 (Huawei shipments nearly double, 28% share): seen as tab titles only, for R1.

## Conflicts
1. Epoch 910B H100e: 0.190 (chip_types, 16-bit 376 TFLOPS) vs 0.34-0.35 (timelines; 8-bit INT8 560-800 TOPS). RESOLVED (R4-028): 0.34 is the like-for-like 8-bit figure; 0.19 is a 16-bit entry. Range 0.28-0.40.
2. 910C BF16: 750 (Atlas 800T A3, R4-030) / 752 (paper-implied, R4-029) / 780 (SemiAnalysis) / 800 (HC2025 slide, R4-006). 6% spread. INT8 ~1,504 back-solved from paper; Epoch assumed 2x FP16 (same).
3. 950DT memory: keynote 144 GB, 4 TB/s vs hiascend product pages 96 GB per NPU, 4.0 TB/s (R4-021..023). FP8 per NPU: 1,000 (keynote) vs 919 (SuperPoD page) vs 803 (Atlas 650E page, 6.43 PF/8).
4. 970 FP4: 8 PF (HC2025 keynote) vs 14 PF (Epoch Sep 2026). Huawei HC2026 says only "continue to double".
5. 960DT date: Q4 2027 (HC2025) -> Q1 2027 (HC2026); 960PR Q3 2027. 960PR FP4 8 PF vs 960DT FP4 4 PF at equal FP8 2 PF: the FP4 headline is not a stable cross-chip metric.
6. B200/B300 8-bit: Epoch 5,000 vs Nvidia HGX/DGX dense 4,500. Rubin FP8: 17.5 PF/GPU on NVL72 page (R4-033) vs 16.25 PF derived from HGX page (R4-019) -> use R4-033.
7. 910C vs H100 inference: 0.60 (DeepSeek via TrendForce, D, R4-024) vs 0.89-0.90 (Huawei CloudMatrix-Infer vs SGLang H100, A, R4-012/013). Different workloads and optimisation levels; Huawei's is a self-benchmark.
8. Epoch 950PR volume: Q2 2026 (138k) vs Huawei "available Q1 2026".

## What `conv.chip_growth_q` means vs my numbers
Param note (params/china_conversion.csv): "growth per quarter of compute per chip MADE (yield, node, design, share of the logic fleet on AI chips)", the same in the baseline and every scenario. So it is a per-chip-made, fleet-level number, not a design peak. Which of my numbers fits which reading:
- Per chip made (shipment-mix weighted H100e per chip shipped; fits the "made" reading best because it includes yield-limited mix and the 910B->910C->950 transitions): Huawei 0.400 (2024) -> 0.660 (2025) -> 0.719 (2026H1) = +13.3%/q then +2.9%/q (R4-047). With Bernstein's 2025 split +8.5%/q; with SemiAnalysis' +14.6%/q.
- Per-package design peak, 8-bit common format: 910B->910C +22%/q (but that is a doubling of dies and HBM stacks, per-die +3%/q); 910C->950PR -11%/q in 8-bit and BF16 (950 trades BF16/INT8 for FP8/FP4); roadmap FP8 950->970 +13.4%/q (HC2025 dates); 910B->970 8-bit +10.7%/q over 17.5 quarters; 910B->960DT +10.9%/q.
- Headline FP4: 19% (950PR Q1 2026 start) to 25%/q (950DT Q4 2026 start) in Epoch's 2 -> 28 PF. This overstates compute per wafer (formats, die area) and is the source of the param note's 0.25.
- Nvidia comparison (volume date to volume date): BF16 dense 8.7% (V100->A100), 12.2% (A100->H100), 12.5% (H100->B200), 8.6% (B200->Rubin); 8-bit 12.2, 12.4, 21.4% (Rubin FP8 3.9x B200); long-run V100->Rubin BF16 10.4%/q. Mix-weighted Nvidia H100e per chip 2022->2025: 15.7%/q.
- The model's current range 0.01-0.13 (central 0.07) brackets the realised mix-weighted rates (0.03-0.13) and the 8-bit roadmap (0.11-0.14), and sits below headline-FP4 (0.19-0.25).
- Per-WAFER growth (what litho-constrained output buys) is lower than per-package: 910C doubled dies and HBM stacks for 2.0-2.3x package performance; per-die the step was ~+12% over four quarters.

## Done / not done vs assignment
Done: H100e table (r4/h100e_table.csv), spec table (r4/draft_chip_growth.csv, 24 chips), growth steps (r4/growth_steps.csv, 45 rows), script (work/scripts/R4_growth.py; output r4/R4_growth_output.txt), conflicts, volume dates, cluster-level measured performance, mix-weighted H100e.
Not done: Kunlunxin/Hygon/T-Head/Enflame FLOPS from primary sources; 970 = 14 PF source; die counts; Epoch's own mix check for 2026H2.
