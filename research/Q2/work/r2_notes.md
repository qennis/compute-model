# R2 notes: process structure by node; SMIC and CXMT specifics

Researcher R2, Q2. 42 candidates in `r2_candidates.jsonl` (Q2R2-001 to Q2R2-042).

## Access caveat that applies to every web candidate
The shell could not reach any website (proxy 403 for techinsights.com, semiengineering.com, etc.). Everything was read through WebFetch, which returns a model-extracted answer, not raw text. Quotes marked "stated exact" are what WebFetch said was verbatim, so the verifier should re-check them against the page. No PDF was downloaded, so `sources/` is empty. Items read straight from the local CTS text (Q2R2-030 to -033, -038, -039's quote) are exact.

## Search log (about 33 web searches, plus fetches)
| # | Query (short) | Result |
|---|---|---|
| 1 | TechInsights SMIC N+2 Kirin 9000S pitches | links only; TechInsights page opened: no numbers (paywall) |
| 2 | TechInsights Kirin 9030 N+3 CPP/MMP | hit: found TechInsights N+3 blog (paywalled), wccftech, SemiWiki |
| 3 | N+2 fin/gate/metal pitch (MinerVa etc.) | dead end (TechInsights blog pages, no numbers) |
| 4 | SemiAnalysis SMIC N+2/N+3 SAQP layers | hit: STEEL N+3 teardown (Q2R2-001..006, -040), Chen Substack, SemiWiki forum |
| 5 | Chinese: SMIC 7nm 鳍片间距 etc. | dead end (statnano/huaweicentral reposts) |
| 6 | Tom's Hardware N+3 | URL too long for WebFetch; not opened |
| 7 | N+2 CGP 63/57 | dead end |
| 8 | Scotten Jones SMIC 7nm | design-reuse/SemiWiki 2022: no pitch values ("purchase a report") |
| 9 | Kirin 9020/Ascend 910B teardown pitch | dead end (TechInsights 9020 page: no numbers) |
| 10 | TechInsights CXMT DDR5 G4 | hit via SemiWiki/3DNews (Q2R2-011..014) |
| 11 | CXMT G3/G4 half pitch | hit: SemiWiki repost of TechInsights text; globalsemiresearch Substack names only |
| 12 | TechInsights "3-year gap" original | TechInsights library asset JS-only, not openable |
| 13 | DRAM critical layers (patents/SPIE) | dead end (SPIE profile pages) |
| 14 | DRAM 10nm-class layer/EPE | partial: Fred Chen BLC article (not recorded: no pitch/margin numbers except BLC ~10 nm width; see leads) |
| 15 | DRAM 1z/1a layer counts | dead end |
| 16 | TSMC N7 pitches | hit: WikiChip N7 design rules table (Q2R2-021/022) |
| 17 | EPE budget via enclosure | partial: Semi Engineering "Patterning Problems Pile Up" (Q2R2-024); EDTM yield paper (Q2R2-025) |
| 18 | Ghaida/Gupta overlay-design rule | hit: UCLA PDF (Q2R2-023) |
| 19 | Ascend 910B/C die size | dead end: TechInsights 910C blog has no die size or foundry; SemiWiki thread says dies were TSMC N7 (see below) |
| 20 | SMIC 14nm FinFET pitches | dead end |
| 21 | 28nm poly/metal pitch | dead end (Wikipedia gives no numbers) |
| 22 | SMIC N+2 SALELE/SAQP | hit: Chen Substack, SemiWiki Chen N+3 article (Q2R2-036) |
| 23 | Chinese: CXMT 招股说明书 光刻 | partial: cnyes blog (Q2R2-027), D |
| 24 | SemiAnalysis CXMT DUV layers | dead end; only a low-quality aggregator (see leads) |
| 25 | vias per chip | dead end (UCSD 2008 paper is 90-45nm, no mm2 density) |
| 26 | ASAP7 rules | hit (Q2R2-028) |
| 27 | SMIC 14nm Kirin 710 / Dick James | hit: Dick James slides (GF 7nm, Samsung 10LPE; Q2R2-034/035), no SMIC |
| 28 | DRAM overlay budget SNC/BLC | dead end |
| 29 | Fred Chen DRAM pitches | dead end (SemiWiki bodies not returned) |
| 30 | N+3 density | hit (Q2R2-037) |
| 31 | STEEL Ascend 910B/C teardown | dead end; STEEL lab page lists the 910C cross-section as "in the queue" |
| 32 | CXMT prospectus lithography | dead end (cnyes only) |
| 33 | Angstronomics SMIC / mask count | partial: EDN Asia 2022 (Q2R2-041) |

Other fetches: SemiEngineering "7nm Fab Challenges" (summary only; 7nm >80 photo passes, 66 masks at 16/14nm; not recorded because it duplicates "Patterning Problems Pile Up" and CTS Mbase), "Litho Options Sparse after 10nm", "IBM, Intel and TSMC...", "DRAM Scaling Challenges Grow", "Patterning Problems Pile Up", Lam/SemiEngineering DRAM SAQP blog, TechNode CXMT G5.

## Unopened or unusable leads
- TechInsights N+3 process flow analysis (paywalled; says "complete lithography mask set documents the patterning technologies used at each layer"): https://techinsights.com/blog/smic-n3-kirin-9030-pro-process-flow-analysis
- TechInsights Kirin 9000s N+2 process flow: https://techinsights.com/ja/node/54046 and Advanced CMOS Essentials: https://www.techinsights.com/blog/hisilicon-kirin-9000s-gfcv120-smic-7nm-n2-finfet-process-advanced-cmos-essentials-analysis (paywalled; this is where N+2 pitches live).
- TechInsights CXMT DDR5 original: https://library.techinsights.com/public/hg-asset/97c38cd6-27c0-489d-8bec-c7ac6ac0ac4b (JavaScript only).
- Tom's Hardware N+3 article (URL too long for WebFetch): tomshardware.com/tech-industry/semiconductors/smics-third-gen-7nm-node-shows-smaller-metal-pitch-than-intel-18a-...
- SemiAnalysis STEEL N+3 full text, process flow: https://newsletter.semianalysis.com/i/199606144/process-flow (fetch error; paywalled).
- Fred Chen "Bit Line Contacts in 10nm-class DRAM" https://frederickchen.substack.com/p/bit-line-contacts-in-10nm-class-dram (opened; not recorded: only BLC ~10 nm wide, periodicity 2x WL pitch by 2x BL pitch, simulation in 56x64 nm area). It is a usable C for "BLC CD 10 nm at 56x64 nm pitch cell" if the verifier wants it.
- Fred Chen SemiWiki DRAM posts (bodies not returned): https://semiwiki.com/lithography/323357-application-specific-lithography-sub-0-0013-um2-dram-storage-node-patterning/ and https://semiwiki.com/lithography/339965-application-specific-lithography-sense-amplifier-and-sub-wordline-driver-metal-patterning-in-dram/
- SemiWiki IEDM 2016 7nm shootout (body not returned): https://semiwiki.com/semiconductor-manufacturers/samsung-foundry/6477-iedm-2016-7nm-shootout/
- Mulkens et al., SPIE 9422 94221Q "Overlay and edge placement control strategies for the 7nm node" (Incapsula block): https://proceedings.spiedigitallibrary.org/conference-proceedings-of-spie/9422/94221Q/...12.2085761.full (CTS ref [206]: source of "OPO 2.5-3.5 nm at 7nm").
- ASML Nov 2014 investor day "Market Update" (Jenkins) and van den Brink 2018 (CTS refs [203], [112]): not opened; R3's.
- eBeam Initiative 2019-2020 mask survey (CTS ref [191]): https://www.ebeam.org/docs/eBeam-Mask-Maker-Survey-2020.pdf (mask counts by node; not opened, would upgrade CTS Mbase to A/B).
- LaPedus "Survey: Optimism Grows for EUV" / "Survey: Mask Complexity to Increase" (CTS [193],[194]) and "7nm Fab Challenges" (opened as summary only).
- Low-quality aggregator on CXMT (grade D, not used): https://191-252-229-45.sslip.io/article/3990869 (quotes Morningstar: "CXMT's DUV multi-patterning requires 30% more wafer starts than EUV-equipped competitors"; no sourcing).
- TrendForce HBM3 yield article (R3): https://cdnfinance.technews.tw/2026/09/09/chinas-changxin-memory-technologies-co-ltd-has-the-best-hbm3-yield-rate-at-only-30/ (redirect not followed).
- SemiWiki thread on Ascend 910C: dies reported to be TSMC N7 from 2020 (TechInsights teardown, Oct 2025), HBM2E from Samsung/SK hynix. Relevant to R3: some 910C compute dies are not SMIC N+2.

## End summary

### What I found, by node
- **28nm**: CTS-sourced only, with ASML via LaPedus: 6 critical litho steps at 28nm (Q2R2-018, C); ~90 nm min metal pitch, S = 0 spacer cycles at P50 (Q2R2-033); overlay-critical exposures 8/10/15 (Q2R2-030). Masks 40-50 total (Q2R2-025). No SMIC 28nm pitch source found.
- **16/14nm**: TSMC 16FF fin 48 / CPP 90 / M1 64; Intel 14nm 42/70/52 (Q2R2-020); Samsung 10LPE LELE metal (Q2R2-035); overlay-critical exposures 16/18/22 (Q2R2-030); S = 3/4/5 spacer cycles (Q2R2-031); ~60-66 masks. Academic LELE rules at 46 nm metal pitch (Q2R2-023): poly line-end extension 13 nm, pullback 5 nm. No SMIC 14nm pitch source.
- **Generic 7nm (TSMC N7 DUV)**: fin 30 SAQP, poly 57 SADP, M0-M4 40 nm SADP, M5-M9 76 nm single (Q2R2-021/022, WikiChip, C); GF 7nm 30/56/40 (Q2R2-034, C); overlay-critical exposures 32/38/45 (Q2R2-030, CTS); 7 self-aligned multipatterned layers (derived in -022) and S = 7-10 (Q2R2-032); ASML 2014 projection of 34 litho steps for an all-immersion 7nm flow (Q2R2-019).
- **SMIC N+2**: no direct pitch source (TechInsights is paywalled). Implied from STEEL percentages (all derived): CGP ~63 nm, M0 ~40, M1 ~42, M2 ~42 nm (Q2R2-003..006). Via layers double-patterned (Chen, Q2R2-036, C); M0 "1 SADP + 3 cuts = 4 exposures" and M2/M3 "3 SALELE exposures + 1 cut" (forum, Q2R2-007, D); density ~91 MTr/mm2 (derived, Q2R2-037). This means N+2's CGP is 63 nm, not the 57 nm CTS assumes for 7nm.
- **SMIC N+3**: fin 30-32 nm by SAQP from a 128 nm mandrel; CGP 57 (maybe 54); M0 32.5 (SAQP); M1 38 and M2 40 (SADP); M3 44; M4-M6 80-82; M7-M10 128 (Q2R2-001..006, SemiAnalysis STEEL, June 2026, paywalled preview). Density ~113 MTr/mm2 (Q2R2-037). Forum inference of 4-5 exposures for M0 and SAQP plus 3 cuts for M1 (Q2R2-008, D). Fred Chen reading of SMIC patents: SAQP below 30 nm pitch plus LELE above, minimum pitch 24 nm (Q2R2-010, C).
- **CXMT**: G3 = 18 nm class, G4 = 16 nm (F = 16.0, equal to vendor D1z; skipped 1y), cell 0.0020 um2, pitches active 29.8 / WL 41.7 / BL 47.9 nm, 16Gb DDR5 die 66.99 mm2, 0.239 Gb/mm2 (Q2R2-011..013; TechInsights via SemiWiki and 3DNews, B). 1.72e10 cells per 16Gb die. G5 announced Sept 2026 with 11.95 nm active-area half-pitch and "quadruple patterning" (Q2R2-015, C, company claim). One blog says DUV with 2-4 exposures per layer (Q2R2-027, D). Generic DRAM: Micron 193i+SADP through 1b, quad patterning for 1c (Q2R2-016); D1b active pitch 22-26 nm SAQP, pitch-walk limit 7.5 nm (Q2R2-029). HBM3 die density 0.16 vs 0.296 Gb/mm2 for DDR4 on D1z (Q2R2-038), i.e. a 16Gb HBM die is ~100 mm2.

### Which layers set yield
Not established by any open source. Qualitative support only: CTS says "actual overlay loss is often dominated by one or two product- and process-specific layers". STEEL flags fins, M0 (mask count and overlay sensitivity) and "less process margin" for more aggressive paths (Q2R2-040). For DRAM, pitch walk misaligns WL, BL and contacts (Q2R2-029). I found no source that ranks layers.

### Design-rule margins
Only one derived framework: EPE margin = pitch/4 (Q2R2-042), from an industry rule of thumb (Q2R2-024). Values: 22 nm at 28nm M1; 16 nm at 16FF M1; 10 nm at N7 M0-M4; ~10.5 nm at N+2 M1/M2; 8 nm at N+3 M0; 7.5 nm at N7 fin / CXMT G4 active. Open numbers on enclosure and tip-to-tip are academic only (Q2R2-023, -028). No fab via-enclosure number found.

### Features at risk
Only derived (Q2R2-039): ~3e10 to 5e10 transistors per 400-475 mm2 SMIC die; contacts about 1e10-1e11 and vias per layer about 1e9-1e10 are UNSOURCED assumptions. The one sourced via count is "100 million worst-case vias on a 20nm chip" with 240 DPPM (Q2R2-025). DRAM: 1.72e10 cells per CXMT 16Gb die (sourced, Q2R2-013).

### Conflicts
1. N+2/N+3 CGP: CTS fn 108 assumes ~57 nm gate pitch for 7nm; STEEL puts N+3 at 57 nm and N+2 at ~63 nm (a 9.5% shrink).
2. M1/M2 pitch at N+3: forum says both 38 nm; STEEL says M1 38, M2 40.
3. N+3 M1/M2 scheme: STEEL "consistent with SADP"; forum "SAQP + 3 cuts" for M1 and "SALELE + 1 cut" for M2.
4. CXMT HBM3 die: Chinese blog "~100 mm2, 3x a DDR5 die" vs 66.99 mm2 DDR5 and 0.16 Gb/mm2 HBM (16Gb = 100 mm2, i.e. ~1.5x). The blog's 3x is per-bit area, not die area.
5. CXMT node: "1y/1z" in the brief maps to G3 (18 nm class, near 1y) and G4 (16 nm, 1z-equivalent); G5 (11.95 nm half-pitch, quad patterning) is a newer platform whose use in HBM is unknown.
6. Ascend 910C: TechInsights (via SemiWiki) reports TSMC N7 compute dies, so not every 910C die is SMIC N+2.

### Biggest gaps
- No openable SMIC N+2 pitches or per-layer patterning (TechInsights paywall); all N+2 pitches here are back-computed from STEEL percentages.
- No SMIC 28nm or 14nm pitches; no DUV-only 5nm-class generic node (TSMC N5 is EUV).
- No foundry via/contact enclosure, tip-to-tip or cut-placement numbers; margins are pitch/4 only.
- No per-layer yield ranking, and no DRAM critical-layer list (active, WL, BLC, SNC, landing pad) with overlay/EPE margins; no CXMT layer count.
- Via and contact counts per mm2 for logic are not sourced.
- Mask-count claims rest on LaPedus 2014-2017 and CTS; the eBeam survey itself was not opened.
