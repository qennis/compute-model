# HW verify: independent check of HARDWARE.md, claims.csv, comtrade_shares.csv

Verifier: Fable 5.1 (not the researcher's model), 2026-11-13. Scratch: `../_scratch/ver_HW/` (`check.py` re-reads every
capture and recomputes every Comtrade share from the captured JSON; `check_out.txt` is its output; `capture_log_ct*.txt`
are the verifier's own captures). Rules kept: no researcher file edited except this one; Python -I; no sign-in; no Bright
Data; the only re-fetches were UN Comtrade public-preview URLs through evkit's http tier (0 credits).

## 0. Summary

- **47 claims: 47 PASS on quote presence.** Every quote is a substring of its evkit capture (15 Comtrade quotes are
  verbatim JSON fragments of the captured payload; the three TDnet PDFs match after whitespace normalisation, which is
  the CJK extractor's spacing, not a text difference). Every capture's URL equals the claim's URL and returned 200.
- **Arithmetic: all 15 Comtrade shares reproduce to three decimals** from the captured JSON (partner netWgt over the sum
  of partner netWgt; partner primaryValue over the world record). Partner sums match the world records. HW-022 (−9.1%),
  HW-040 (63/190), HW-042 (71,000/290,000), HW-048 (0.847) and HW-050's sum all recompute.
- **Grades: 45 hold as given; 2 adjusted.** HW-021 is A as text but is weaker evidence for `stock_months` than the
  note implies (it is an inventory-cost statement, see below). HW-010 stays A with the researcher's own caveat, which
  the verifier has now partly discharged (section 3).
- **Rows: 7 ACCEPT, 5 ADJUST, 0 REJECT** (table in section 4). The adjustments are range-rule cases: three narrowings
  rest on grade C/D or single-B evidence and take the widen-only union instead; one high end (InP pre_cut 0.9) is the
  live US case and must stay; one high end (HF 0.95) is contradicted by Japan's 0.97.
- **Article lines: 1 safe with two word changes, 3 need rewording** (section 5). The overclaims are "far higher prices",
  "Japan's first new non-Chinese plant", "its largest maker", "Japanese chokepoints" for ABF substrates.

## 1. Per-claim verdicts

Method: `check.py` strips tags/scripts from HTML, extracts PDF text with `pipeline.evkit.extract`, normalises
whitespace, and tests the quote as a substring (and, for the PDFs, with all whitespace removed). The verifier then read
the surrounding text of every non-Comtrade quote (printed in `check_out.txt`).

| Claim | Grade | Verdict | Notes |
|---|---|---|---|
| HW-001 | A | PASS | Taiwan 2024 HF: 0.853 by weight, 0.760 by value; recomputed. Top partners (China 76%, Mexico 10%, Japan 9%, US 5%) recomputed. |
| HW-002 | A | PASS | Korea 2024 HF: 0.769 / 0.745; recomputed. Canada's netWgt is flagged estimated in the record (immaterial). |
| HW-003 | A | PASS | Korea 2025 HF: 0.772 / 0.755; recomputed. Agrees with B10-119's earlier pull (76% by value). |
| HW-004 | A | PASS | Japan 2025 HF: 0.974 / 0.970; recomputed. |
| HW-009 | A | PASS | Korea 2024 W powder: 752.2 t of 852.0 t = 0.883; by value 0.939; recomputed. |
| HW-010 | A | PASS (caveat partly discharged) | Korea 2025 W powder: China absent from 14 partner records; total 104.6 t, world record 2.52 M USD. The world record (partnerCode 0) is quoted, correctly, since there is no China record. Section 3 checks the neighbouring HS lines. |
| HW-011 | A | PASS | Japan 2024 W powder 0.725 / 0.751; recomputed. |
| HW-012 | A | PASS | Japan 2025 W powder 0.540 / 0.555; Chinese tonnage 154.7 -> 139.1 t; recomputed. |
| HW-013 | A | PASS | Taiwan 2024 W powder 0.610 / 0.485 on 38.3 t; recomputed. Immaterial volume, as the note says. |
| HW-014 | A | PASS | US 2025 W powder 0.103 / 0.100; recomputed. |
| HW-015 | A | PASS | Japan 2025 unwrought W 0.978 / 0.954 on 921.8 t; recomputed. 2024 was 689.4 t, 100% Chinese (researcher's scratch file, consistent). |
| HW-016 | A | PASS | Japan 2025 GeO2 0.918 / 0.643; recomputed. |
| HW-017 | A | PASS | US 2025 GeO2 0.396 / 0.180; recomputed. |
| HW-018 | A | PASS | Korea 2025 rare gases, Qatar 0.593 / 0.550; recomputed. Note the Qatar record has qty 0 with qtyUnitCode −1 and netWgt 1,375 t; the weight share is on netWgt, fine. |
| HW-019 | A | PASS | Taiwan 2024 rare gases, Qatar 0.728 / 0.690; recomputed. qty is flagged estimated; netWgt is not. |
| HW-020 | A | PASS | Kanto Denka interim tanshin: WF6 "販売数量は減少したものの価格修正効果により...増収". Context confirms it sits under ②精密化学品事業部門; segment sales +55.2% also present. No sentence about a production stop anywhere in the filing (searched 生産停止/中止/終了). |
| HW-021 | A | PASS-with-grade-change for the use made of it | Quote present, filing A. But the sentence is about inventory *cost* ("inventory purchased before the raw-material price surge" lifted profit; the effect fades from Q3). Tungsten prices surged through 2025 (HW-028: APT 331 -> 675 USD/mtu), so "pre-surge" stock need not be pre-January-2026 stock, and the statement does not say the feed was unavailable. As support for `west.tungsten.stock_months` ("6-8 months on pre-cut stock") it is grade C (an inference), not A. The row proposal is "no change", so nothing turns on it, but the HARDWARE.md sentence "ran on pre-surge stock until about September 2026, roughly 6-8 months after the January cut" should be softened. |
| HW-022 | A | PASS | Central Glass 12 Nov notice. Recomputed from the 補足情報 table in the capture: 電子材料事業 37,400 -> 34,000, △3,400, △9.1%. The product is not named; the researcher says so. |
| HW-023 | A | PASS | Central Glass 16 Sep notice: 無水フッ酸製造設備の新設 / 最大助成額 約176億円 / 認定日 2026年9月16日; "今後具体的な検討を進めてまいります" (no capacity, no date) confirmed in context. |
| HW-024 | C | PASS | The Guru, 15 Jun 2026: quote present; "15일 글로벌 산업계에 따르면" (one outlet relaying "global industry"). 25% of world WF6 and 2,000-2,200 of 8,000-9,000 t also present. C is right. |
| HW-025 | C | PASS | Same article, "알려졌다" (reportedly). C is right. |
| HW-026 | B | PASS | CMJ relaying a MetalMiner report: 278.22 / 74.43 = 3.738, consistent with "3.74-fold". 1.24 average Sep 2021-Jun 2025 present. B (press relaying a price report) is right. |
| HW-027 | B | PASS | Same article, quote present. |
| HW-028 | A | PASS | USGS MCS 2026 tungsten; already RWM-022. The claim note's "$675/mtu = $67.5/kg WO3 basis" is per kg of WO3 content, while CMJ's $278/kg is per kg of APT (about 88.5% WO3), so the "about four times" comparison mixes bases; it is roughly 4-4.7x either way. Note only. |
| HW-029 | B | PASS | Korea Times: quote present; commissioning certificate 17 Sep 2026. The GTP/Plansee offtake is from an uncaptured search result and is marked so. |
| HW-030 | B | PASS | TrendForce relaying TheElec; quote present; Hormuz attribution in the next sentence. |
| HW-031 | C | PASS | XenoSpectrum (16 Jul 2026) relaying Economic Daily News; quote present. |
| HW-032 | A | PASS | AXT 10-Q filed 12 Nov 2026: quote present twice (risk factors and MD&A). The filing never says "no US InP permits" in those words; "will eventually be granted" plus "we still cannot predict when a permit application will be reviewed and approved" is the basis, and it is a fair reading. |
| HW-033 | A | PASS | Quote present; "initial export permits ... to resume shipping indium phosphide substrates to certain customers in Europe and Japan" present in the same passage (permit date 11 Jun 2025 is in the earlier 10-Qs the row already cites). |
| HW-034 | A | PASS | Quote present; "dual use" context confirmed. |
| HW-035 | A | PASS | 8-K Ex. 99.1: quote present. "Capacity more than doubled" is a fair reading of "commitment to double ... not only have we surpassed that goal". |
| HW-036 | B | PASS | TrendForce, dated 2026-06-16 (claims.csv has "2026"; add the day). Relays Reuters. The Sumitomo/AXT split (40/35) is uncaptured and marked so. |
| HW-037 | A | PASS | USGS MCS 2026 gallium; quote present. |
| HW-038 | A | PASS | Same page; quote present. |
| HW-039 | A | PASS | USGS MCS 2026 indium; quote present; US import sources Korea 25%, Japan 22%, China 12% confirmed. |
| HW-040 | A | PASS | USGS helium table: Qatar 2025 = 63, world (rounded) 190, China 3. 63/190 = 0.332; 3/190 = 0.016. Recomputed. |
| HW-041 | B | PASS | AP via WTOP; Fitch's 65%; TSMC "no significant impact" in the same article. |
| HW-042 | A | PASS | USGS tin table: China 71,000 of world 290,000 (2025e) = 0.245. Recomputed. |
| HW-043 | A | PASS | USGS quartz: quote present; the note correctly separates cultured crystal from HPQ. |
| HW-044 | A | PASS | USGS bismuth: quote present. |
| HW-045 | A | PASS | USGS fluorspar: quote present; already RWM-024. |
| HW-046 | B | PASS | Tom's Hardware (relaying a Yuanta analyst): quote present; "mid-2027" present. |
| HW-047 | B | PASS | Counterpoint summary page: quote present. B is generous for a vendor's report blurb; C would also be defensible. Kept B since it is a named research house, and nothing in the model reads it. |
| HW-048 | C | PASS | 1 − (0 + 139.09) / (752.21 + 154.66) = 0.8466. Recomputed from the four captures. |
| HW-049 | C | PASS as a derivation | Inputs are HW-001/003/004 (A) and HW-030/031 (B/C). The verifier's reading of the range is in section 4 (high end). |
| HW-050 | D | PASS as a derivation | DRAM 0.25-0.35 x HBM 0.2-0.3 = 0.05-0.105; logic 0.2-0.3 x 0.05-0.15 = 0.01-0.045; sum 0.06-0.15. The segment split of WF6 is unsourced; D is right. |
| HW-051 | C | PASS as a derivation | Rests on one B source plus an uncaptured newsletter split. See section 4 for why it cannot narrow the row. |

## 2. Cross-checks against the register

- The "now" values in HARDWARE.md match `params/west.csv` for every row named (hf.china_share 0.48/0.8/0.95;
  soften_full_q 2/6/12; hf.stock_months 1/2/6; tungsten.china_share 0.1/0.4/0.95; tungsten.pre_cut 0.1/0.45/0.9;
  tungsten.dc_share 0.01/0.05/0.2; tungsten.outbid 0/0.3/1; tungsten.stock_months 1/4/12; sub_end_yr 2028/2029/2033;
  inp.china_share 0.1/0.4/0.95; inp.pre_cut 0/0.2/0.9; inp.dc_share 0.2/0.4/0.9; gallium.pre_cut 0.15/0.5/0.97;
  germanium.china_share 0.23/0.4/0.9; germanium.dc_share 0.1/0.25/0.5).
- F05 (fab.md): Chinese tungsten powder to Japan was zero for Feb-Apr 2026 (B), three months, not a standing cut.
  F09/F12: Central Glass kept supplying and raised guidance; no chip output cut. HW-020/022 agree with F09.
- N1-021 / N1-025 (block N1, A): Ann. 2025 No. 72 suspends Ann. 2024 No. 46 para. 2 until 27 Nov 2026; the 9 Nov
  extension (Ann. 2026 No. 58) lists Nos. 55-58, 61, 62 and not 72. HARDWARE.md's reading is right. The
  `west.gallium.pre_cut` note cites "Ann. 46 para. 2" and HW cites "Ann. 72": both are correct (72 suspends 46 §2);
  worth one clause in the note so a reader does not see a conflict.
- RWFI-004 (China's WF6 exports Jan-Jul 2026 +39.1% y/y) supports the researcher's reason for keeping
  `tungsten.pre_cut`'s central below 0.85.
- The existing `west.tungsten.stock_months` note says Japan's WF6 makers "ran about five months on stock before
  stopping on 1 Jul 2026". HW-020 (A) shows Kanto Denka sold WF6 through September 2026 at lower volume. The note
  needs correcting whether or not the values change (census-correction rule: a note, not a value).

## 3. The HW-010 reclassification check (verifier's own work)

The researcher asked for a check that Korea's zero Chinese tungsten powder in 2025 is a cut and not a move to another
HS line. KITA/KCS monthly data need a sign-in, so the verifier instead pulled the neighbouring Comtrade lines for Korea
(evkit http tier; capture ids below; three first attempts hit HTTP 429 and were retried with spacing; every captured figure matches the researcher's scratch JSON for the same line).

| Korea imports, HS | 2024 total / Chinese | 2025 total / Chinese | Capture (2024; 2025) |
|---|---|---|---|
| 8101.10 tungsten powder | 852 t / 752 t (0.88) | 105 t / 0 t (0.00) | HW-009; HW-010 |
| 8101.94 unwrought tungsten | 114 t / 112 t (0.98) | 45 t / 40 t (0.90) | C-817f81f2e384cf3e; C-ee5ea2238ff73ce5 |
| 8101.99 other tungsten articles | 104 t / 61 t (0.59) | 122 t / 67 t (0.55) | C-7989dba391b82425; C-bdef5e269c9ac215 |
| 2826.19 other fluorides (includes WF6) | 9,991 t / 2,451 t (0.25) | 9,838 t / 2,447 t (0.25) | C-5d2b3119893af067; C-e09ef0c963cdd6b7 |
| 2841.80 tungstates (APT) | 44 t / 34 t | 37 t / 26 t | researcher's scratch JSON only |
| 2529.22 acid-grade fluorspar | 1,332 t / 1,318 t (0.99) | 1,187 t / 1,174 t (0.99) | researcher's scratch (2024); C-7a32ad8518aa3a82 (2025) |

Findings:
- Chinese tungsten metal into Korea across 8101.10/.94/.99 fell from about 925 t to about 107 t (−88%). No line in
  chapter 81 absorbed the powder. Chinese "other fluorides" (the line that would carry WF6) did not rise. So HW-010 is
  a cut in Korea's customs returns, not a reclassification among these lines. Not checked: 8101.97 tungsten scrap and
  2849.90 carbides (rate-limited; neither is a WF6 feed).
- A residual puzzle the article should not paper over: Korea's WF6 makers (SK Specialty, Foosung) kept supplying in
  2026 at +70-90% prices (HW-025, C) on 2025 tungsten-metal imports of only about 270 t from all origins. That implies
  stocks, scrap, or a feed route outside these lines. It does not change the customs fact; it does mean "none in 2025"
  should be stated as a customs fact, not as "Korea had no Chinese tungsten".
- Korea's acid-grade fluorspar imports are about 1.2-1.3 kt a year against 113-114 kt of HF imports, so the domestic
  fluorspar-to-AHF route that set `west.hf.china_share`'s 0.48 low end (FIX-011, B10-119) is immaterial in volume. This
  is A evidence for raising that low end (section 4). Taiwan's acid-grade fluorspar imports 2024: 3,558 t, 96% Chinese
  (C-2d36aa79a5464575), against 49.8 kt of HF imports.

## 4. Per-row verdicts

Rule applied (CONVENTIONS.md §2): narrow or move a central only on a primary source or two independent A/B secondary
sources; otherwise widen or keep. For a handoff that narrows on C/D evidence, the register takes the widen-only union
of the prior and proposed ranges with the proposed central as PERT mode (`handoff_range apply`). The verdicts below
state the values that rule yields.

| Row | Current | Proposed | Verdict | Values to apply | Reason |
|---|---|---|---|---|---|
| `west.hf.china_share` | 0.48 / 0.8 / 0.95 (D) | 0.65 / 0.80 / 0.92 (C) | **ADJUST** | **0.65 / 0.80 / 0.95**, grade C | Low end: three A customs records (0.745-0.853 for Taiwan and Korea), plus Korea's fluorspar route shown immaterial (section 3), support 0.65 as the floor; the 0.48 scenario is not live. High end: Japan's own HF imports are 0.97 Chinese (HW-004, A) and Japan supplies 15% of Korea's HF and the Japanese specialty-gas chain; the high end cannot drop below Japan's figure. Keep 0.95. Central 0.80 sits between the weight and value shares of the three records. |
| `west.hf.soften_full_q` | 2 / 6 / 12 (C) | 2 / 8 / 16 (C) | **ACCEPT** | 2 / 8 / 16, grade C | Widening always carries. The central move 6 -> 8 rests on HW-023 (A, qualitative: a certified plan with no capacity or date) and F15 (C); under the handoff rule the proposed central becomes the mode of the union either way. fab.md's earlier proposal (4 / 8 / 12, C) has the same central. |
| `west.hf.stock_months` | 1 / 2 / 6 (D) | no change | **ACCEPT** | unchanged | Nothing found; HW-041's "several months of inventory" is helium, not HF. |
| `west.tungsten.china_share` | 0.1 / 0.4 / 0.95 (C) | 0.3 / 0.6 / 0.95 (C) | **ACCEPT** | 0.3 / 0.6 / 0.95, grade C | Narrowing of the low end on A customs: pre-control Chinese shares of the WF6 makers' feed were 0.73-0.88 (powder) and 0.98-1.00 (unwrought) in Korea and Japan (HW-009, HW-011, HW-015, C-817f81f2e384cf3e). The 0.1 low came from the US mix (HW-014), which does not feed the fabs that make US AI chips. Central 0.6 leaves room for Taiwan's unknown WF6 origin (HS 2826.19 mixes fluorides) and for tooling tungsten. |
| `west.tungsten.pre_cut` | 0.1 / 0.45 / 0.9 (C) | 0.3 / 0.65 / 0.95 (C) | **ACCEPT** | 0.3 / 0.65 / 0.95, grade C | Low end on A/B: Korea's Chinese powder to zero (A), Japan zero for Feb-Apr 2026 (F05, B), China's controlled tungsten exports −42% in 2025 (B4, B). High end widens. Central 0.65 is below the 0.85 Korea+Japan powder figure because Chinese WF6 exports keep rising (RWFI-004) and Japan's 2025 unwrought tungsten rose. Note the product china_share x (1 − pre_cut) is 0.22 before and 0.21 after, as the researcher says (recomputed). |
| `west.tungsten.dc_share` | 0.01 / 0.05 / 0.2 (none) | 0.03 / 0.08 / 0.2 (D) | **ADJUST** | **0.01 / 0.08 / 0.2**, grade D | HW-050 is D (the WF6 segment split is unsourced); only F33 (B) is A/B and it gives one factor. Narrowing the low end on D is not allowed; the union keeps 0.01 and takes 0.08 as the mode. |
| `west.tungsten.outbid` | 0 / 0.3 / 1 (none) | values kept, grade C | **ADJUST** | 0 / 0.3 / 1, **grade D** | The three claims show that outbidding happened (volume down, price up, no AI-chip output lost) but none measures the share recovered; the central 0.3 remains a judgement. C would say the central has a source. Cite HW-020/025/026 in the note as qualitative support. If the register's grade is computed from attached evidence rather than stated, attach them as "consistent-with" so they do not lift the grade (D-HC-65). |
| `west.tungsten.stock_months` | 1 / 4 / 12 (C) | no change | **ACCEPT** | unchanged; correct the note | HW-021 is weaker than "A support" (section 1). The existing note's "before stopping on 1 Jul 2026" is contradicted by HW-020 and must be corrected. |
| `west.tungsten.sub_end_yr` | 2028 / 2029 / 2033 (C) | no change | **ACCEPT** | unchanged | HW-029 (B) consistent. |
| `west.inp.china_share` | 0.1 / 0.4 / 0.95 (C) | 0.2 / 0.35 / 0.5 (C) | **ADJUST** | **0.1 / 0.4 / 0.95** (no change), grade C; add HW-036/039 to the note | The narrowing rests on one B source (HW-036: AXT + Sumitomo "nearly 80%") plus an uncaptured newsletter split; that is one secondary source, not two, so it cannot narrow. The row is defined "sub-tier included": China refines 70% of the world's indium (HW-039, A) and indium is under the same Ann. 10, so non-Chinese substrate makers' exposure pushes the effective share above AXT's substrate share, which is why 0.5 is not a defensible cap. If the phase prompt applies the handoff union mechanically it gets 0.1 / 0.35 / 0.95; the verifier prefers keeping 0.4 as the central because 0.35 is the substrate-only figure. |
| `west.inp.pre_cut` | 0 / 0.2 / 0.9 (A) | 0.05 / 0.2 / 0.6 | **ADJUST** | **0.05 / 0.2 / 0.9**, grade A | Low end 0 -> 0.05 on A (HW-033: permits flow but a backlog of orders awaits permits; HW-032: no US permits). High end: the US-bound slice is fully withheld as of 12 Nov 2026 (HW-032, A) and the model has no US/ally split, so the case in which the relevant buyers are US-based is pre_cut near 1. That case is live and A-evidenced; cutting the high end to 0.6 removes it. Keep 0.9. |
| `west.inp.dc_share` | 0.2 / 0.4 / 0.9 (none) | 0.3 / 0.55 / 0.85 (D) | **ADJUST** | **0.2 / 0.55 / 0.9**, grade D | Both ends narrowed on judgement (AXT's "driven by demand for InP" is A but qualitative, and does not give a share). Union with the proposed central as mode. |
| `west.gallium.*`, `west.germanium.*` | as registered | no change; timing note | **ACCEPT** | unchanged; add the Ann. 72 / 27 Nov 2026 clause to `west.gallium.pre_cut` and `west.germanium.pre_cut` notes | HW-016/017/034/037/038 consistent; N1-021/025 confirmed. |

## 5. Article lines

1. **Reword (two phrases).** Safe version: "Much of China's chip-materials lever has already been pulled. Korea's
   customs returns show its imports of Chinese tungsten powder going from about 750 tonnes in 2024 to zero in 2025, and
   China stopped tungsten powder to Japan for three months in early 2026. Yet Kanto Denka, one of Japan's two WF6
   makers, reported lower volumes but higher revenue through September 2026, and no loss of AI-chip output has been
   reported."
   - "none in 2025" -> "zero in Korea's customs returns" (section 3: a customs fact; Korea still took 40 t of Chinese
     unwrought tungsten).
   - "Japan's supply was cut in early 2026" -> the three-month zero (F05, B); nothing captured shows a standing cut.
   - "Japan's WF6 makers kept selling at ... far higher prices" -> only Kanto Denka's filing says volume down, revenue
     up; the price rise is not quantified there. The 70-90% figure is Korean makers and grade C.
2. **Reword (one phrase).** Safe version: "The deeper exposure is one Beijing has not touched: roughly three-quarters or
   more of the hydrogen fluoride imported by Taiwan and Korea, and 97% of Japan's, comes from China. Japan's answer, a
   new anhydrous-HF plant that won government certification and up to JPY 17.6bn of subsidy in September 2026, has no
   announced capacity or start date."
   - "Japan's first new non-Chinese plant" is unsupported: Japan already makes AHF from imported fluorspar (its
     fluorspar imports were 15-32 kt in 2024-25, 72% Chinese, researcher's scratch), and "first" is not in the filing.
   - "Beijing has not touched": correct as far as the record goes (fab.md F08/F17: no control on fluorspar, HF, WF6).
3. **Reword (one phrase).** Safe version: "Targeting by destination is already visible in AI optics. Twenty-one months
   after China listed indium phosphide, AXT, which makes all its substrates in China and is one of the two largest
   producers in the world, still ships under permit to Europe and Japan but had no permit for the United States as of
   November 2026."
   - "its largest maker": AXT and Sumitomo together are "nearly 80%" (HW-036, B); the split is uncaptured and the
     uncaptured figure puts Sumitomo ahead.
   - "Twenty-one months": 4 Feb 2025 to 12 Nov 2026, correct.
4. **Reword.** Safe version: "Some of the tightest packaging inputs for AI chips in 2026-27, the T-glass cloth that one
   Japanese firm supplies and the ABF substrates that are short until new plants open in 2027, are chokepoints China
   does not control."
   - "Japanese chokepoints" overclaims for ABF substrates: the film is Japanese (Ajinomoto) but the substrate makers are
     Taiwanese, Japanese and Korean, and HW-047 is about substrate capacity, not a Japanese firm.
   - "The tightest" is a judgement from two press items (B); "some of the tightest" is what they support.

Numbers in the lines that are safe as written: 750 t (752.2), zero (0), 97% (0.970-0.974), "three-quarters or more"
(0.745-0.853), JPY 17.6bn, 21 months, 2027.

## 6. Small corrections for the researcher's files (no action taken)

- claims.csv HW-036 `date`: 2026-06-16 (from the capture), not "2026".
- claims.csv HW-028 note: "$67.5/kg" is per kg WO3; CMJ's $278 is per kg APT. Say "roughly four times" without the
  per-kg equivalence, or convert both to one basis.
- HARDWARE.md 1.2 "Kanto Denka ran on pre-surge stock until about September 2026, roughly 6-8 months after the January
  cut (HW-021, A)": soften to "booked profit on inventory bought before the price surge through September 2026
  (HW-021, A); how many months of feed that was is not stated".
- HARDWARE.md 1.3 "AXT and Sumitomo make nearly 80%" is right; "its largest maker" appears only in the article line.
- Section 3's residual puzzle (Korean WF6 output in 2026 on about 270 t of imported tungsten metal in 2025) is worth a
  line in "What we could not find".
