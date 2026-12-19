# Changelog

All notable changes to the ChinaTalk compute model, by public release of github.com/qennis/compute-model. Ranges are 5th-95th
percentiles per draw (10,000 draws: seeds 1-5 x 2,000); differences are paired per draw. Dollar figures carry their dollar year.

## 1.1.1 (2026-12-19)

Data fix only; no model, grid or headline change. `validation/restructure/artfig2/data/A27_draws.csv` (with its `A27_keys.csv` and `A27_meta.json`) still held the 1.0.0 copy (layer means 2.58 / 5.69 / 8.34 months), while the 1.1.0 figure, caption and `outputs/figures/A27_data.csv` use the 1.1.0 draws (1.58 / 3.66 / 5.38 months, median 4.92). The stale copies are replaced with the 1.1.0 files from `final/a27/`, so re-plotting A27 from the repo matches the published figure.

## 1.1.0 (2026-12-19)

Results grid: run `grid-20261218-4b99f683` (model build 4b99f683; seeds 1-5 x 2,000). Only this run ships (`grid/GRID.csv.gz`,
`grid/GRID_MANIFEST.json`); the article pack in `outputs/` is rebuilt from it. The changes follow a review of the model with
Konstantin Pilz (CTS), whose statements from a 17 Dec 2026 call are cited by name from this release.

### Headline definition (one China stock definition, mirrored on the US side)

- China's headline stock is now all installed AI chips at full value: "China AI-chip stock, all chips, H100-equivalents, installed" (incl. compute rented abroad). `model.stock_def` default `all` (was `fu`). The small-cluster value could not be derived from evidence, so the 0.02 | 0.5 | 1.0 row is retired. `D-PILZ-MERGE-ALLCOMPUTE-01`, `-01a`, `-01b`; deviation `D-PILZ-MERGE-ALLCOMPUTE-DEV-01`. Files: `configs/toy.yaml`, `params/pilz_merge_allcompute.csv`, `validation/pilz/merge_allc/STOCK_DEFINITIONS.csv`.
- Named sensitivities: `stock_fu_t2k` (clusters of 2,000+ accelerators at frontier-class owners; the 1.0.0 published basis, bit for bit the old default), `fu_1k`, `fu_10k`, `stock_in_china`, and three conditional penalised scenarios `stock_pen_s1` / `_s2` / `_s3` (new key `model.small_cluster_d`; six new `conv.scv.*` rows). None of the penalised scenarios is a central estimate.
- US mirror: new flag `model.us_stock_mirror`, default `on`. `off` (variant `us_mirror_off`) reproduces 1.0.0 bit for bit. Every China-vs-US comparison now counts the US and the West on China's definition: x1 for all chips, x the US large-cluster share under the threshold, and the same scenario formula (with the US's own cluster ratio) under the penalised scenarios. `D-PILZ-MERGE-MIRROR-01`, `D-PILZ-MERGE-INTEG-01`; deviation `D-PILZ-MERGE-MIRROR-DEV-01`. Files: `model/west_core.py`, `grid/build.py`, `tests/test_pilz_mirror.py`.
- Why the US counted all chips before: the US/West stock is a supply stock (sales x US share x install lag, kept for the hardware life). No row carries cluster size, so the 2,000-accelerator threshold applied only to China, and the 1.0.0 multiple and years behind divided an all-chips US by a threshold China.
- US large-cluster share (`west_core.us_fu_share.T2k.*`, `params/pilz_mirror.csv`) now comes from Epoch data (AI data-centre sites as a floor, chip-owner shares, GPU-clusters data as an upper reference only): 0.4 | 0.8 | 0.95 for 2026-30, grade D. It replaces the assumed 0.5-0.9. `D-PILZ-MERGE-MIRROR-02`.
- This correction alone, on the 1.0.0 basis (threshold China vs threshold US, package, end-2030): the multiple is 34.2x (16.7-69.5), was 45.5x; years behind 4.9 (4.3-5.6), was 5.2. The years the package adds are unchanged. Delay comparisons and the CTS comparison do not change. `D-PILZ-MERGE-MIRROR-03`; `validation/pilz/merge_mirror/UNLIKE_PUBLISHED.csv` (302 published rows with their mirrored values).

### Model changes

- Smuggling: new flag `model.smuggled_anchor`, default `world`. The smuggled stream is now a share of global AI-chip volume (`nonfab.smuggled.world_share` 0.2 | 1.05 | 3.0%, with near and late drift rows). The old rule (`fab`, a share of 2027Q1 domestic output) is variant `smuggled_fab`, which reproduces 1.0.0 bit for bit. `D-PILZ-SMUGGLING-01`..`-05`, `D-PILZ-MERGE-SMUGGLING-01`; deviation `D-PILZ-MERGE-SMUGGLING-DEV-01`. Files: `model/china.py`, `model/bchina.py`, `params/pilz_smuggling.csv`.
- This change alone (10,000 paired draws, against the 1.0.0 defaults): China's end-2030 delay under the NDAA package 7.0 (2.7-13.1) months, was 8.4 (3.0-15.6). The Chip Security Act is modelled in force 2028Q1-2029Q4, never 2027 (`D-PILZ-SMUGGLING-04`). Source: `validation/pilz/smuggling/RESULTS.csv`.
- Smuggled demand response: new flag `model.smuggled_response`, default `replace`. It adds at most one smuggled chip per domestic chip the cut removed, which removes a small non-monotonicity under `world` (a deeper cut could leave China up to about 1% more compute). The unbounded `share` (variant `smuggled_response_share`) is the old rule and a reported sensitivity. The elasticity row is unchanged. `D-PILZ-MERGE-SMUGGLING-02`, `-03`; deviation `D-PILZ-MERGE-SMUGGLING-DEV-03`; `validation/pilz/merge_smresp/RESULTS.csv`.
- Open: `D-PILZ-SMUGGLING-05` item (4). The world volume uses the uncut West series, so under retaliation the smuggling pool is slightly overstated. There is no effect without retaliation (the NDAA package runs). Item (1) of the same entry, whether the expert may be named, is closed by `D-PILZ-MERGE-NAMING-01`.
- H200s in Hong Kong: requested, licensed, billed and shipped are now reconciled as separate counts.
  - Licensed by BIS by 11 May 2026: 879,868 H200 + MI325X.
  - Billed by NVIDIA to China Feb-Oct 2026: about 0.12M.
  - Billed but held in HK: about 0.09M.
  - Reported in HK: 0.5-0.6M (single-source reports).
  - NVIDIA has stopped shipping H200s to China.
- New flag `model.licensed_hk_stock`, default `land` (`off`, variant `licensed_hk_stock_off`, is the 1.0.0 rule). The admitted share of the HK stock enters China over 2027 in every run, netted so no chip counts twice. New row `h200.hk_admit_2027` 0.02 | 0.15 | 1 (grade D) gives a drawn median of about 0.12M H200 (0.03-0.30M). This change alone (against the 1.0.0 defaults): end-2027 stock +0.035M H100e (0 to +0.19); end-2030 delay unchanged. `D-PILZ-MERGE-H200-01`..`-05`, `-01a`, `-04a`; deviation `D-PILZ-MERGE-H200-DEV-05`. Files: `params/pilz_h200.csv`, `params/fill237.csv` (moved from `params_resp/`), `validation/pilz/merge_h200/`.
- Remote access, US-site migration share m: drawn per draw from `nonfab.rented.us_migr.m_drawn` 0 | 0 | 0.64 (median 0.08, 5th-95th 0.01-0.29). It was the point m = 0. `model.rented_us_migration` default `share` with `rented_us_migr_m: drawn` (was `none`); variant `us_site_migration_none` reproduces 1.0.0 bit for bit. This change alone leaves the end-2030 NDAA delay at 8.4 months (median). `D-PILZ-MERGE-REMOTE-01`, `-02`; deviation `D-PILZ-MERGE-REMOTE-DEV-01`; `params/rented_ussite.csv`, `validation/pilz/merge_remote/RESULTS.csv`.
- Memory bandwidth: TB/s is reported as a second output beside H100e for China (by stream) and the US/West (by vintage). It is computed outside the model core and not by the grid build. `D-PILZ-BANDWIDTH-03`, `D-PILZ-MERGE-FLAGS-01`; `pipeline/levels/bandwidth.py`, `params_levels/bandwidth.csv`, `validation/pilz/bandwidth/`.
- New flag `model.nonhbm_count`, default `tier` (the 1.0.0 rule). `full` (variant `nonhbm_full`, non-HBM chips at full compute under a demand limit of 2.75M cards a year) is a sensitivity. `D-PILZ-BANDWIDTH-01`, `-02`, `-02a`, `-04a`; `params/china_nonhbm.csv`.
- Per-chip gain, flags default off (1.0.0 bit for bit):
  - `model.chip_growth_basis` default `flat`; `series` (variant `chip_growth_series`) takes growth from a historical accelerator series and lowers the end-2030 delay by about 0.2 month.
  - `model.pkg_penalty` default `none`; `four_die` (variant `pkg_four_die`) is a packaging-yield penalty on four-compute-die Ascends and moves the delay by <0.1 month.
  - Decisions `D-PILZ-CHIPGAIN-01`..`-10`; files `params/china_conversion.csv`, `validation/pilz/chipgain/`.
- Wafer split: new flag `model.chip_gain_form`, default `lumped` (1.0.0 bit for bit). `factors` (variant `chip_gain_factors`) splits per-wafer growth into AI wafer share, die yield, packaging yield and compute per area (15 rows in `params/china_split.csv` and 2 sampling rows, `sample.chip_split.factor` / `.corr`; correlated draws). `D-PILZ-WAFER-02`, `-02a`, `-02b`, `D-PILZ-MERGE-WAFER-01`; `params/china_split.csv`.
- Backtest of 2024-26 domestic output: on the 2025 anchor the model is not systematically low; on the 2024 anchor it reads low (low on Huawei's own-fab output and the first ramp year). Driving the forward rates at the historical rate leaves the end-2030 delay about unchanged (8.3 vs 8.4 months). `D-PILZ-WAFER-01`, `-01a`, `-01b`; `validation/pilz/wafer/BACKTEST.csv`, `SENS_HISTRATE.csv`.
- Consistency fixes when the changes were combined:
  - `D-PILZ-MERGE-INTEG-01`: the US large-cluster share under the penalised scenarios.
  - `-02`, `-04`, `-07`: older tests run in the model state they were written for (no assertion loosened), plus data and unit fixes.
  - `-03`: the list of pinned parameter values names every new row.
  - `-05`: one rule, `replicate.SNAPSHOT_STATE`, checks every earlier replication snapshot in its own model state.
  - `-06`: historical attribution chains and pinned configurations carry every 1.1.0 default change at its old value.
  - `-08`: the review records are committed under `validation/pilz/debates/`.
  - `-09`: the package's q16 cut is no longer within 10% of the sum of its parts on the new defaults: the Chip Security Act and Sec. 10323 are complementary through the bounded smuggling response, and the package's own reach row adds the rest (paired runs, `validation/pilz/merge_integ/Q16_ADDITIVITY.csv`); the test now checks additivity with the demand response off and bounds the excess with it on.
  - `D-PILZ-MERGE-SOURCES-01`: two duplicate source ids removed. `D-PILZ-MERGE-FLAGS-01`: off-by-default flags checked bit for bit against 1.0.0 (300 draws, 1,673 drawn rows).
- Release fixes:
  - `D-PILZ-MERGE-RELEASE-01`, `-03`: claims files for 109 evidence rows (bandwidth and wafer history) committed under `evidence/provenance/pilz/`; in this public tree the rows' `legacy_file` names the committed file, and decision text names the committed debate records (`validation/pilz/debates/`) instead of working folders outside the repository.
  - `D-PILZ-MERGE-RELEASE-02`: `evidence/tables/runs.csv` row for `grid-20261218-4b99f683`.
  - `D-PILZ-MERGE-NAMING-01`: the 17 Dec 2026 call made public.
  - `D-PILZ-MERGE-NAMING-02`: source `T-882b5fab56` registered in `testimony_sources.csv` as analyst-class testimony.

### Evidence and parameters

- New evidence rows (`evidence/tables/evidence.csv`): 506, none removed. One 1.0.0 row (XLG-021-q1) is edited only to replace interview wording by a marker (see below).
  - PILZ-CHG 241, PBW 85, PMH200 60, PILZ-MR 30.
  - PILZ5 24, PILZREM 24, PILZ-AC 18, PILZSMUG 12.
  - PILZ-CHGJ 5, PILZ-CHGJ2 4, PILZ-CHGJ3 3.
- New sources (`evidence/tables/sources.csv`): 171.
- Derivations (`evidence/tables/derivations.csv`): 63 parameter rows added; 2 changed (`h200.hk_stock_m`, `nonfab.licensed.cap`: re-based on new evidence, values kept).
- New parameter files: `params/pilz_smuggling.csv`, `pilz_allcompute.csv` (retired row, kept for reproduction), `pilz_merge_allcompute.csv`, `pilz_mirror.csv`, `pilz_h200.csv`, `china_nonhbm.csv`, `china_split.csv`, `params_levels/bandwidth.csv`. `params/fill237.csv` moved from `params_resp/`.
- New register entries: 70 decision ids (`D-PILZ-*`, `D-PILZ-MERGE-*`) and 6 deviation ids (`D-PILZ-MERGE-*-DEV-*`): 850 -> 920 decisions, 406 -> 412 deviations, all ids unique. (The merge had appended a second copy of `D-RS-A10PAIR-01`, which 1.0.0 holds once; the copy is not shipped.)
- Konstantin Pilz's statements from a 17 Dec 2026 call (testimony rows PILZSMUG-010..013, source `T-882b5fab56`) are public. They are cited as "Konstantin Pilz (CTS), conversation with the author, 17 Dec 2026", stay grade D and can only widen ranges. A 4 Dec 2026 private interview stays withheld from the public export.
- Paywalled sources are linked and hashed only; API data (UN Comtrade) is recorded by query and hash only. The five empty UN Comtrade responses (count 0) 1.0.0 shipped under `research/PX2/data/` and `validation/restructure/semip/captures_2026-12-07/` are removed and listed in `raw/COMTRADE_QUERIES.csv` (630 queries).
- Fragments of the withheld 4 Dec 2026 interview's wording, inherited from 1.0.0 on 12 lines of validation, provenance and decision files, are replaced by a marker. One of those lines is a public podcast transcript window (TX-LP-04) whose words also occur in the interview; it is marked as such.
- Source titles: the 4 Dec 2026 interview's title (inherited from 1.0.0) no longer carries an internal handling note; it reads as a private call whose quotes are withheld. The 17 Dec 2026 call's source and its four evidence rows carry the public citation directly (the correction row that overlaid it is not needed).
- The CTS comparison pack's FY27 NDAA rows use the US with no retaliation, as A15 (`D-PILZ-MERGE-PACKS-01`), and the stock-definition sensitivities in `outputs/STOCK_DEFINITIONS.csv` are recomputed on the 1.1.0 model (`D-PILZ-MERGE-PACKS-02`; `validation/pilz/merge_packs/stock_sens/`).

### Published numbers that moved

Of the 455 numbers in the 1.0.0 comparison table, 228 move and 227 do not. Each number counts as moved when its published form (the precision 1.0.0 printed it at) moved; the table `docs/numbers_diff_1.1.0.csv` gives every row with its old and new value and the reason, and marks the rows whose unrounded value moved below the published precision. Two causes: the headline stock definition (China all chips, the US mirrored) and the model changes above, all in the new grid run. Months and years are given to one decimal, shares and percents to the whole percent, multiples to one decimal; dollar values are US dollars of 2025, as the captions state.

Mirrored-definition corrections. 1.0.0 divided the US's all-chips stock by China's frontier-usable stock (clusters of 2,000+ accelerators) in its US-China multiples and years behind, and showed the US all-chips level beside China's frontier-usable one. Each row: the published value -> the 1.1.0 value (all chips on both sides), and in brackets the published number recomputed like for like on the 1.0.0 model (both sides frontier-usable):

- `lead_years_added_ndaa_2030`: 0.3 (0.1-0.5) -> 0.2 (0.1-0.5) (like for like on the 1.0.0 model: 0.3 (0.1-0.5))
- `lead_years_ndaa_2026`: 2.4 (1.7-3.2) -> 1.8 (1.1-2.7) (like for like on the 1.0.0 model: 2.2 (1.4-3.0))
- `lead_years_ndaa_2027`: 3.1 (2.5-3.8) -> 2.4 (1.8-3.0) (like for like on the 1.0.0 model: 2.8 (2.2-3.5))
- `lead_years_ndaa_2030`: 5.2 (4.6-5.8) -> 4.4 (3.8-4.9) (like for like on the 1.0.0 model: 4.9 (4.3-5.6))
- `lead_years_ndaa_2030_avg_rate`: 5.9 (4.9-6.9) -> 4.5 (3.8-5.4) (like for like on the 1.0.0 model: 5.4 (4.4-6.5))
- `lead_years_nnc_2026`: 2.4 (1.7-3.2) -> 1.8 (1.1-2.7) (like for like on the 1.0.0 model: 2.2 (1.4-3.0))
- `lead_years_nnc_2027`: 3.1 (2.5-3.8) -> 2.4 (1.8-3.0) (like for like on the 1.0.0 model: 2.8 (2.2-3.5))
- `lead_years_nnc_2030`: 4.9 (4.3-5.6) -> 4.1 (3.6-4.6) (like for like on the 1.0.0 model: 4.7 (4.0-5.3))
- `lead_years_nnc_2030_avg_rate`: 5.4 (4.5-6.4) -> 4.2 (3.6-5.0) (like for like on the 1.0.0 model: 5.0 (4.0-6.0))
- `multiple_ndaa_2030`: 45.5x (23.0x-89.2x) -> 19.2x (10.8x-34.1x) (like for like on the 1.0.0 model: 34.2x (16.7x-69.5x))
- `multiple_nnc_2030`: 34.4x (17.0x-68.1x) -> 15.0x (8.1x-26.7x) (like for like on the 1.0.0 model: 25.9x (12.4x-53.0x))
- `GRID.csv.gz`: the 18 relative H100e cells of the published grid rows (China / West ratio and gap: the West side mirrored); each row's values are in the table

Other numbers in `outputs/ARTICLE_NUMBERS.csv` that moved (1.0.0 -> 1.1.0, median and 5th-95th):

- `a16_delay_china_ndaa_2030`: 8.4 (3.0-15.6) -> 7.0 (2.6-13.0)
- `allied_share_mix_2030`: 4%-87% -> 1%-80%
- `allied_share_none_2030`: 76% (39%-94%) -> 67% (25%-90%)
- `china_installed_ndaa_2028`: 6.38M (4.2M-9.38M) -> 13.9M (9.23M-20.6M)
- `china_installed_ndaa_2030`: 11.2M (7.04M-18.5M) -> 26.7M (16.8M-42.6M)
- `china_installed_ndaa_full_2030`: 8.8M-24M -> 20.4M-51.7M
- `china_installed_ndaa_mix_2030`: 8.59M-23.2M -> 20M-50.5M
- `china_installed_nnc_2028`: 6.86M (4.55M-10M) -> 14.8M (9.97M-21.7M)
- `china_installed_nnc_2030`: 14.8M (9.19M-24.9M) -> 34.2M (21.7M-54.7M)
- `decisions_total`: 850 -> 920
- `delay_csa10301_2028`: <0.1 (0.0-0.2) -> 0.2 (0.0-0.8)
- `delay_csa10301_2030`: 0.1 (<0.1-0.6) -> 0.8 (0.1-2.5)
- `delay_csa10301_q16`: 0.1 (<0.1-0.6) -> 0.9 (0.2-3.2)
- `delay_csa10301_q8`: 0.1 (<0.1-0.4) -> 0.5 (0.1-1.6)
- `delay_match10323_2028`: 1.1 (0.1-4.6) -> 0.9 (<0.1-3.7)
- `delay_match10323_2030`: 7.4 (2.1-14.5) -> 4.9 (1.2-11.2)
- `delay_match10323_q16`: 10.0 (3.5-18.7) -> 6.4 (1.5-14.3)
- `delay_match10323_q8`: 4.2 (0.8-8.7) -> 3.0 (0.6-7.0)
- `delay_ndaa_2028`: 1.8 (0.4-5.4) -> 1.5 (0.3-4.6)
- `delay_ndaa_2030`: 8.4 (3.0-15.6) -> 7.0 (2.6-13.0)
- `delay_ndaa_floor_2028`: 0.2-4.7 -> 0.1-4.0
- `delay_ndaa_floor_2030`: 0.5-14.4 -> 0.6-12.1
- `delay_ndaa_fold_2028`: <0.1-4.2 -> <0.1-3.4
- `delay_ndaa_fold_2030`: 1.8-14.0 -> 1.1-10.8
- `delay_ndaa_full_2028`: 0.2-1.5 -> 0.1-1.5
- `delay_ndaa_full_2030`: 0.3-3.2 -> 0.3-4.2
- `delay_ndaa_mix_2028`: 0.3-2.0 -> 0.1-1.9
- `delay_ndaa_mix_2030`: 0.5-5.4 -> 0.6-5.4
- `delay_ndaa_none_2028`: 1.8 (0.4-5.4) -> 1.5 (0.3-4.6)
- `delay_ndaa_none_2030`: 8.4 (3.0-15.6) -> 7.0 (2.6-13.0)
- `delay_ndaa_q16`: 11.0 (4.3-19.9) -> 8.8 (3.4-16.4)
- `delay_ndaa_q8`: 5.1 (1.5-9.6) -> 4.3 (1.5-8.1)
- `delay_ndaa_standdown_2028`: 0.1-4.5 -> <0.1-3.6
- `delay_ndaa_standdown_2030`: 1.9-13.7 -> 1.1-10.6
- `delay_ndaa_svcpod_q16`: 14.4 (6.6-22.9) -> 9.4 (2.2-17.9)
- `delay_overwatch10321_2028`: <0.1 (<0.1-0.1) -> <0.1 (<0.1-<0.1)
- `delay_overwatch10321_q8`: <0.1 (<0.1-0.1) -> <0.1 (<0.1-<0.1)
- `delay_pkg_mix_2030`: 0.5-5.4 -> 0.6-5.4
- `delay_pkg_none_2030`: 8.4 (3.0-15.6) -> 7.0 (2.6-13.0)
- `delay_remote10321e_2028`: 0.5 (0.2-1.1) -> 0.2 (0.1-0.5)
- `delay_remote10321e_2030`: 0.4 (0.1-1.1) -> 0.2 (0.1-0.5)
- `delay_remote10321e_q16`: 0.4 (0.1-1.2) -> 0.2 (<0.1-0.5)
- `delay_remote10321e_q8`: 0.5 (0.2-1.1) -> 0.2 (0.1-0.5)
- `delay_usonly_mix_2030`: 0.3-2.0 -> 0.4-3.7
- `delay_usonly_none_2030`: 1.8 (0.6-4.1) -> 2.1 (0.7-4.8)
- `deviations_total`: 406 -> 412
- `domestic_share_adds_ndaa_2027`: 56% (38%-73%) -> 48% (33%-64%)
- `domestic_share_adds_ndaa_2030`: 72% (41%-90%) -> 57% (25%-84%)
- `domestic_share_adds_nnc_2027`: 56% (38%-72%) -> 48% (33%-64%)
- `domestic_share_adds_nnc_2030`: 83% (61%-94%) -> 72% (43%-89%)
- `evidence_claims_grade_A`: 8,409 -> 8,579
- `evidence_claims_grade_B`: 4,152 -> 4,304
- `evidence_claims_grade_C`: 3,575 -> 3,723
- `evidence_claims_grade_D`: 488 -> 524
- `evidence_claims_total`: 16,671 -> 17,177
- `hbm_cap_lift_installed_2030_ndaa`: 1% (0%-16%) -> 2% (0%-18%)
- `layers_all_2030`: 7.4 (2.1-14.5) -> 4.9 (1.2-11.2)
- `layers_all_svcpod_2030`: 10.7 (4.3-17.6) -> 7.1 (2.0-13.8)
- `layers_goods_2030`: 1.9 (0.9-4.0) -> 1.4 (0.5-3.2)
- `layers_goods_parts_2030`: 4.5 (1.4-11.2) -> 3.1 (0.8-8.6)
- `layers_increment_parts_2030`: 2.4 (0.1-8.5) -> 1.5 (<0.1-6.3)
- `layers_increment_servicing_2030`: 2.3 (0.2-5.4) -> 1.5 (0.1-4.1)
- `layers_increment_svcpod_2030`: 2.9 (0.9-6.1) -> 1.8 (0.4-4.6)
- `net_gap_2028`: 0.4-5.4 -> 0.3-4.6
- `net_gap_2030`: 2.8-15.4 -> 2.4-12.9
- `net_gap_share_pos_2028`: 100% -> 99%
- `param_rows_grade_C`: 842 -> 869
- `param_rows_grade_D`: 322 -> 338
- `param_rows_grade_none`: 479 -> 480
- `param_rows_ranged`: 1,397 -> 1,441
- `param_rows_ranged_grade_C`: 770 -> 797
- `param_rows_ranged_grade_D`: 296 -> 312
- `param_rows_ranged_grade_none`: 289 -> 290
- `param_rows_total`: 1,699 -> 1,743
- `sources_total`: 4,802 -> 4,973
- `tests_total`: 2,371 -> 2,440

A16 (what drives the delay) is re-ranked on the new model. The ranked keys (`a16_swing_rank<n>_<input>`, `a16_pinned_rank<n>_<input>_low_high_p50`, `a16_voi_rank<n>_<input>`) name the input, so a key of 1.0.0 whose input changed rank is replaced by the key of its new rank (23 keys replaced). The two rankings, rank, input and value:

- A16 swing (swing in China's end-2030 delay, months). 1.0.0: 1 scenario.cut_effectiveness.part 7.6 (2.8-13.2); 2 etch.headroom 6.8 (3.0-11.0); 3 ndaa10323.service_denial 5.3 (2.0-9.0); 4 litho.beta 3.7 (0.0-5.9); 5 scenario.cut_start_q -2.1 (-3.7 to -0.8); 6 conv.chip_growth_q -2.1 (-6.8 to 1.6); 7 litho.resist.dom_share_end -2.0 (-5.9 to -<0.1); 8 litho.resist.delta_q 1.2 (0.0-4.4); 9 scenario.cut_effectiveness.tool <0.1 (-<0.1 to 0.9); 10 svc.scanner.sensors.recal -<0.1 (-0.1 to -<0.1).
  1.1.0: 1 scenario.cut_effectiveness.part 5.2 (1.2-10.6); 2 etch.headroom 4.8 (1.4-8.9); 3 ndaa10323.service_denial 3.7 (1.0-7.2); 4 nonfab.smuggled.reach.ndaa_fy27_pkg 3.0 (0.8-6.7); 5 west_core.ship_growth_yr -2.7 (-7.4 to 0.2); 6 nonfab.smuggled.world_share -2.2 (-8.3 to 1.3); 7 nonfab.smuggled.e_short -2.0 (-5.7 to -0.3); 8 conv.output_mh100e_q 1.9 (-0.5 to 5.7); 9 scenario.cut_start_q -1.6 (-3.0 to -0.5); 10 nonfab.smuggled.world_drift_near -1.5 (-5.7 to 0.8).
- A16 pinned (median delay with the input pinned low / high, months). 1.0.0: 1 scenario.cut_effectiveness.part low 4.8 / high 12.8; 2 etch.headroom low 3.6 / high 10.8; 3 ndaa10323.service_denial low 5.9 / high 11.8; 4 litho.beta low 7.7 / high 11.5; 5 scenario.cut_start_q low 9.5 / high 7.4; 6 conv.chip_growth_q low 9.2 / high 7.2; 7 litho.resist.dom_share_end low 9.7 / high 7.1; 8 litho.resist.delta_q low 7.3 / high 9.0; 9 scenario.cut_effectiveness.tool low 8.4 / high 8.5; 10 svc.scanner.sensors.recal low 8.4 / high 8.4.
  1.1.0: 1 scenario.cut_effectiveness.part low 4.5 / high 10.1; 2 etch.headroom low 3.6 / high 8.7; 3 ndaa10323.service_denial low 5.2 / high 9.4; 4 nonfab.smuggled.reach.ndaa_fy27_pkg low 5.2 / high 8.8; 5 west_core.ship_growth_yr low 8.3 / high 5.2; 6 nonfab.smuggled.world_share low 8.6 / high 5.8; 7 nonfab.smuggled.e_short low 8.0 / high 5.4; 8 conv.output_mh100e_q low 5.8 / high 8.0; 9 scenario.cut_start_q low 7.7 / high 6.2; 10 nonfab.smuggled.world_drift_near low 8.0 / high 6.1.
- A16 voi (share of the EVPI). 1.0.0: 1 etch.headroom 19%; 2 scenario.cut_effectiveness.part 6%; 3 litho.resist.delta_q 1%; 4 service.scanner.cover_max 1%; 5 svc.scanner.lens.recal 1%; 6 hbm_thin.wheel_blade.delta_q 1%; 7 svc.etch.software.recal 1%; 8 litho.light_src.r_keep 1%; 9 svc.scanner.calibration.recal 1%; 10 litho.resist.alpha 1%.
  1.1.0: 1 etch.headroom 14%; 2 nonfab.smuggled.reach.ndaa_fy27_pkg 13%; 3 scenario.cut_effectiveness.part 8%; 4 ndaa10323.service_denial 3%; 5 service.scanner.cover_growth_q 3%; 6 svc.bond.alignment.recal 3%; 7 litho.light_src.r_keep 3%; 8 hbm_thin.wheel_blade.delta_q 3%; 9 litho.resist.delta_q 3%; 10 etch.esc.r_keep 3%.

New published numbers (keys 1.0.0 did not have; the A16 rank keys are above):

- `china_installed_tbs_nnc_2026`: 30.9M (14.3M-61.1M) (M TB/s, no new controls, end-2026)
- `china_installed_tbs_nnc_2027`: 49M (30.1M-80.1M) (M TB/s, no new controls, end-2027)
- `china_installed_tbs_nnc_2028`: 76.7M (50.7M-116M) (M TB/s, no new controls, end-2028)
- `china_installed_tbs_nnc_2030`: 185M (113M-317M) (M TB/s, no new controls, end-2030)
- `china_installed_tbs_ndaa_2026`: 30.9M (14.3M-61.1M) (M TB/s, FY27 NDAA package (static China, no retaliation), end-2026)
- `china_installed_tbs_ndaa_2027`: 48.8M (30M-79.9M) (M TB/s, FY27 NDAA package (static China, no retaliation), end-2027)
- `china_installed_tbs_ndaa_2028`: 71.7M (46.5M-109M) (M TB/s, FY27 NDAA package (static China, no retaliation), end-2028)
- `china_installed_tbs_ndaa_2030`: 137M (84.2M-231M) (M TB/s, FY27 NDAA package (static China, no retaliation), end-2030)

New published tables: `outputs/STOCK_DEFINITIONS.csv` (China's installed AI compute under each stock definition and the mirrored US multiples and years behind, end-2030) and `outputs/TBS_NUMBERS.csv` (installed memory bandwidth, TB/s, the second output beside H100e).

Captions, footnotes and the README (old text -> new):

- outputs/captions.txt A15 caption: End-2030: multiple 34x (5-95%: 17-68) with no new controls -> 15.0x (8.1x-26.7x) (like for like on the 1.0.0 model: 25.9x (12.4x-53.0x))
- outputs/captions.txt A15 caption: 46x (23-89) under the package -> 19.2x (10.8x-34.1x) (like for like on the 1.0.0 model: 34.2x (16.7x-69.5x))
- outputs/captions.txt A15 caption: years behind 4.9 (4.3-5.6) -> 4.1 (3.6-4.6) (like for like on the 1.0.0 model: 4.7 (4.0-5.3))
- outputs/captions.txt A15 caption: and 5.2 (4.6-5.8) -> 4.4 (3.8-4.9) (like for like on the 1.0.0 model: 4.9 (4.3-5.6))
- outputs/captions.txt A15 caption: the package adds 0.3 years (<0.1-0.5) per run -> 0.2 (0.1-0.5) (like for like on the 1.0.0 model: 0.3 (0.1-0.5))
- outputs/captions.txt A15 caption: at the US's 2027-30 average rate (1.9x a year) it would be 5.4 years with no new controls -> 4.2 (3.6-5.0) (like for like on the 1.0.0 model: 5.0 (4.0-6.0))
- outputs/captions.txt A15 caption: (5.9 under the package) -> 4.5 (3.8-5.4) (like for like on the 1.0.0 model: 5.4 (4.4-6.5))
- outputs/footnotes.txt A15.1 footnote: At end-2030, 4.0 of the 4.9 years (no new controls) are in-sample -> 4.1 (3.6-4.6) (like for like on the 1.0.0 model: 4.7 (4.0-5.3))
- outputs/footnotes.txt A15.1 footnote: end-2026 and end-2027 medians 2.4 and 3.1 years with no new controls -> 1.8 (1.1-2.7) (like for like on the 1.0.0 model: 2.2 (1.4-3.0))
- outputs/footnotes.txt A15.1 footnote: end-2027 medians 2.4 and 3.1 years with no new controls -> 2.4 (1.8-3.0) (like for like on the 1.0.0 model: 2.8 (2.2-3.5))
- A15_data.csv A15 | US multiple of China (x) | No new controls: 34.4x at end-2030Q4 -> 15.0x (8.1x-26.7x) (like for like on the 1.0.0 model: 25.9x (12.4x-53.0x))
- A15_data.csv A15 | US multiple of China (x) | FY27 NDAA package: 45.5x at end-2030Q4 -> 19.2x (10.8x-34.1x) (like for like on the 1.0.0 model: 34.2x (16.7x-69.5x))
- A15_data.csv A15 | years behind the US | No new controls: 4.9 at end-2030Q4 -> 4.1 (3.6-4.6) (like for like on the 1.0.0 model: 4.7 (4.0-5.3))
- A15_data.csv A15 | years behind the US | FY27 NDAA package: 5.2 at end-2030Q4 -> 4.4 (3.8-4.9) (like for like on the 1.0.0 model: 4.9 (4.3-5.6))
- README.md Changes since the published article pack, bullet 3 (line 143): the end-2030 US/China multiple under the package moves from 45.2x to 45.5x (5-95%: 23-89) -> this README section is replaced by CHANGELOG.md; 1.1.0: 19.2x (10.8x-34.1x) (like for like on the 1.0.0 model: 34.2x (16.7x-69.5x))
- README.md Changes since the published article pack, bullet 3 (line 143-144): US installed compute at   end-2030 from 509 to 513 million H100e (median) -> this README section is replaced by CHANGELOG.md; 1.1.0: 513M (313M-834M) (like for like on the 1.0.0 model: 385M (225M-651M))

`outputs/NDAA_PROVISIONS.csv` (each provision's delay in months, median (5th to 95th); every row's basis, build and run now name the 1.1.0 run):

- Sec. 10323 (MATCH: allied tool, parts and servicing controls) (`match_ndaa10323`): end-2028 1.1 (0.1 to 4.6) -> 0.9 (<0.1 to 3.7); end-2030 7.4 (2.1 to 14.5) -> 4.9 (1.2 to 11.2); q8 4.2 (0.8 to 8.7) -> 3.0 (0.6 to 7.0); q16 10.0 (3.5 to 18.7) -> 6.4 (1.5 to 14.3)
- Sec. 10321 (AI OVERWATCH: chip export review) (`overwatch_ndaa10321`): q8 <0.1 (0.0 to 0.1) -> 0.0 (0.0 to <0.1)
- Sec. 10321, 1758A(e) (remote access) (`remote_ndaa10321e`): q8 0.5 (0.2 to 1.1) -> 0.2 (0.1 to 0.5); q16 0.4 (0.1 to 1.2) -> 0.2 (0.1 to 0.5)
- Secs. 10301-10306 (Chip Security Act) (`csa_ndaa10301`): q8 0.1 (<0.1 to 0.4) -> 0.5 (0.1 to 1.6); q16 0.1 (<0.1 to 0.6) -> 0.9 (0.1 to 3.2)
- FY27 NDAA package (all modelled provisions) (`ndaa_fy27_final`): end-2028 1.8 (0.4 to 5.4) -> 1.5 (0.3 to 4.6); end-2030 8.4 (3.0 to 15.6) -> 7.0 (2.6 to 13.0); q8 5.1 (1.6 to 9.6) -> 4.3 (1.5 to 8.1); q16 11.1 (4.3 to 19.9) -> 8.8 (3.5 to 16.4)

`docs/DECISION_BRIEF.md` and `docs/MODEL_CARD.md` are regenerated from the new grid run. Table rows that moved (q16 / q28 months, median (5th to 95th), as the docs print them):

- Relative (China's delay less the West's): 7.65 (2.26 to 14.94) / 18.55 (7.27 to 33.27) -> 5.07 (1.04 to 11.90) / 10.79 (0.91 to 25.42) (DECISION_BRIEF.md and MODEL_CARD.md)
- China's own delay: 7.82 (2.49 to 15.08) / 18.71 (7.56 to 33.39) -> 5.24 (1.25 to 12.02) / 10.97 (1.00 to 25.63) (DECISION_BRIEF.md and MODEL_CARD.md)
- The West's delay: 0.00 (0.00 to 1.35) / 0.00 (0.00 to 1.12) -> 0.00 (0.00 to 1.22) / 0.00 (0.00 to 1.08) (DECISION_BRIEF.md and MODEL_CARD.md)
- no reallocation (the default) (`match_s4281+retal_tc+realloc_none`): 7.65 (2.26 to 14.94) / 18.55 (7.27 to 33.27) -> 5.07 (1.04 to 11.90) / 10.79 (0.91 to 25.42) (DECISION_BRIEF.md and MODEL_CARD.md)
- mixed reallocation (`match_s4281+retal_tc+realloc_mix`): 0.77 (-0.52 to 4.86) / 3.98 (0.14 to 17.97) -> 0.50 (-0.56 to 3.76) / 2.12 (0.01 to 13.10) (DECISION_BRIEF.md and MODEL_CARD.md)
- reallocation to the floor (`match_s4281+retal_tc+realloc_floor`): 3.58 (-0.17 to 13.25) / 13.18 (-0.00 to 30.51) -> 2.03 (-0.19 to 10.36) / 6.29 (-0.00 to 23.25) (DECISION_BRIEF.md and MODEL_CARD.md)
- full-priority reallocation (`match_s4281+retal_tc+realloc_full`): 0.00 (-1.15 to 1.71) / 0.20 (-0.61 to 5.20) -> -0.00 (-1.01 to 1.42) / 0.43 (-0.48 to 7.00) (DECISION_BRIEF.md and MODEL_CARD.md)
- idle tools brought in (`match_s4281+retal_tc+idle_tools+realloc_none`): 2.70 (-0.07 to 10.59) / 10.55 (0.88 to 26.47) -> 1.83 (-0.09 to 8.22) / 5.81 (0.16 to 19.93) (DECISION_BRIEF.md and MODEL_CARD.md)
- no buying ahead (`match_s4281+retal_tc+buy_ahead_none+realloc_none`): 7.98 (2.59 to 15.25) / 19.13 (8.08 to 33.62) -> 5.37 (1.20 to 12.16) / 11.48 (1.00 to 25.96) (DECISION_BRIEF.md and MODEL_CARD.md)
- no demand response (`match_s4281+retal_tc+demand_response_none+realloc_none`): 8.09 (2.40 to 15.67) / 19.03 (7.51 to 34.20) -> 6.34 (1.72 to 13.23) / 13.73 (3.41 to 27.79) (DECISION_BRIEF.md and MODEL_CARD.md)
- local servicing (`match_s4281+retal_tc+realloc_none+service_local`): 7.27 (2.11 to 14.65) / 18.16 (7.09 to 32.85) -> 4.83 (0.98 to 11.60) / 10.55 (0.89 to 25.07) (DECISION_BRIEF.md and MODEL_CARD.md)
- no service fade (`match_s4281+retal_tc+fade_none+realloc_none`): 4.08 (1.26 to 10.67) / 11.08 (4.51 to 23.75) -> 2.69 (0.47 to 8.16) / 6.43 (0.56 to 17.50) (DECISION_BRIEF.md and MODEL_CARD.md)
- discrete service fade (`match_s4281+retal_tc+fade_discrete+realloc_none`): 4.39 (1.43 to 10.98) / 13.02 (5.57 to 25.78) -> 2.94 (0.56 to 8.45) / 7.69 (0.69 to 19.31) (DECISION_BRIEF.md and MODEL_CARD.md)
- no reallocation (the default) (`match_fold+retal_tcf+realloc_none`): 7.06 (1.88 to 14.19) / 17.83 (6.67 to 32.28) -> 4.71 (0.98 to 11.39) / 10.34 (0.91 to 24.71) (DECISION_BRIEF.md)
- mixed reallocation (`match_fold+retal_tcf+realloc_mix`): 0.67 (-0.01 to 4.49) / 3.62 (0.17 to 17.26) -> 0.45 (-0.03 to 3.52) / 1.97 (0.04 to 12.55) (DECISION_BRIEF.md)
- reallocation to the floor (`match_fold+retal_tcf+realloc_floor`): 2.95 (-0.05 to 12.44) / 12.07 (-0.00 to 29.59) -> 1.70 (-0.05 to 9.70) / 5.78 (-0.00 to 22.57) (DECISION_BRIEF.md)
- full-priority reallocation (`match_fold+retal_tcf+realloc_full`): 0.00 (-0.35 to 1.56) / 0.17 (-0.13 to 4.87) -> -0.00 (-0.30 to 1.27) / 0.38 (-0.06 to 6.63) (DECISION_BRIEF.md)
- idle tools brought in (`match_fold+retal_tcf+idle_tools+realloc_none`): 2.35 (-0.01 to 9.96) / 9.79 (0.58 to 25.54) -> 1.58 (-0.01 to 7.81) / 5.33 (0.15 to 19.18) (DECISION_BRIEF.md)
- no buying ahead (`match_fold+retal_tcf+buy_ahead_none+realloc_none`): 7.39 (2.19 to 14.53) / 18.43 (7.41 to 32.63) -> 4.99 (1.13 to 11.69) / 11.02 (1.02 to 25.27) (DECISION_BRIEF.md)
- no demand response (`match_fold+retal_tcf+demand_response_none+realloc_none`): 7.46 (1.99 to 14.94) / 18.32 (6.93 to 33.13) -> 5.81 (1.45 to 12.65) / 13.13 (3.23 to 27.01) (DECISION_BRIEF.md)
- local servicing (`match_fold+retal_tcf+realloc_none+service_local`): 6.70 (1.76 to 13.94) / 17.38 (6.45 to 31.90) -> 4.46 (0.93 to 11.11) / 10.08 (0.90 to 24.39) (DECISION_BRIEF.md)
- no service fade (`match_fold+retal_tcf+fade_none+realloc_none`): 3.66 (1.08 to 10.02) / 10.20 (3.94 to 22.62) -> 2.43 (0.51 to 7.69) / 5.94 (0.55 to 16.65) (DECISION_BRIEF.md)
- discrete service fade (`match_fold+retal_tcf+fade_discrete+realloc_none`): 3.91 (1.21 to 10.31) / 12.10 (4.90 to 24.57) -> 2.63 (0.59 to 7.94) / 7.10 (0.68 to 18.53) (DECISION_BRIEF.md)

The numbers in the two docs' text follow the same run (the step-by-step drift to the headline, the fleet-wear and service-fade steps, the CTS / IFP swings and the grid's cell counts); the docs give them in full.

Figure data (`outputs/figures/`): 24 data files are rebuilt with new values: A10_data.csv, A13_data.csv, A14_data.csv, A15_data.csv, A16a_data.csv, A16b_data.csv, A17_data.csv, A18_data.csv, A1_china_data.csv, A1_china_log_data.csv, A1_us_data.csv, A1_us_log_data.csv, A23_data.csv, A25_data.csv, A26_data.csv, A27_data.csv, A2_data.csv, A3_data.csv, A4_data.csv, A5_data.csv, A6_data.csv, A7_data.csv, A8_data.csv, A9_data.csv. The numbers the captions quote are listed above.

Not regenerated: `docs/report/` (report.qmd, report.html) is the 1.0.0 report and still shows the 1.0.0 numbers; `grid/notes/headline_like_for_like.csv` is the 1.0.0 note. Use `outputs/` and the docs above for 1.1.0.

### Release

- Version 1.1.0 in `CITATION.cff` (released 2026-12-19, run `grid-20261218-4b99f683`), `README.md`, `LICENSE-DATA`, and A17's
  label (`tools/reproduce.sh`); A17's model-scale counts are re-counted on this tree.
- `README.md` names the run the grid comes from (1.0.0 named `grid-20261214-v1.0.0`; that build's manifest run id was
  `grid-20261214-54dd2256`).
- `tools/reproduce.sh` reads the run identity from the environment (defaults: this release's run) and compares with `outputs/`.
- This changelog replaces the README section "Changes since the published article pack".
- The article-pack builders read the run identity from one place (`validation/restructure/artfig/src/packenv.py`, `stockdef.py`; `artfig2/src/packid.py`; `rgnum/src/rgids.py`); a style guard checks the pack's text (`tests/test_pack_style_guard.py`, `artfig2/src/style_guard.py`).
- Nine new replication snapshots (`tests/snapshots/replicate_headline_40_*.csv`) check the new defaults and their variants.
- `docs/DECISION_BRIEF.md`, `docs/MODEL_CARD.md` and `docs/GAP_LIST.md` are regenerated from the new run; `library/responses/us_site_migration*.yaml` describe the drawn migration share.
- Removed: three stale run logs of 1.0.0 and two operator files of the CTS pack lane.
- `grid/GRID_MANIFEST.json` and `grid/README.md` record the run as canonical (`evidence/tables/run_roles.csv` seq 53); the build wrote the manifest before the registration.
- A25's caption describes the H200 case as a what-if release of the whole stock reported in Hong Kong (CTS's reading, 0.4-0.7 million drawn per run), next to the reconciled counts above; the default lands the admitted share only.
- `pyproject.toml` keeps the package version 0.7.0 (1.0.0 shipped the same): changing it rewrites `uv.lock`, whose SHA-256 (`b869a5248baae090`) is the environment recorded for the canonical run in `evidence/tables/runs.csv`. The release version is the one in `CITATION.cff` and this file.

## 1.0.0 (2026-12-09)

First public release: the model, its evidence base, the final results grid (run `grid-20261209-bb59b233`, re-built for the release
as `grid-20261214-54dd2256`), and the code and inputs that make every number and figure of the ChinaTalk article.

Changes since the published article pack (9 Dec 2026):

- Two small model corrections, approved for 1.0.0 (decision `D-RS-RCREG-02`, results in `-02a`): a level below everything the
  no-new-controls path showed is dated from the path's start (LAGFIX-06 fix B), and the start of the `overwatch_ndaa10321_tighten`
  state (Sec. 10321 thresholds lowered from month 18) is counted from the rounded cut, so it falls within half a quarter of the
  statutory date. Only that named state's grid rows move (268 rows); no article number and no figure changes.
- A10's grey bars (what the package's servicing cut removes from China's non-AI fleet) are the paired reading against the same package
  with no service fade on the same runs, in place of the capped upper reading (decision `D-RS-A10PAIR-01`;
  `validation/restructure/a10pair/`): 2028 $0-6.1bn and 2030 $2.0-11bn (2025 dollars, 5th-95th percentile; was $0-7.3bn and $3.7-17bn). The grid's
  `fade_loss` rest-fleet cells of the headline package (4 rows) carry the same reading.
- A1 and A15 show the FY27 NDAA package alone, with no retaliation (decision `D-RS-NORETAL-01`; retaliation is the companion
  article's subject): the US line is the US's no-new-controls path, which the package does not change. China's numbers are
  unchanged; the end-2030 US/China multiple under the package moves from 45.2x to 45.5x (5-95%: 23-89) and US installed compute at
  end-2030 from 509 to 513 million H100e (median). A17 stays the full model diagram.
- The 32 evidence rows quoting primary legal text (S. 4281, H.R. 8170 and its House substitute, the Congressional Record of 14 Jul
  2026), ungraded before, are graded A. No derivation cites them: no parameter's grade or value changes.
- A17 counts the model as released (tests and decisions of this tree).
- The parameter generator sorts duplicate parameter rows stably (`sort_values(kind="stable")`), so `make params` gives the same
  bytes on Linux and macOS.
