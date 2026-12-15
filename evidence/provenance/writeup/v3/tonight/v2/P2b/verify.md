# P2b verification (independent verifier, different model from the researcher)

Date 2026-11-13. Inputs checked: `BOARD.md`, `claims.csv` (47 claims), `ai_board_rows.csv`, `optics_rows_moved.csv`,
`../_scratch/P2b/board_estimate.py`. Scratch: `../_scratch/ver_P2b/` (`check_quotes.py`, `ctx.py`, re-extracted texts in `_text/`).
No researcher file was edited. No re-fetch was needed (every cited capture is in the evkit store); Bright Data 0.

## Method

1. Each claim's `capture_id` was re-extracted from `evidence/evkit/store` with `pipeline.evkit.extract` (not the researcher's
   `_text/` dumps) and the quote searched after NFKC + whitespace + quote-mark normalisation. Capture URL compared with the claim URL.
2. The "same page" facts the notes and BOARD.md lean on were grepped in context.
3. Arithmetic and conversions recomputed by hand; `board_estimate.py` re-run and varied.
4. Rows judged against `params/west.csv` (base rows) and `retaliation_gaps/MODEL_PLAN.md` (the `.v4` twins), under the range rule
   in `CONVENTIONS.md` sec. 2 (narrow or move the central only on A/B evidence; otherwise widen-only union, handoff central as mode).
5. Cited repo evidence rows read: P4S-057 (B), B10-076 (A), TD-020 (A), P4S-028 (B), P4S-042 (B). All say what the researcher says.
6. Precondition re-checked: `runs/p6-423ef162465e/config.yaml` line 27 `west_subtier: false`, line 28 `west_mode: sites`. Holds.

## 1. Per-claim results

Quote check: 46 of 47 quotes found verbatim in their captures; 5 claims are derived (no capture). The one script miss (O13) is a PDF
line break inside the Chinese string ("相关 | 两用"); the text is there in full, so it PASSES.

| claim | result | notes |
|---|---|---|
| P2b-B01 | PASS (B) | Quote in C-35d8f6a3a74ed174; same sentence in C-791246081a7f542f. The "7th / 1.7% in 2024" in BOARD.md table 1a is NOT in any capture (SCMP 403); it must not go in the article. Market is "AI and high-performance computing PCB", per the company's prospectus citing Frost & Sullivan: a self-reported ranking, not an independent one. B holds for the figure as reported by Reuters; label it "by the company's prospectus". |
| P2b-B02 | PASS (B) | 74% of HK proceeds to mainland capacity. |
| P2b-B03 | PASS (C) | Tiger Brokers aggregator; ">60%" is an expectation, not a result. "Tier 1" and "H-series ... GB200 certification the following year" confirmed on page. |
| P2b-B04 | PASS (C) | One analyst voice (Pepperstone via AFP). |
| P2b-B05 | PASS (C) | 36% by HQ, 43 of top 100; Taiwan 29.7%; >18-layer boards >80% growth all confirmed. TechNews relaying Prismark: C is right (single secondary). |
| P2b-B06 | PASS (C) | Names and translation correct. |
| P2b-B07 | PASS (B) | 5.06bn, 22.4%, 5.4%, 12.3% SEA, ~1% local, 6.09bn (+20.4%) all on page. 6.09/5.06 = +20.4% checks. |
| P2b-B08 | PASS (B) | "driven primarily by ... Taiwanese- and Chinese-invested manufacturers". |
| P2b-B09 | PASS (B) | 166,500 from 117,400 m2; "construction period extended to 24 from 12 months"; "just over three million sqm in 2024": 166,500/3.0m = 5.5%, "about 5%" fine. |
| P2b-B10 | PASS (B) | CNY 4.3bn = USD 609.5m is the source's own conversion (7.05). |
| P2b-B11 | PASS (C) | Quote is the ramp sentence; ">95 projects" confirmed on page. May 2025 to 30 Jun 2026 = 13 months: checks. |
| P2b-B12 | PASS (C) | Self-media relay of a Goldman visit. CCL "大多來自中國大陸", cost 10-20% above mainland, confirmed. C is the ceiling; correct. |
| P2b-B13 | PASS (C) | 46% / <20% local; "local material supply (35%)" confirmed. |
| P2b-B14 | PASS (C) | "mass production in the second half of 2027" and "Sampling ... first quarter" confirmed. Aggregator: C. |
| P2b-B15 | PASS (C) | KGI note: 1.8mn sheets/month Kunshan + Zhongshan by 1H28; "first CCL maker ... M9"; "Tight supply ... 2028F" confirmed. One broker note: C. |
| P2b-B16 | PASS (B) | TrendForce citing Nikkei; Shengyi M9 "certified for NVIDIA's Rubin" is via 21jingji (C), as flagged. |
| P2b-B17 | PASS (C) | "controls roughly 90%", mid-2027, "second half of 2027 at the earliest" confirmed. Note the quote says Nittobo is "tripling" Fukushima; B18's 3.6x is the group FY2029 target (prior plan 3x by FY2028): consistent, not the same number. |
| P2b-B18 | PASS (B) | 3.6x FY2025 by FY2029; July 2027 shipping; 供不應求 / 滿載 confirmed. TechNews citing company results + Nikkei: B acceptable. |
| P2b-B19 | PASS (B) | |
| P2b-B20 | PASS (C) | 45/30/10-15 confirmed; whole-company capacity. The "~60% AI-PSU share" is uncaptured and correctly kept out of the claim. |
| P2b-B21 | PASS (C) | |
| P2b-B22 | PASS (C) | Jan 2022; old, flagged. |
| P2b-B23 | PASS (C) | "roughly three years"; "roughly 40%" confirmed. Blog source: C. |
| P2b-B24 | PASS (C) | SEMCO Korea/Philippines/Tianjin; "nearing 100 percent" confirmed. |
| P2b-B25 | PASS-with-correction (B) | Quote and JPY 1 trillion confirmed. The source title in claims.csv says "$5.7 billion"; Evertiq's headline and text say **EUR 5.7 billion** (about EUR, not USD). Fix the title/notes; the value (JPY 1,000bn) is unaffected. |
| P2b-B26 | PASS (C) | 33% (2025) -> 53% (2026) -> ~60% (2027) confirmed. Note the quote names Cooler Master, AVC, BOYD, Auras (general market); the "four Vera Rubin suppliers" is B27. |
| P2b-B27 | PASS (C) | T.Media profile; plants in Taiwan, China, Germany, Malaysia, US confirmed. |
| P2b-B28 | PASS (A for what Lingyi says of itself) | "in bulk", "RVL/AVL" confirmed. No share. |
| P2b-D01 | PASS as D, range to widen (see row) | Arithmetic: ownership tier 0.25-0.45 rests on B01 (B) plus an uncaptured WUS revenue figure; the location top (0.75) on P4S-057 (B, all PCB, not AI boards). The low of 0.3 is not supported by any captured number: without WUS the captured ownership share is ~0.14 plus unquantified Shennan/Avary/Kinwong/Dynamic. Widen low to 0.2. |
| P2b-D02 | PASS (D) | Depth as `retal.TC.depth.parts` 0.15/0.4/0.75 (MODEL_PLAN.md line 149) confirmed. Premise (no PCB/CCL control listing exists) is an absence finding; fine as D. |
| P2b-D03 | PASS-with-grade-change: C -> **D** | All four inputs (B03, B11, B12, B14) are C, and the 6-12-month second-source figure is BS-1's own D. Arithmetic on C does not make C under the repo scale ("C: one secondary source, or arithmetic on A/B"). Range comment under `resp_lag_q`. |
| P2b-D04 | PASS-with-grade-change: C -> **D** | Inputs B04 (C), B15 (C), B17 (C), B18 (B), B21 (C); only one B. Same reason. |
| P2b-D05 | PASS (C) | B09 (B), B18 (B), P4S-028 (B) plus D03: two independent B sources on timing; C holds. |
| P2b-O01 | PASS (A) | Quote in the 10-Q (C-351395516f83ab96). Context confirmed: "we can reasonably expect that export permits to ship our indium phosphide substrates to the U.S. will eventually be granted"; "InP export permits represent the most significant challenge we currently face"; GaAs: "no permits for the export of gallium arsenide to the U.S. have yet been approved"; initial InP permits (11 Jun 2025) were for Europe and Japan. The "North America ~2% of 2025 revenue" in the notes could not be confirmed from the extracted table (garbled); keep it out of prose. **Wording:** the filing does not say "zero InP permits to the US" in those words; it says US permits are expected "eventually" and lists a backlog. |
| P2b-O02 | PASS (A) | $73.4m, +54% q/q, +162% y/y confirmed. |
| P2b-O03 | PASS (A) | RMB 1,912,350,000 (~US$285m) to RMB 3,668,639,053 (~US$545m) confirmed; source's own conversions (6.71-6.73). |
| P2b-O04 | PASS (A) | 82% DC+Comms; $2.37B (+56% y/y pro forma, +50% reported) confirmed in ex 99.1 and 99.2. |
| P2b-O05 | PASS (A) | $1.26bn vs $533.8m confirmed. That is +136% y/y. |
| P2b-O06 | PASS (A) | ~330,000/month; >500,000 800G/1.6T by end-2026; >1m by end-2027 confirmed. |
| P2b-O07 | PASS (A) | $1,474.5m vs $978.1m = +50.8% ("+51%" fine); PRC-investment sentence confirmed. |
| P2b-O08 | PASS (B) | CNY 27.769bn, +171.83% y/y, ~+25% q/q confirmed. CNY 27.8bn at 7.0-7.2 = US$3.86-3.97bn; "about $3.9bn" fine. Coherent 2.37 + Lumentum 1.26 = 3.63 < 3.86: "larger than both together" holds at any rate under 7.65. Prices stable and 2028 guidance confirmed. |
| P2b-O09 | PASS (B) | |
| P2b-O10 | PASS (B) | 109.40亿 = CNY 10.94bn, +80.30% y/y confirmed; flood sentence confirmed. |
| P2b-O11 | PASS (C) | |
| P2b-O12 | PASS (C) | $1,400 -> $5,000, "+250%", summit sentence confirmed. Blog citing DigiTimes: C. |
| P2b-O13 | PASS (A) | Full MOFCOM text in the HK TID circular PDF: suspension of Ann. 2024 No. 46 art. 2 "自即日起至2026年11月27日". Script miss was a PDF line break only. |
| P2b-O14 | PASS (A) | Ann. 2025 No. 21 (16 US entities), 2 more months from 10 Nov 2026, eighth-round consensus: confirmed. |

Other checks on BOARD.md text:
- "Victory Giant ... went from 2% to 14% in a year" (table 1a, implication column): rests on the uncaptured 2024 figure. Drop or capture.
- "WUS ... 2025 revenue about CNY 19bn" is marked search-only. Fine as marked; not for the article.
- Section 2 claim "none of this moves the R4 optics estimate by more than its own spread": the moved rows are not inputs of
  `optics_estimate.py` (it reads E.* rows), so the sentence is a judgement, not a recomputation. It is plausible; say so.

## 2. Arithmetic and the separate estimate

- `board_estimate.py` re-run: R4 1.63 [0.82-3.06], TC 0.14 [0.04-0.37]: matches BOARD.md (1.6 [0.8-3.1], 0.14 [0.04-0.37]).
- Hand central: share 0.5 x reach 0.75 = 0.375; stock 1.5 months; R 15: lost 2.45 months; x (1 - 0.1) x 0.8 = 1.76. Consistent.
- "Same arithmetic as optics": the loss formula is identical, but the draws are PERT (beta) here and triangular in
  `optics_estimate.py`. With triangular draws the board R4 is 1.70 [0.79-3.33]. Immaterial; say "same loss arithmetic, PERT draws".
- `essential` is 0.5/0.8/1.0 for boards against 0.2/0.6/1.0 for optics. The reason given (a rack without boards does not ship) is
  fair, but it is D and it is where a third of the gap to optics comes from: with optics' essential the board median is
  1.22 [0.54-2.54]. BOARD.md should state this sensitivity.
- With this verifier's row adjustments (share 0.2/0.5/0.8, R top 36 months, outbid as proposed) the median is 1.69 [0.75-3.43];
  with electronics' outbid 0/0.3/1 kept it is 1.11 [0.41-2.48]. So "about one to three months, central around 1.5" is robust to
  the row changes below; "central 1.6" is a point to avoid in prose.
- The overlap caveat (boards and optics do not add; combined at least max, at most sum) is correct.

## 3. Proposed rows

### 3a. New input `ai_board` (no prior rows of its own; the relevant prior is `west.electronics.*`, which this input is carved out of,
with a `.v4` twin of `west.electronics.dc_share` proposed to avoid double counting)

| row | proposed | verdict | value | reason |
|---|---|---|---|---|
| west.ai_board.china_share | 0.3/0.5/0.75 (D) | ADJUST | **0.2/0.5/0.8** | Low 0.3 unsupported by captured numbers (see D01); top 0.8 = electronics' top (location ban on Taiwanese plants in China, P4S-057 B). Central 0.5 kept as mode. |
| west.ai_board.lever / q / e | Z / 1 / 0 | ACCEPT | | as optics_parts. |
| west.ai_board.stock_months | 0.5/1.5/3 (D) | ACCEPT | 0.5/1.5/3 | Narrower than electronics 0.5/2/6, but the prior's own note (P4S-042) says "PCB stocks are weeks; MLCC lead times 20+ weeks": the 6 came from MLCCs, which this input excludes. Supported by the prior's evidence, not by new C/D. |
| west.ai_board.supply_own | 0.7/0.85/1.05 (C) | ADJUST | **0.45/0.85/1.2** | Evidence B04/B15/B17/B21 are C, B18 B: one B. The prior row (`west.electronics.supply_own` 0.45/0.7/1.2) was itself set on AI-grade laminate shortage evidence. Widen-only union, mode 0.85. Grade D (D04). |
| west.ai_board.supply_ratio0 | 0.6/1.2/1.8 | ACCEPT | | placeholder, as electronics. |
| west.ai_board.supply_growth | 0.03/0.06/0.11 (C) | ADJUST | **0.02/0.06/0.11** | Central up and top up on two independent B sources (B07 TPCA +20%/yr Thailand; B09/B10 Yicai; B18 Nittobo 3.6x by FY2029): allowed. Keep the prior low 0.02 (union). |
| west.ai_board.sub_cover | 0/0.3/0.6 (D) | ADJUST | **0/0.3/1** | D; union with electronics 0/0.5/1, mode 0.3. |
| west.ai_board.sub_start_yr | 2027 | ACCEPT | | |
| west.ai_board.sub_end_yr | 2028/2029/2032 (C) | ADJUST | **2028/2029/2033** | Top narrowed on C (D05 is C, but the 2032 top is a judgement); keep the prior top. |
| west.ai_board.dc_share | 0.6/0.8/0.95 (C) | ACCEPT | 0.6/0.8/0.95 | Definitional for an AI-specific input; the 0.6 low allows switch/telecom high-layer boards (B03 page: WUS "AI, HPC and switch"). |
| west.ai_board.outbid | 0/0.1/0.3 (D) | ADJUST | **0/0.3/1** (keep electronics) | The argument "no other buyers to outbid" is already carried by `dc_share`. `outbid` is the share of other buyers' remaining supply data centres can take; for the 20% of high-layer boards that go to switches/telecom, AI buyers can outbid (2018 MLCC precedent). Narrowing on D not allowed either way. |
| west.ai_board.alpha | 0/0.3/1 | ACCEPT | | placeholder. |
| west.ai_board.resp_lag_q | 2/4/7 (C) | ADJUST | **2/4/12** | D03 is D (all-C inputs). Also the top is too low on its own evidence: a new Thai plant is a 24-month build (B09, B) plus certification (B12) plus a 13+-month ramp (B11) = 10+ quarters. Union with electronics 2/6/12, mode 4. |
| west.ai_board.reroute | 0/0.15/0.4 (D) | ADJUST | **0/0.15/0.8** | D; union with electronics 0/0.4/0.8, mode 0.15 (under an order to parents, offshore Chinese-owned plants are inside the order, so a lower mode is defensible). |
| west.ai_board.design_out | 0/0.05/0.2 (D) | ACCEPT | 0/0.05/0.2 | New row, no prior; a board redesign to another maker is substitution, not design-out. Flag D placeholder. |
| west.ai_board.design_lag_q | 4/6/10 (D) | ADJUST | **4/6/12** | New row; top aligned with resp_lag_q's union top (same qualification clock). D placeholder. |
| west.ai_board.soften_full_q | 4/8/12 (C) | ADJUST | **4/8/16** | Evidence C/D; union with electronics 5/10/16, mode 8. |
| west.ai_board.pre_cut | 0/0.02/0.1 (D) | ACCEPT | 0/0.02/0.1 | No PCB/CCL/glass-cloth listing found; supported absence. |

The `.v4` twin `west.electronics.dc_share.v4` 0.05/0.2/0.4 is needed when `ai_board` is on (otherwise AI boards are counted
twice). It is a redefinition (electronics ex-AI boards), not a narrowing, so the range rule does not bite; ACCEPT as D.
TC depth for `ai_board` from `retal.TC.depth.parts`' quantile: ACCEPT (TC applies only if boards/CCL are listed; today none are).

### 3b. Optics rows moved (priors: `params/west.csv` for `west.inp.*`; `MODEL_PLAN.md` lines 126-127 for the `.v4` twins)

| row | from | proposed | verdict | value | reason |
|---|---|---|---|---|---|
| west.optics_module.supply_own.v4 | 0.5/0.85/1.1 | 0.5/0.8/1.0 (C) | ADJUST | **0.5/0.8/1.1** | Top narrowed on O09/O10 (B, two Chinese makers' input tightness) plus O03 (A, "demand outpacing supply" for InP, not modules). The two B sources are about parts tightness in Q3, not module capacity over the horizon; and Innolight's +25% q/q (O08) shows capacity is still growing fast. Central move to 0.8 taken as mode; keep the top. |
| west.optics_module.sub_cover.v4 | 0/0.2/1 | 0/0.2/0.6 (D) | REJECT | 0/0.2/1 | D; the existing twin is already the widen-only union of the analyst's 0/0.2/0.5. Narrowing it again on D is the same move the rule stopped the first time. |
| west.inp.china_share | 0.1/0.4/0.95 | 0.2/0.5/0.95 (D) | ADJUST | **0.1/0.5/0.95** | O02/O03 are A for AXT's growth and Tongmei's China expansion, but they measure one firm, not the West's effective share; the researcher grades the row D. Central 0.5 as mode; low stays 0.1. |
| west.inp.supply_own | 0.4/0.85/1.2 | 0.4/0.8/1.0 (C) | ADJUST | **0.4/0.8/1.2** | O03 (A) is an issuer's statement while raising money; O11/O12 are C. Mode 0.8; keep the top. |
| west.inp.pre_cut | 0/0.2/0.9 | unchanged | ACCEPT | | Confirmed by the 12 Nov 10-Q (A). |

## 4. Article lines

Verdicts on BOARD.md sec. 4, with safe wording.

1. **Reword.** "Nvidia-grade AI circuit boards" overstates B01: the ranking is in AI-and-HPC PCBs, from the company's own
   prospectus citing Frost & Sullivan. "putting three-quarters of its new money" should be "of its Hong Kong listing proceeds".
   "run on Chinese laminate" should be hedged: B12 is a C relay for one firm; the A support is B10-076 (60% of Thailand's
   copper-clad laminate imports from China in 2025).
   Safe: *Moving AI hardware out of China has moved factories, not ownership. The largest maker of circuit boards for AI and
   high-performance computing, by its own listing prospectus, is a Chinese firm that held about 14% of that market in the first half
   of 2025 and is putting about three-quarters of its Hong Kong listing proceeds into plants in mainland China. Thailand's new
   board capacity is mostly Taiwanese- and Chinese-invested, and about 60% of the laminate Thailand imports comes from China.*
2. **Reword slightly.** Keep the range, drop the point.
   Safe: *If Beijing ordered its board makers to stop supplying the US build-out, our rough separate estimate (not the model) is a
   delay of roughly one to three months by year two. It overlaps with the optics delay rather than adding to it: a server lacking
   either does not ship.*
3. **Reword.** "no other buyers to outbid" is too strong (switch and telecom boards share the lines); "six to eighteen months" is
   C/D; "controlled by one Japanese firm" needs "about 90%" (C).
   Safe: *Money helps less here than for commodities. Qualified AI boards have few other buyers to outbid, industry accounts put a
   new board or laminate supplier at six to eighteen months of qualification, and the specialty glass cloth that non-Chinese board
   makers would need is itself short: one Japanese firm makes about nine-tenths of it, and its new plant does not ship until
   mid-2027.*
4. **Reword.** "Chinese makers growing at least as fast as Western ones" fails for Eoptolink (+80% y/y) against Lumentum (+136%
   y/y); it holds for Innolight (+172%) against Coherent (+50-56%) and Lumentum. "still shows no InP export permits to the US" is an
   inference from "eventually" plus a backlog; say what the filing says.
   Safe: *In optics, the third-quarter numbers show the largest Chinese maker, Innolight, growing faster than either Coherent or
   Lumentum. AXT's filing of 12 November still describes US export permits for its indium phosphide wafers as something it expects
   "eventually", with a backlog of unpermitted orders. The suspension of Beijing's ban on gallium, germanium and antimony exports to
   the United States runs out on 27 November unless it is renewed.*

Lines that are safe as written: none verbatim; all four are safe in the forms above.

## 5. Summary

- Quotes: 47/47 PASS (one script miss explained by a PDF line break). One transcription error in a source title (B25: EUR, not USD).
- Grades: two derived claims lowered C -> D (D03, D04: arithmetic on C-grade inputs). All sourced grades hold.
- Arithmetic: all conversions and the 20,000-draw estimate reproduce. The board `essential` (0.5/0.8/1) is the soft spot; report the
  1.2-month sensitivity.
- Rows: of 20 `ai_board` rows, 10 ACCEPT, 10 ADJUST (widen-only unions with `west.electronics`; `outbid` returned to the prior).
  Of 5 optics rows, 1 ACCEPT (pre_cut), 3 ADJUST (mode moves, tops kept), 1 REJECT (`sub_cover.v4` narrowing on D).
- Article: all four lines need rewording as above (self-reported ranking, "few" not "no" other buyers, Innolight not "Chinese
  makers", AXT "eventually" not "no permits").
