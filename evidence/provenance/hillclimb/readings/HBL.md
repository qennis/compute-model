# Block HBL (night of 2026-11-01/02): what HiBL 1.0 physically is

Brief: docs/hillclimb/briefs/NIGHT_1101.md (block HBL). Files: `docs/hillclimb/rederive/HBL/claims.csv` (RHBL-001..009; dry-run 9 valid,
0 errors, 3 unit warnings), `proposals.csv` (2 rows: mem.alt_share_max keep with a re-based reason; the memory-tier premise, no flag).
Verifier (Fable 5.1): `verdicts.csv`, `claim_verdicts.csv`, `claims_verified.csv` (section 7). Nothing ingested, nothing committed.
Captures (evkit, plain HTTP, `--no-unblock`): C-7e4fbed77c5b8c88 (TechPowerUp), C-37581e973ac026ae (Herald Economy). Unblock credits: 0.
Google Patents: no /patent/ page fetched (no Huawei patent surfaced to fetch; section 5).

## 1. Answer

**Not settled.** What the record shows: HiBL 1.0 is DRAM in **eight separate modules** on the 950PR package (four HiZQ 2.0 modules on
the 950DT; Huawei, A). The sources that address placement (broker call, photo readings, Epoch; B/C) put them on the organic substrate,
set back from the dies, not on a silicon interposer; Huawei's white paper is silent on it. What it does not establish: whether
the DRAM dies inside a module are **TSV-stacked** (HMC-like, on the HBM chain's TSV, deposition, thinning and bonding steps) or
**wire-bonded / LPDDR-class** (thinning and dicing only). Who makes it is not stated by anyone with knowledge (CXMT is the inference of
Epoch and the press; Reuters: Huawei does not say where or how).

Which way it leans: on construction, slightly toward a stacked part (Huawei's own word "HBM"; the one construction source, a broker
call, says "customised HMC over an ABF substrate"; 0.2 TB/s a module is above any standard LPDDR5X package). On manufacture, away from
the HBM chain as the model sizes it (6.0M HiBL modules for 750k 950PR in 2026 against about 2M CXMT HBM stacks). So no flag. The
model's premise ("None of it is touched by a cut on HBM tools", china.py:1529) is neither shown nor refuted.

## 2. Evidence (one line each)

| Id | Grade | What it says |
|---|---|---|
| RHBM2-018 (held) | A | Huawei HC2025: "HiBL 1.0, our proprietary, low-cost HBM that is more cost-effective than HBM3E and HBM4E" |
| RASC-006 (held) | A | "These HBMs will be separately packaged with the Ascend 950 Die." |
| RHBL-001 | A | White paper p.12: 2 AI dies + 2 IO dies + **8 (950PR) or 4 (950DT)** high-speed on-package memory modules |
| RHBL-002 | A | Spec table: memory 128/112 GB (950PR), 144/96 GB (950DT): 16 GB a HiBL module; the 112 GB SKU = 7 x 16 |
| RHBL-003 | A | Spec table: 1.6/1.4 TB/s (950PR), 4 TB/s (950DT): **0.2 TB/s a HiBL module** (1.6/8 = 1.4/7), 1.0 TB/s a HiZQ module |
| RHBL-004 | A | The two use different on-package memories; both DRAM (RAS: online ECC, patrol scrub, spare rows) |
| RHBL-005 | C | Broker call (15 Dec 2025, Weibo relay; also fxbaogao): Huawei's own HBM "is in essence a lower-cost customised **HMC** connected through an **ABF substrate**" (which memory not said) |
| RHBL-006 | C | TechPowerUp (13 Dec 2025, photo from a post on X): "resembling the LPDDR/HBM memory hybrid", standalone packages across the package (TechNews relay: 類似於 LPDDR 與 HBM 的混合體) |
| RHBL-007 | B | Epoch: the 950PR "likely uses a non-HBM DRAM solution with characteristics closer to LPDDR"; modules "sit too far from the compute dies for HBM"; or a CXMT custom DRAM/hybrid HBM |
| RHBL-008 | B | Epoch: CXMT's HBM output at the start of 2026 "too limited to support hundreds of thousands of Ascend chips" |
| RHBL-009 | C | Herald Economy (26 Dec 2025): "the industry" sees HiBL 1.0 as close to HBM3 (unattributed; per module it is a quarter of an HBM3 stack) |
| RHBM2-024 (held) | B | Reuters: two proprietary HBMs, "without detailing where or how the memory is manufactured" |

**Arithmetic that does not settle it.** 0.2048 TB/s a module equals a 1024-bit interface at 1.6 Gbps (HBM2 speed), a 256-bit interface at
6.4 Gbps (wide LPDDR5), or HMC Gen2's four 16-lane links at 12.5 Gbps. A standard 64- or 128-bit LPDDR5X package gives 0.07-0.17 TB/s
(8.5-10.7 Gbps). So HiBL is a custom part either way; the per-module figure fits an HMC-like stack (the broker's word) and a wide custom
LPDDR-class package alike. A module set back from the dies on organic substrate (Epoch, the photo) rules out a 1024-bit HBM interface
over an interposer, but not a TSV stack with a narrow or serial interface, which is what HMC is.

**Volume (computed, leans against the HBM line).** 750k 950PR (RHBM2-029, C) x 8 modules = 6.0M modules in 2026; at IDC's 138k a
quarter (Q4-1-006, C) 4.4M. CXMT's 2026 HBM output: about 2M stacks (SemiAnalysis, RHBM2-008, B; 2.2M, RHBM2-032, C). A 16 GB module
holds the bits of a 16 GB 8-high HBM3 stack. A TSV-stacked HiBL on CXMT's HBM line would need 2.2-3x that line's whole 2026 output before
any 950DT. Caveats: other TSV-capacity forecasts are higher (a broker's 60k TSV wafers a month by end-2026, c7-hbmgrowth-005, C); a
design with fewer TSVs might yield better than CXMT's 25% HBM3; SemiAnalysis may count only JEDEC HBM. As DRAM wafers the 950PR's need
is small: 96 PB a year is about 48M 16 Gb dies, a few thousand wafers a month of CXMT's ~300k.

## 3. Proposals

- **mem.alt_share_max 0.3 | 1 | 1: keep**, reason re-based with RHBL-001..009 (proposals.csv carries the full text, including the
  volume arithmetic and what would settle it).
- **The capacity-tier premise: no flag.** Not settled (section 1).

## 4. Mechanism findings (for the lead)

1. **If HiBL is HMC-like, MEMT's `alt_tier_tsv` design is the right form, with hbm_depo in the minimum.** It scales the cap mem["alt"]
   by min over the stacked-step groups of chips_policy / chips_base, so the baseline calibration (hbm.backend_headroom's numerator is
   Epoch's 240k domestic-HBM 950DTs, which excludes the 950PR) stays untouched. MEMT listed hbm_tsv, hbm_thin and hbm_bond; TSV liner,
   barrier and seed deposition (hbm_depo) and the HBM metrology group (hbm_metro) are on the same path and belong in the minimum.
2. **Calibration consequence.** If HiBL were made on the same TSV lines as HiZQ, the domestic back end would be about 6x larger than the
   HBM chain's t=0 capacity (6.0M modules against 240k x 4 = 0.96M DT stacks), and hbm.backend_headroom would understate it. The
   alt_tier_tsv form avoids double counting by keeping the tier's baseline in mem.alt_share_max; recalibrating B instead would not.
3. **Thinning touches either reading.** A wire-bonded multi-die LPDDR-class package still needs wafer back-grinding and dicing (DISCO-type
   wheels and blades: hbm_thin's consumables). Whether a cut on those consumables reaches conventional memory packaging depends on the
   bill's product scope, not on HiBL's construction; worth a line in block HBT's definition.
4. **The 950PR's memory is a custom part**, not a commodity LPDDR5X package (0.2 TB/s a module), so "CXMT supplies LPDDR" (Epoch) is not
   by itself evidence that HiBL is unconstrained: it needs a custom package line, whoever runs it.

## 5. Query matrix (SEARCH_CHECKLIST section B; hit = something used or recorded)

| Cell | Languages | Result |
|---|---|---|
| A. Held record: evidence.csv (39 rows on HiBL/950PR), sources, SOURCING_LEADS, readings (ASC, HBM2, MEMT, RTL, FE9, MISS, VOL), evkit store, corpus index (now includes web captures) | zh, en | hit: white paper (C-ed9f0886c0d1c94c) module count and spec table, not yet claimed for memory; broker HMC sentence (C-5eba0e9e7919c6f6), held but unclaimed |
| Firm filings / IR (corpus): CXMT prospectus, inquiry replies, H1 2026 report, results briefings; XMC prospectus; Tongfu and JCET Q&A, IR records | zh | run, no hit on HiBL: CXMT declines HBM detail (RHB-016/017, RWEBRE-024); Tongfu 2026-07-31: HBM packaging "still the international memory IDMs" (RHB-018); XMC: a wafer-level 3D-integration foundry platform (hybrid bonding), nothing on Huawei memory |
| Firm's own (Huawei): HC2025 keynote, white paper, China Partner Conference Mar 2026 (Atlas 350) coverage | en, zh | hit (A): module count, capacities, bandwidths, DRAM; nothing on stacking or maker |
| Teardown / reverse engineering | en, zh, ko | run: "HiBL teardown/die shot", "Atlas 350 拆解", "TechInsights Ascend 950": no teardown public; photo readings only (TechPowerUp/Jukan, TechNews relay; hit C) |
| Industry analysts / think tanks | en | Epoch (held, hit B); TrendForce (Atlas 350, 2026-03-23: no structure); SemiAnalysis via held relays (CXMT HBM volume) |
| Sell-side / broker | zh | hit C: 15 Dec 2025 broker call (Weibo, fxbaogao); the full report "华为研究昇腾950全解全新自研HBM20251215" not found open |
| Trade and tech press | zh, ko, ja, en | zh: wallstreetcn, 芯东西/163, sina.cn (no structure); ko: Herald (hit C, "close to HBM3"), newdaily, Hankyung, VLSI Korea (no structure); ja: no Japanese-language article found (results English relays); en: Tom's Hardware, TechRadar, Huawei Central (403), TrendForce (no structure) |
| Wires | en | Reuters Sep 2026 (held: maker undisclosed) |
| Patents (Google Patents) | zh, en | run via web search restricted to patents.google.com: no Huawei-assigned patent on stacked memory modules surfaced; no /patent/ page fetched (nothing to fetch). A patent would not identify the product anyway |
| Job postings | zh | run: no Huawei/HiSilicon HBM or TSV packaging posting found |
| Supplier filings | zh | Tongfu, JCET, CXMT, XMC (corpus): no HiBL statement; 华海诚科 (EMC supplier tagged on the broker call) not in the corpus, not searched further |
| Recency sweep (last 90 days) | en, ko | VLSI Korea 2026-10-23 (updated 11-01): no structure; nothing newer on HiBL's construction |
| Academic | | not run (no product-level source expected) |

Unopened leads: serverflow.ru (DNS failure), whatpsu (403), Huawei Central (403), DigiTimes a20250919PD201 (paywall), Jukan's X post
(sign-in), tech-insider.org / clarigital ("Project H with CXMT and Tongfu": SEO pages, untraced to any original; not used).

## 6. What remains unmeasured, and what would settle it

- **HiBL's die stacking (TSV or wire bond) and interface.** Would settle: a teardown or cross-section of a 950PR/Atlas 350 memory module
  (TechInsights-class); a Huawei, CXMT, XMC or packager statement; a 950PR module X-ray in a Chinese teardown video.
- **Who makes the DRAM and who stacks it.** Would settle: CXMT's 2026 annual report segment detail; a Tongfu/JCET/Peyton IR answer naming a
  custom memory module for Huawei; customs or procurement records.
- **Whether HiZQ 2.0 (950DT) is the HMC in the broker call** rather than HiBL.

## 7. Verification (Fable 5.1)

Claims: 9 rows, 7 accept, 2 amend (RHBL-001, RHBL-003), 0 reject. Every quote found verbatim in its capture (the white paper via
`pdftotext -layout`: p.12 module sentence, the spec table rows, section 4.3's DRAM line and 4.3.1's RAS bullets; the Weibo/fxbaogao,
TechPowerUp, Epoch, Herald and TechNews pages by text search). Dates checked (Weibo 25-12-16 20:20; TPU Dec 13th 2025; Epoch datePublished
2026-09-04; Herald 2025-12-26 13:30). Arithmetic recomputed: 128/8 = 16 GB, 112/16 = 7, 1.6/8 = 1.4/7 = 0.2 TB/s, 4/4 = 1.0 TB/s; LPDDR5X
68-171 GB/s; 1024 bit x 1.6 Gbps = 256 bit x 6.4 Gbps = 204.8 GB/s. Amendments, both without value change: RHBL-001 encoded two products
(8 for the PR, 4 for the DT) as low|high with uncertainty_type point; now 8|8|8 with the DT's 4 in quote and notes. RHBL-003's derivation
said HMC Gen2's 4 x 16 lanes x 12.5 Gbps "equals" 0.2048 TB/s: it is 100 GB/s a direction, 0.2 TB/s only counting both directions (HBM and
LPDDR figures count one bus), and the 950DT's 1.0 TB/s a module is HBM3E-class, not HBM3-class (0.82). Grades right (A for Huawei's
PDF; B Epoch; C for the broker relay, photo readings and the unattributed Korean line). Dry-run on claims_verified.csv: 9 valid, 0
errors, 3 unit warnings (text units).

Proposals: mem.alt_share_max keep: **amend** (text only). The reason's facts checked against evidence.csv (RHBM2-029/013/018/008/024,
RASC-006, Q4-1-006) and the volume arithmetic (750k x 8 = 6.0M; 138k x 4 x 8 = 4.4M; 2.2-3x of 2M stacks); definition fit right
(china.py memory_tiers, `mem["alt"] = np.full(T, mem.alt_share_max)`, the "not touched by a cut on HBM tools" comment). One phrase
overstated: "the record agrees" on the organic-substrate layout, while Huawei's white paper is silent and the same broker sentence puts
the four dies in a CoWoS-L package; narrowed to the sources that address it. The no-flag row: **accept**. "Not settled" is the honest
reading: the only construction statement is an unnamed broker call (C); Epoch's LPDDR reading is an inference; Huawei gives count,
capacity, bandwidth and "DRAM" and nothing on stacking, interface or maker. A contradiction search (web, en/zh/ko, three queries) found
only spec relays; the "one stack disabled" reading of the Atlas 350's 112 GB in the press is the same inference as RHBL-002's.

Mechanism findings: (1) right, hbm.backend_headroom's numerator is Epoch's 240k domestic-HBM 950DTs (HBM2.md, derivations.csv), so the
950PR sits outside that calibration and MEMT's alt_tier_tsv form (with hbm_depo and hbm_metro in the minimum) is the right shape if HiBL
is stacked. (2) one slip: 6.0M modules against 0.96M DT stacks is about 6x, not "about 3x" (3x is against the 2M CXMT stacks); the
conclusion stands. (3) and (4) right. Nothing systemic.
