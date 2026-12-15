# R3 notes: tool performance, drift-to-error mapping, reported yields

Candidates file: `r3_candidates.jsonl` (27 candidates, Q2R3-001 to 027).

## Access limits (read first)
- The shell has no outbound access (curl to sec.gov, asml.com, arxiv, archive.org, irds.ieee.org, semiwiki all return proxy 403). No PDFs were downloaded; `sources/` is empty.
- WebFetch returns a model summary, not raw text. Every quote in the file is therefore a short string as returned by the fetch, flagged "WebFetch summary; exact wording unverified" in `researcher_notes`. The verifier should check the quote at the URL.
- Every SPIE Digital Library page (all subdomains), researching.cn (robots), HAL (Anubis) was blocked. This removed most of the primary drift-to-error literature (ASML/Zeiss/imec SPIE papers: NXT:1980Di 7/5nm paper, Baseliner monitoring paper, Mulkens EPE papers, level-sensor and lens-heating papers). They are listed as leads below.
- About 36 searches used.

## Search log
| # | Query (short) | Result |
|---|---|---|
| 1 | NXT:2000i/2050i/2100i focus uniformity CDU dose spec | ASML pages found. Fetched 2100i, 2000i, 1980Di: overlay only (already Q1 W1-144/145/147); no focus, CDU or dose numbers. Dead end for focus/CDU/dose |
| 2 | de Graaf NXT:1980Di 7nm/5nm paper | SPIE blocked (Incapsula). Lead |
| 3 | ASML Baseliner stability | Patents only. Fetched US 10642161 and 9310698: qualitative; one relative figure (30% 3-sigma reduction from vector subtraction, golden wafer 4-12 per week per scanner), no nm |
| 4 | overlay drift APC reduces residual | Patents only; nothing quantitative |
| 5 | lens heating Zernike overlay nm | Patent 11573496 (mode shapes: first mode >70% of aberration, first two ~90%, no nm); Chinese Optics 2021 focus budget review: abstract only |
| 6 | level sensor focus error nm | Patents and SPIE profile pages; nothing opened with numbers |
| 7 | Mulkens 7nm overlay/EPE | SPIE blocked. semiengineering article opened: hit (cand 007) |
| 8 | TU/e thesis lens heating | Patents only |
| 9 | SMIC N+2 yield Ascend 910C | Hit: TrendForce/FT (cand 008), TechNews/Wccftech Morgan Stanley (cand 009) |
| 10 | SMIC N+3 Kirin 9030 yield | TechInsights blog opened: no numbers (paywalled). Semiwiki piece: no yield |
| 11 | SMIC 7nm yields TrendForce Feb 2026 | Opened: no percentage given; Sina/Dolphin Research says low 7nm yields hit margins; chinastarmarket attributes margin decline mainly to depreciation. Not recorded as candidate (no number) |
| 12 | CXMT HBM3 yield | Hit: XenoSpectrum summary of SemiAnalysis and ChosunBiz (cand 010) |
| 13 | CXMT DDR5 yield | Hit: Digitimes 26 Dec 2024 (cand 011) |
| 14 | SemiAnalysis Ascend production ramp | Hit, free part only (cand 012) |
| 15 | SMIC scanners N+2 | Asia Times (cands 013, 014); XenoSpectrum relaying CTS counts |
| 16-18 | overlay budget review; run-to-run; arXiv | Patents and SPIE profile pages; arXiv 2312.09462 (imec ML capacitance) opened: no scanner drift data |
| 19 | asml.com Baseliner | Only the 2009 holistic lithography press release: no numbers |
| 20-21 | lens thermal aberration (Chinese, English) | researching.cn PDFs robots-blocked; BU/Cole paper opened (cand 015); IBM abstract page (cand 016) |
| 22 | patent lens heating nm | TSMC patent US 8068208 opened: only the 3-4 nm LCW pressure figure already in Q1 W1-110 |
| 23 | PhD thesis scanner drift | Mikroniek 2008 ASML article opened (cands 017, 018); TU Delft reticle-cooling MPC thesis opened: no overlay/focus nm values, only that reticle deformation is measured at 16 points at the start of each wafer exposure |
| 24 | yield vs overlay via chain | Ghaida/Gupta paper opened (cand 019); Mack/Singh/Gstrein EPE paper opened (see R1 leads) |
| 25-26 | NXT brochure / Chinese specs | 2010 press release (CDU <1 nm, cand 020); Bits&Chips (cand 021) |
| 27 | TechInsights Kirin 9030 patterning | Semiwiki (no yield; SAQP inferred), KuCoin SemiAnalysis summary (N+3 32.5 nm min metal pitch, ~113 MTr/mm2; R2 lead) |
| 28 | DRAM overlay requirement | Semiconductor Digest reprint opened (cands 022, 023) |
| 29 | Reuters SMIC 7nm yield | Reuters via WHBL (cand 024); Digitimes 2023-09-13 opened: no number |
| 30 | House Select Committee model-level data | Not opened (SEC 6-K link and CTS-relaying articles only). B14 already covers it |
| 31 | semiengineering scanner drift feedback | IBM ASMC 2011 BaseLiner abstract (cand 027); US 11221561 opened: qualitative |
| 32 | usable DOF 7nm / focus budget | Nothing usable; imec 2025 paper is High-NA EUV |
| 33 | CXMT node names | XenoSpectrum (cand 025), globalsemiresearch substack |
| plus | ASML 2014 investor day exhibits 99.7, 99.3 (SEC via WebFetch); ASML 20-F 2022; ASML 2010 press release | Cands 001-006, 026, 020 |

## Unopened leads (URLs)
Drift mapping and tool specs (SPIE, blocked):
- NXT:1980Di for 7nm/5nm, de Graaf et al., SPIE 9780 978011: https://astronomicaltelescopes.spiedigitallibrary.org/conference-proceedings-of-spie/9780/978011/NXT1980Di-immersion-scanner-for-7nm-and-5nm-production-nodes/10.1117/12.2220589.full (CTS fn 212 also cites it; likely holds focus, CDU, dose numbers)
- Scanner baseliner monitoring and control in HVM, SPIE 9778 977838: https://opticalengineering.spiedigitallibrary.org/conference-proceedings-of-spie/9778/977838/Scanner-baseliner-monitoring-and-control-in-high-volume-manufacturing/10.1117/12.2218162.full
- Overlay and focus stability control for 28 nm nodes, SPIE 7971 79711M: https://medicalimaging.spiedigitallibrary.org/conference-proceedings-of-spie/7971/79711M/Overlay-and-focus-stability-control-for-28-nm-nodes-on/10.1117/12.879055.full
- Mulkens, Overlay and EPE control strategies for 7nm (SPIE 9422 94221Q) and Patterning control strategies for minimum EPE in logic (SPIE 10145 1014505): https://ebooks.spiedigitallibrary.org/conference-proceedings-of-spie/10145/1014505/Patterning-control-strategies-for-minimum-edge-placement-error-in-logic/10.1117/12.2260155.full
- Immersion and dry scanner extensions for sub-10nm, SPIE 9426 942616: https://medicalimaging.spiedigitallibrary.org/conference-proceedings-of-spie/9426/942616/Immersion-and-dry-scanner-extensions-for-sub-10nm-production-nodes/10.1117/12.2087112.full
- Tabery et al., voltage-contrast EPE (ASML/Brion 2019, CTS fn 210): https://www.spiedigitallibrary.org/conference-proceedings-of-spie/10959/109591U/Voltage-contrast-edge-placement-estimation-for-overlay-CD-and-local/10.1117/12.2516613.full
- Schmitt-Weaver, real-time machine-learning overlay (CTS fn 205, source of "ASML OPO below 5 nm at 16/14nm"): https://proceedings.spiedigitallibrary.org/conference-proceedings-of-spie/9050/90501S/Overlay-improvements-using-a-real-time-machine-learning-algorithm/10.1117/12.2046914.full
- Layout-independent leveling on NXT:1980Di (level sensor): https://astronomicaltelescopes.spiedigitallibrary.org/conference-proceedings-of-spie/10147/101471A/Layout-independent-leveling-LIL-on-NXT-1980Di-immersion-scanners-for/10.1117/12.2259794.full
- Research and development of thermal aberration in 193nm lithography exposure system, SPIE 9283 928314: https://astronomicaltelescopes.spiedigitallibrary.org/conference-proceedings-of-spie/9283/928314/Research-development-of-thermal-aberration-in-193nm-lithography-exposure-system/10.1117/12.2069700.full
- Acta Optica Sinica thermal-aberration PDFs (robots-blocked for WebFetch): https://www.researching.cn/ArticlePdf/m00006/2014/34/8/0811001.pdf and .../2015/35/10/1011003.pdf
- Chinese Optics 2021, "Budget analysis of focus control in advanced lithography (I) - optical path": https://www.chineseoptics.net.cn/en/article/doi/10.37188/CO.2021-0033 (full text not in fetch; part II may cover wafer-side)
- HCPE run-to-run overlay control, SPIE 9424 94241V: https://electronicimaging.spiedigitallibrary.org/conference-proceedings-of-spie/9424/94241V/HVM-capabilities-of-CPE-run-to-run-overlay-control/10.1117/12.2190852.full
- Overlay error statistics for multiple-exposure patterning, JM3 18(2) 021202 (labelled Open Access): https://www.spiedigitallibrary.org/journals/journal-of-micro-nanolithography-mems-and-moems/volume-18/issue-2/021202/Overlay-error-statistics-for-multiple-exposure-patterning/10.1117/1.JMM.18.2.021202.full
- Wiltshire et al., IBM, full ASMC 2011 paper (BaseLiner results): DOI 10.1109/ASMC.2011.5898173

Yields and fleet:
- FT original (Feb 2025, 40% Ascend yield), paywalled.
- Chosun Biz (9 Sept 2026; 8 Jul 2026), SemiAnalysis "China's CXMT" (Wang et al.), both cited by CTS fn 225: https://cbiz.chosun.com/svc/bulletin/bulletin_art.html?contid=2026070802326
- CSIS, Allen, March 2025 (20% 7nm yield, 85k wpm litho; B14 and Q1 W4-044 already hold it): https://csis-website-prod.s3.amazonaws.com/s3fs-public/2025-03/250307_Allen_AI_Race.pdf
- US House Select Committee, "Selling the Forges of the Future" (model-level 2021-24 shipments): not located.
- Reuters via The Standard on Huali Fab 6 7nm line (B14).
- Korea Herald on CXMT LPDDR5X: https://www.koreaherald.com/article/10829256 (not opened)
- SemiAnalysis KuCoin summaries on N+3 (opened via KuCoin; primary not opened): https://www.kucoin.com/news/flash/semianalysis-teardown-shows-smic-s-n-3-node-matches-intel-s-18a-in-metal-pitch

Cross-leads for R1 and R2 (opened, not recorded as R3 candidates):
- R1: Mack, Singh, Gstrein, "Modeling EPE performance of EUV and DSA multipatterning" (https://www.fractilia.com/s/SPIE-2024-Intel-Stochastics-and-EPE.pdf): failure threshold 0.1 ppb gives mu/sigma ~6.35; overlay process window 18 nm pitch EUV 2.5 nm vs DSA 4.0 nm; residual overlay 0.5 nm. Failure probability P ~ (sigma/(sqrt(2pi) mu)) exp(-mu^2/(2 sigma^2)).
- R1: imec arXiv 2312.09462: 48 nm pitch LELE M1, programmed overlay 0 to +-7.5 nm, CD prediction error ~1 nm.
- R2: SemiAnalysis via KuCoin (20 Jul 2026): N+3 min metal pitch 32.5 nm, ~113 MTr/mm2 vs TSMC N6 ~108; finest layers quadruple patterned; "lower yields" than N6, no number. TechInsights (11 Dec 2025 blog): N+3 confirmed in Kirin 9030, pitches not public; semiwiki piece infers SAQP; "With ArF immersion, we allow 80 nm distance between vias" is a design-rule assumption, not SMIC data.

## End summary

**What I found per node**
- 16/14nm (20nm): the ASML 2014 overlay-yield slide (cands 001, 002): <1% die-yield loss at 5 nm OPO vs ~4% at 6 nm, 100 mm2, 14 passes, plus rework 14% vs <1%. OPO roadmap (cands 003-005): 7 nm (28nm, NXT:1950i), <5 nm (20/16/14, NXT:1970Ci), <3.5 nm (10nm, NXT:1980Di), 2.5 nm (7nm, "NXT:next", 2017).
- 7nm generic: Mulkens "leading customers running 2 to 2.5 nm on-product overlay" (cand 007); 80 nm wafer DOF and 1.1 nm across-wafer CDU for 10nm metal LELELE (cand 006, simulated).
- DRAM: on-product overlay spec 2 to 3 nm at 19nm DRAM (cand 022). Fab feed-forward geometry grouping recovered 0.5 to 1 nm of 3.6 nm wafer-to-wafer variation (cand 023).
- SMIC N+2: reported yields 20% (2024, FT), ~40% (Feb 2025), 30% 910B wafer yield in Sept 2025 rising to 70% by 2027 at the earliest (Morgan Stanley), "below 50%" vs "above 50%" for Kirin 9000S in Sept 2023 (cands 008, 009, 024). CTS uses [30,40,50]% for 2100i and [18,32,45]% for 1980i.
- SMIC N+3: 30-40% (unnamed engineers, Feb 2024) (cand 013); nothing newer with a number.
- CXMT: HBM3 frontend 30-35%, stacking ~70%, all-in ~25% (cand 010); DDR5 80% claimed vs 10-20% expert estimate (cand 011). G3 18nm, G4 16nm-class, G5 15nm-class (cand 025).

**Conflicts**
1. CXMT DDR5 yield 80% claimed vs 10-20% (Businesskorea experts) vs ~20% (Korean media).
2. SMIC N+2: "<50%" (research firms) vs ">50%" (TechInsights Hutcheson), Sept 2023; 20% to 40% in 2024-25 (FT) vs 30% (Morgan Stanley, Sept 2025). These use undefined yield (die, wafer, or package), so they are not comparable without definitions.
3. OPO for 28nm: ASML 7 nm (2014) vs CTS 6.0 nm. 16/14nm: ASML <5 nm vs CTS 4.0. 7nm: ASML 2.5 nm vs CTS 3.0 (range 2.75-3.25).
4. NXT:2000i overlay: 1.4 nm (Bits&Chips, almost certainly single-machine) vs 2.5 nm cross-matching on-product (ASML page, W1-145).
5. Stated causes: reporters attribute low SMIC yield to DUV multi-patterning and lack of EUV, and to servicing limits (Notebookcheck/Reuters, May 2025). SemiAnalysis says front-end logic is not the binding constraint (HBM is). CSIS (via B14) says tools for etch, deposition, inspection and metrology, not lithography, bound SMIC. CXMT HBM3 low yield is attributed to TSV/bonding know-how. No source I opened attributes a yield number to scanner drift or loss of ASML service.

**Biggest gaps**
- No numeric drift-to-error mapping for lens Zernikes, dose, level sensor or reticle heating beyond Q1 and cands 015-018. The needed ASML/Zeiss papers are in SPIE, which was blocked. Only the metrology-frame thermal drift (1 nm per 5 min, 0.08 mK per 5 min) and simulated immersion heating (~1-7 nm focus for 0.1-0.18 K) are new.
- Fraction removed by a fab's own APC: no source gives it. Best available is 0.5-1 nm of 3.6 nm (14-28%) from one feed-forward step on DRAM (cand 023, derived) and ASML Baseliner descriptions (cand 027). A BaseLiner-class loop is built on ASML software.
- NXT focus uniformity, CDU and dose uniformity: ASML pages do not state them. Only 2010 NXT:1950i "CDU better than 1 nm" (cand 020).
- Measured OPO at 7nm DUV production (TSMC/Samsung/SMIC): only Mulkens' 2 to 2.5 nm statement; nothing SMIC-specific.
- Only two points exist for overlay vs yield (the 2014 slide). No yield-vs-focus data found.
- Which scanners SMIC advanced lines run: only CTS counts (via B14: 24 NXT:1980i + 7 NXT:2050i central) and SemiAnalysis "NXT:1980 ... even to certain SMIC facilities". Asia Times speculation about NXT:2000i for Kirin 9000S is unsourced.
- Most yield figures are reported without a definition (die, wafer sort, package), and none is tied to a litho mechanism.
