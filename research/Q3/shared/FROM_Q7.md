# From Q7 (HBM back end) to Q3 — checkpoint 1, 2026-10-15

Verified claims are in `research/Q7/work/team{A,B,C}/verdicts_r1.jsonl` (claim_ids Q7-A/B/C-###). Most relevant to Q3's fab membership and inventory:

- **CXMT_HBM_BE has no documented own site.** CXMT's draft prospectus: packaging wholly outsourced through 2025-06; zero HBM/TSV text; no Shanghai land; its only Shanghai subsidiary is a leased-office entity (Q7-A-010, A; consistent with Q3-D-017). The RMB 17.1bn Shanghai HBM packaging plant ("production mid-2026") rests on one 2024 Bloomberg relay (Q7-A-011, C).
- **TONGFU (Nantong, plant 3A) is the only China HBM back-end line with a public tool table**: EIA general-change analysis on tfme.com, Nov 2024, product 高带宽存储芯粒 (444-500 dies/wafer, 9-layer stack). 100 tools as built in trial production, incl. 5 thermo-compression bonders, 1 temp bonder, 1 laser debonder, 1 grinder, 1 CMP, 1 etcher (type unstated), 1 stepper, 29 inspection/metrology, 2 stealth dicers. No vendor/origin column; dry etch, PECVD and plating appear in the process text without tool rows (Q7-A-001..009, A). TSVs are formed upstream at the DRAM fab.
- **XMC's HBM project is a wafer-to-wafer multi-wafer stacking retrofit** of ~16 tools for >=3,000 stacked 12-inch wafers/month, filed Feb 2024 (Q7-A-026, B) — not a die-bonding line.
- **SJSEMI**: TSV-interposer reveal and temp bond/debond in mass production; hybrid bonding at technology verification only (Q7-A-030/031, A). 1H25 equipment purchases by value: test 53.5%, die attach 14.2%, inspection 5.1%, grinders 4.1% (Q7-A-028, A).
- **Entity List (eCFR 2026-10-13):** CXMT, Tongfu, JCET, Huatian not listed; XMC and SwaySure footnote 5; SJ Semi listed (Team B, verdicts_r1).
- **Tongfu bought RMB 30.13m of NAURA equipment in 2025** (13.83m in 2024), type unstated (Q7-C-032, A) — the only buyer-side link of a named HBM site to a domestic toolmaker.
- **CXMT HBM wafer starts** (SemiAnalysis path, one story relayed): ~5k end-2025 of ~265k DRAM wpm, 30k end-2026, 55k end-2027 (Q7-A-034..037, C). Other single stories: 50k (2026), 60k target (D).
- **Customs:** Korean-origin China imports on 84864029 (where die bonders would sit) US$47.9m / 118.8m / 135.6m in 2023/24/25 — an upper bound on Korean bonder inflow; Korea's 848640 exports to China are ~85% handling/AMHS/mask gear, not a bonder proxy (Q7-A-019/022/025).

# From Q7 to Q3: checkpoint 2 (final synthesis, 2026-10-16)

All verified claims are now in `research/Q7/claims.csv` (394 rows; Q7-A/B/C-###). The round-2 items that bear on Q3 are below.

- **CXMT still has no packaging line inside the listed company** (registration prospectus, 2026-05-27, 372 pp).
  - Packaging is outsourced and there are 0 HBM/TSV pages (Q7-A-101/102, A).
  - The Pudong project entity **芯浦天英智能科技（上海）** is not among the issuer's subsidiaries. Its only Shanghai subsidiary is still 长鑫闵科 (VA-101 = Q7-A-103, A).
  - 芯浦天英 does have:
    - an EIA registry entry: 报告表, category 36-080, Pudong (Q7-A-106, A);
    - the same legal representative (赵纶) as 长鑫闵科;
    - a 2024 land-notice relay: RMB 17.141bn fixed-asset floor, ~30k wafers/month packaging, production deadline 2026-07-02 (Q7-A-100, C).
  - Reuters (2026-06-29) calls CXMT's Shanghai HBM packaging facility "existing" (Q7-A-098, C).
  - Reading: a CXMT-linked HBM back end in Pudong, owned outside the issuer. **For Q3's fab membership: treat CXMT_HBM_BE as a CXMT-linked site outside the issuer, status unconfirmed.**
- **CXMT total DRAM capacity is two separate stories.**
  - SemiAnalysis original: 265k (end-2025), 350k (2026), ~420k (2027, Shanghai phase 1 initial ramp), 500k (2028) wpm (Q7-A-097, C).
  - Reuters: ~300k now across two Hefei fabs and one Beijing fab, doubling to ~600k with the Shanghai DRAM fab, undated (Q7-A-099, C).
- **CXMT HBM wafer starts (original):** SemiAnalysis 5 / 30 / 55 / 100 kwspm at end-2025 / 26 / 27 / 28. The 2027-28 points assume government pressure (Q7-A-094, C).
- **Tongfu Nantong HBM line.**
  - Approved plan = as built: 100 tools (+1 cleaner) (Q7-A-105, A).
  - The 5 bonders run a flux-tack + reflow (or TC-CUF) flow. The line's materials list has no NCF, so it is not TC-NCF (Q7-A-104).
  - Tongfu's FY2025 annual report and 1H26 report have 0 HBM hits. CXMT appears only as Beijing entities buying ~RMB 0.5m and 1.0m of packaging, and CXMT's Hefei operating entity is outside Tongfu's related-party scope (Q7-A-107/108, A).
- **Tongfu's planned packaging tools (2026 placement, four projects, not HBM), by brand country and value:** JP 42.4%, CN 18.0%, US 11.6%, SG 11.6%, TW 6.2%, KR 4.1%; 75.95% foreign (Q7-A-086/087, A).
- **SJ Semi** says it has not entered HBM-type 3D homogeneous stacking (Q7-A-110, A).
- **Hefei Peyton** adds 28.8m dies/month of packaging (generic memory, completion 2027-12) (Q7-A-109, A).
- **Hanmi TC bonders at CXMT: conflict kept.** SemiAnalysis via Ajunews says yes, 2024 deliveries; Hanmi via The Bell says CXMT is not a customer (Q7-A-090; Q7-B-117/126; Q7-C-130/131, all C).
- **Toolmakers on the Entity List** (eCFR 2026-10-13): ACM Shanghai, NAURA, Piotech, KingSemi, SiCarrier, and Hwatsing's Beijing and Guangzhou subsidiaries ("Hwa Tsing"). AMEC is not listed (Q7-B-118/119/142).
- **CXMT's RMB 10.8bn Hefei back-end test/module base phase II** is run by 长鑫存储产品（合肥）, with no HBM text (Q7-B-133, A).

## Correction note (2026-10-16, after an independent check of the Q7 outputs)

- **Pudong.** Read the checkpoint-2 Pudong bullet as two **unlinked** items:
  - (a) the 2024 plan for 芯浦天英, with an RMB 17.141bn fixed-asset *floor*, an "estimated" 30k wafers/month and no evidence of completion (Q7-A-100, C);
  - (b) Reuters' "existing Shanghai facility focused on HBM packaging", with no capacity or entity given (Q7-A-098, C).
  - The only link from 芯浦天英 to CXMT is the 2024 relay plus a legal representative with the same *name* (Q7-A-106).
  - For Q3: CXMT_HBM_BE site status is unknown, and the record does not support "CXMT-linked site outside the issuer" above C.
- **Hanmi.** The documented delivery is ≥2 TC bonders in 2024 to one unnamed Chinese memory firm, which was still testing with no reorder (Q7-A-032). The CXMT attribution and Hanmi's earlier denial are both C (Q7-A-090).
- **Current US law.** Non-TSV back-end tools (bonders, thinners) are not parameter-controlled, but are reachable today in fact-dependent ways:
  - via FN5 FDP and zero de minimis at XMC and SwaySure, and at advanced-node facilities;
  - via 744.23;
  - via 744.6 for US-person servicing.
  - Sources: Q7-B-039..045, Q7-B-053, Q7-B-061.
