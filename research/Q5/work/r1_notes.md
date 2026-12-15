# R1 notes: concession record and censoring-aware timing (Q5, MATCH Act)

Date of work: 2026-10-15. Files: `r1_candidates.jsonl` (51 candidates), `r1_episodes.csv` (31 episodes), `scripts/r1_survival.py`, `r1_survival.csv`, `r1_survival.png`, extracted text in `sources/r1_*.txt` (plus `E01_*.txt`, `E02_*.txt`, which were saved before I renamed my helper and lack the `r1_` prefix).

## 1. Method and conventions
- Episode = a US (or allied) measure aimed at China that faced pressure to soften. `trigger_date` = start of the pressure (Chinese retaliation, a negotiation explicitly linked, or start of lobbying/litigation). The trigger type differs across rows (see column `trigger_type`); for tit-for-tat countermeasures (E10, E31) the trigger is the date the US measure was imposed because that measure was itself the countermeasure.
- Fold date = first official, public commitment to soften (not necessarily the effective date). Alternative dates are in `notes` (ZTE 53 vs 89 days; H200 39 vs 77; Affiliates 23 vs 32).
- `outcome`: `fold`, `partial fold` (counted as a fold event in the primary KM run; strict sensitivity treats it as censored at its fold date), `no fold` (pressure ended or measure was superseded by a stricter one, with a censor date) and `censored` (still open at 2026-10-15). In the KM both `no fold` and `censored` are right-censored.
- Each notes cell starts with a tag `[KM in]` or `[KM out: reason]`. Out of KM: E02 and E19 (legislative attempts, not executive folds), E05 and E24 (design softening written into the measure), E16 (no defined trigger), E20 (no identified pressure or implementation record), E30 (pre-enactment lobbying scale-back; sensitivity only).
- KM implemented in `scripts/r1_survival.py` (pure python/numpy/matplotlib), linear Greenwood 95% interval, bootstrap 4000 resamples for the main groups. Ever-fold share is given crude (events/n) and KM (1 - S at the end).
- Groups: (a) US all, (b) all incl. allies, (c) statute-like, (d) heavy retaliation/negotiation (pressure = heavy and trigger_type retaliation or negotiation; H20, TikTok and AI Diffusion are heavy but not in (d) because their trigger type is lobbying or domestic politics).

## 2. KM results (script output)
```
KM time-to-fold, days from trigger. Quantile = days until that share has folded (None = not reached).
group                                    n  ev |    q25    med    q75 | S(90) S(180) S(365) | ever(crude) ever(KM) | max-follow-of-censored
a_US_all                                20  12 |     30     53   None | 0.50  0.38  0.38  | 0.60        0.62      | 430
b_all_incl_allies                       24  13 |     35     97   None | 0.54  0.44  0.44  | 0.54        0.56      | 430
c_statute_like                           4   2 |      1     30   None | 0.50  0.50  0.50  | 0.50        0.50      | 350
d_heavy_retal_all                       10   8 |     23     36     53 | 0.20  0.20  0.20  | 0.80        0.80      | 341
d_heavy_retal_US                         8   7 |     21     35     44 | 0.12  0.12  0.12  | 0.88        0.88      | 341
s1_US_strict(partial=censored)          20  10 |     35    122   None | 0.58  0.44  0.44  | 0.50        0.56      | 430
s2_US_plus_E30                          21  13 |     30     53   None | 0.48  0.36  0.36  | 0.62        0.64      | 430
s3_US_busan_dedup(-E13,-E23)            18  10 |     36     97   None | 0.56  0.42  0.42  | 0.56        0.58      | 430
s4_US_dedup(-E13,-E23,-E31)             17   9 |     39    122   None | 0.59  0.45  0.45  | 0.53        0.55      | 430
s5_US_no_countermeasure(-E10,-E31)      18  10 |     30     97   None | 0.56  0.42  0.42  | 0.56        0.58      | 430
s6_US_moderate_or_heavy                 18  12 |     30     44   None | 0.44  0.30  0.30  | 0.67        0.70      | 430
s7_all_excl_E27                         23  13 |     35     97   None | 0.52  0.42  0.42  | 0.57        0.58      | 430
s8_US_strict_dedup                      17   8 |     39    122   None | 0.64  0.49  0.49  | 0.47        0.51      | 430
s9_US_drop_unobserved_E18,E22,E25       17  12 |     30     44   None | 0.41  0.26  0.26  | 0.71        0.74      | 367

Bootstrap (4000 resamples, percentile 2.5/97.5):
a_US_all                 median CI [35, 122] (median not reached in 13% of resamples) | ever-fold(KM) CI [0.40, 0.84] | P(fold<=90d) CI [0.30, 0.70]
b_all_incl_allies        median CI [36, 122] (median not reached in 28% of resamples) | ever-fold(KM) CI [0.34, 0.77] | P(fold<=90d) CI [0.25, 0.67]
d_heavy_retal_all        median CI [21, 53] (median not reached in 1% of resamples) | ever-fold(KM) CI [0.50, 1.00] | P(fold<=90d) CI [0.50, 1.00]

US fold times (days, events only): [1, 18, 21, 23, 30, 35, 36, 39, 44, 53, 97, 122] median 35.5
US censored times: [90, 106, 170, 297, 341, 350, 367, 430]

wrote r1_survival.csv, r1_survival.png
```
Reading: 12 events among 20 US episodes. All 12 folds happen by day 122 (median of the events 35.5 days; 10 of 12 by day 53). No episode folds after day 122, and 8 US episodes are censored at 90 to 430 days. The curve therefore plateaus at S = 0.38 (ever-fold 0.60 crude / 0.62 KM, bootstrap 0.40 to 0.84). With heavy retaliation or a linked negotiation the plateau is lower (S = 0.12 to 0.20; ever-fold 0.80 to 0.88, bootstrap lower bound 0.50) and the median is 35 to 36 days. Statute-like (n = 4) is too small to read (2 folds, 1 and 30 days; 2 censored at 297 and 350 days).

Caveats on the numbers.
1. Selection: episodes were found by looking for known concessions and non-folds; heavy-pressure non-folds that did not become news are under-represented. The ever-fold shares are conditional on the episode having been identified.
2. Correlation: E12, E13 and E23 share one Busan package; E10 and E31 are one 2 to 3 July 2025 de-escalation. Independent events are nearer 9 to 10 than 12. Dedup runs (s3, s4, s8) put the median at 97 to 122 days and ever-fold at 0.51 to 0.58.
3. Trigger heterogeneity: some triggers are Chinese retaliation, some are domestic lobbying. Group (d) is the cleanest comparison for the model's "truce collapse" branch.
4. Light-pressure censored rows (E22, E25, E28, E29) have long exposure time but little pressure; removing the least-observed rows (s9) lowers the plateau to 0.26; removing light-pressure rows (s6) gives 0.30.
5. Several censor dates are judgements: E04 (2020-08-13), E28 (2023-10-31).

## 3. Findings that matter for the model
1. Timing is front-loaded. US folds in the record come 1 to 53 days after the trigger in 10 of 12 cases; the two slow ones are lobbying cases (H20, 97 days; AI Diffusion, 122 days). The heavy-retaliation median is about 5 weeks (CI 21 to 53 days). Folds are packaged with a Chinese concession or summit date (ZTE: Xi talks; Osaka 29 Jun 2019; framework 27 Jun 2025; Busan 30 Oct 2025).
2. Probability of a fold given heavy retaliation or a linked negotiation: about 0.8 to 0.9 (7 of 8 US, 8 of 10 incl. allies), but the exceptions matter: the Oct 2022, Oct 2023 and Dec 2024 chip/SME rules held through 106, 367 and 341 days of Chinese mineral retaliation (E06 to E08).
3. What folds is chosen by the executive. Folds were of peripheral or reversible instruments (H20 and H200 licences, EDA/ethane, jet engines, affiliates rule, port fees, TikTok, Entity List additions), not of the core SME, HBM and licence-denial rules. During the truce BIS still tightened by other channels ("is-informed" letters on Hua Hong, April 2026; the 1260H list published 8 Jun 2026 after a 115-day delay).
4. Form of softening: non-enforcement, suspension and licence approvals of rules left on the books, not repeal. TikTok (five EOs, 74 to 89 days apart), AI Diffusion (non-enforced 15 May 2025, never replaced), the Affiliates stay (1 year), the Entity List freeze (over 100 approved names unpublished). This makes folds fast and reversible: the Huawei softening was reversed within 321 days.
5. Depth when folds occur: 0.85 to 1.0 on the specific instrument for ZTE, H20, EDA/ethane, jet engines, Affiliates, port fees, TikTok (with side conditions: penalties, 15% or 25% payments), but 0.05 to 0.4 for Huawei 2019 (no licences actually granted by 19 Aug 2019), 0.3 to 0.8 for H200 (volume cap, conditions, and Beijing blocking imports) and 0 to 1 for Nexperia (order suspended, court trustee kept). AI Diffusion: 0 for China, 1 for third countries.
6. Statute-like cases: Congress tried to bind the executive twice (ZTE reinstatement, 18 Jun to 20 Jul 2018 = 32 days; GAIN AI, stripped about 7 Dec 2025) and lost both. Statutes the executive controls the trigger of (TikTok, Sec. 889 with its waiver) were non-enforced or waived within 1 and about 30 days. Statutes with a default-on mechanism and no waiver (DJI Sec. 1709; UFLPA) did not fold in 297 and 350 days, and the executive even exceeded the statute (FCC listed all foreign UAS one day before the deadline).
7. Allies did not follow US folds on substance. No Dutch or Japanese easing of SME controls in any episode (NL 2023 to 2025: no easing found; Japan under 335 days of heavy Chinese pressure after the Takaichi remark: none). The one ally fold, the Dutch Nexperia order suspension (19 Nov 2025), came 46 days after China's export ban and 9 days after the US Affiliates stay took effect. It suspended the instrument and kept the court measures. Ally lag after a US fold: 9 to 19 days (n = 1).
8. Open clocks at 15 Oct 2026: the Affiliates stay lapses 10 Nov 2026 unless BIS acts; the truce extension to 10 Jan 2027 was announced on 23/24 Sep 2026 but no Federal Register notice was found; the port-fee suspension also runs to 10 Nov 2026. These are live tests of whether a second fold (extension) follows the first.
9. The pre-enactment scale-back of the MATCH Act itself (2 to 16 Apr 2026, 14 days; cryo-etch countrywide curbs dropped, servicing denial policy dropped) is a softening under lobbying before any retaliation; it is kept out of the KM.

## 4. Conflicts between sources
- EDA/ethane withdrawal: B3 and B18 put it at 9 to 10 Jun 2025 (London). Reuters (via The Standard HK and Yahoo, 2/3 Jul 2025) shows the lift on Wednesday 2 Jul 2025, five days after MOFCOM confirmed the framework (Fri 27 Jun). I used 2 Jul. GE/COMAC licences restarted Thu 3 Jul 2025 (Reuters).
- Truce extension announcement: Crowell (30 Sep) says 24 Sep 2026; another source 23 Sep (time zone). Used 23/24 Sep.
- Nvidia H20 "green light": candidate 013 carries 14 Jul 2025 (Fool); AFP gives Nvidia's statement on Tuesday 15 Jul. Used 15 Jul.
- Senate NDAA ZTE vote date 18 Jun 2018 is inferred from a 19 Jun article (Engadget); verify.
- Original Sec. 889 waiver day not in the opened source; 13 Aug 2020 effective date is recall.

## 5. Search log (about 40 searches)
Hits (opened and recorded): Baker McKenzie and NPR (ZTE); Husch Blackwell, Wiley (Huawei); Haynes Boone (FDPR); Nvidia 8-K, NPR, AFP, Fool (H20); Reuters/The Standard (EDA/ethane); Covington, Implicator (H200 rule, stall); Federal Register API for rule dates (87 FR 62186, 88 FR 73424, 89 FR 96790, 90 FR 4544, 90 FR 47201, 90 FR 50857, EO 14166/14258/14310/14350/14352, 91 FR 35189); Holland and Knight (port fees); Covington (AI Diffusion non-enforcement); Bloomberg via Taipei Times, TechCrunch, Mayer Brown (1260H); PilieroMazza (Sec. 889); Reuters via MarketScreener (MATCH scale-back); CALT, KPMG (DJI, UFLPA); Reuters 18 Jun 2026 (Entity List freeze); Federal Register (VEU 29 Aug 2025); TrendForce 29 Apr 2026 (Hua Hong); Reuters via Yahoo 3 Jul 2025 (GE/COMAC); GlobalData via Yahoo 21 Nov 2025 (Nexperia).
Dead ends and blocked: tipranks (permission denied); businesstoday.com.my (Cloudflare "Just a moment", not bypassed); Federal Register `.txt` navigation and one public-inspection PDF (empty text; worked around with the FR API JSON); Digitimes 20 May 2026 (paywalled); Blackwell/B30A 2026 search returned only snippets (not opened); Nexperia status after Sept 2026 not found; A800/H800 search returned Nvidia 8-Ks and law-firm memos not opened (dates used instead from Federal Register).
Tabs: I created two tabs (174387320 and 174387332), both closed at the end. WebFetch was not used for any recorded candidate; fetch method for all candidates is Chrome verbatim or local prior-work file (flagged in `fetch_method`).

## 6. Snippet-only leads (not recorded as candidates)
- Business Today (Malaysia), 30 Dec 2025 annual licences for Samsung/SK hynix fabs (VEU replacement): https://www.businesstoday.com.my (Cloudflare; snippet only).
- Mexico Business News: "Nvidia develops B30A GPU for China" https://mexicobusiness.news/cloudanddata/news/nvidia-develops-b30a-gpu-china-amid-us-export-limits (snippet).
- SEC 8-Ks, Nvidia, 17 and 23 Oct 2023 (A800/H800 closure): https://www.sec.gov/Archives/edgar/data/1045810/000104581023000217/nvda-20231017.htm (search result; not opened).
- Yicai/others on GE-COMAC and Boeing deliveries resuming: https://www2.yicaiglobal.com/news/trade-breakthrough-boeing-deliveries-and-us-aircraft-parts-exports-to-china-resume-sources-say
- Bits and Chips, Nexperia Wingtech control dispute: https://bits-chips.com/article/wingtech-pushes-nexperia-to-hand-back-control/
- Metaculus and Polymarket belong to R3.

## 7. Gaps
- Blackwell/B30A status for Jun to Oct 2026 (E18 is censored on thin evidence).
- H20 after August 2025: whether licences were actually issued and used.
- Huawei: actual licence grants 2019 to 2020; Chinese retaliation threats in May 2020; the Aug 2020 tightening (recall).
- Exact start of the Entity List freeze and whether additions paused under UFLPA.
- AI Diffusion: whether any rescission document exists (FR title search found none).
- Micron CAC ban date (21 May 2023, recall) and the exact imposition dates of the EDA/ethane/jet-engine letters (late May 2025).
- Nexperia order after about 30 Sep 2026; Dutch Jan/Apr 2025 and Japan Jan/May 2025 additions (kept, not sourced here); Korea not covered.
- Sec. 889 exact waiver day; outbound-investment statute implementation (E20); CHIPS Act guardrails and ICTS rules not examined.
- Nuclear equipment licence suspensions: lift not confirmed.
