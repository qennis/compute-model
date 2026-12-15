# R2 verification (independent verifier, 2026-11-13)

Scope: `claims.csv` (32 sourced + 2 derived), `relet_analogs.csv`, `finance.csv`, the proposed rows and the three article lines
in `RELEASE.md`. Method: every quote re-checked as a whitespace/typography-normalised substring of the local evkit capture
(`evidence/evkit/store/<xx>/<cid>/payload.*`, HTML tags stripped independently of the researcher's `_text/` dumps); the
quoted fragments in `notes` checked the same way; numbers in `value/low/high` located in the capture; `finance.csv`
recomputed; `rasa_cost.py` re-run with the current and the proposed re-let lag. No re-fetches were needed. Scripts and
re-runs: `../_scratch/ver_R2/` (`check_quotes.py`, `ctx.py`, `rc_45.py`, `rc_35.py`).

## Summary

- 32/32 sourced quotes present in their captures (31 exact; R2-028 differs only by a stray space before a comma in the
  source HTML, "when you need it , with"). All capture URLs match the claim URLs, all HTTP 200.
- No grade needs lowering. One timing statement (R2-018 / analog 1c, "2-5 months") is wider than what the captures support
  (see below); it does not change the grade or the proposed row.
- `finance.csv` arithmetic reproduces exactly. The re-let change reproduces: US net loss year 1 $1.49bn -> $1.43bn
  (year 2 $1.49bn -> $1.46bn; the 5-95% range barely moves, 0.43-4.53 -> 0.41-4.38).
- Rows: 5 ACCEPT, 2 ADJUST (one is a naming fix, one is the FREED.md line, which should keep the 9-month tail).
- Article lines: 1 and 3 safe with small rewordings; line 2 needs two changes (the "one to six months" range drops the
  proposed 9-month tail, and "$1-2bn a year" is narrower than the estimate's own range).

## 1. Per-claim

| claim | quote in capture | numbers / context checked | verdict |
|---|---|---|---|
| R2-001 | yes (C-61ab434d33278474) | notes fragment present | PASS, A |
| R2-002 | yes | notes fragment ("As we plan to expand our operations in the APAC region ...") present | PASS, A |
| R2-003 | yes (C-b3ab1d0507952026) | | PASS, A |
| R2-004 | yes (C-6a3815f5c1fdf4a4) | House passage date 12 Jan 2026 is in the quote | PASS, A |
| R2-005 | yes | | PASS, A |
| R2-006 | yes (C-a88b7bc1709874f9) | | PASS, A |
| R2-007 | yes (C-ffaeb6eac85b3798) | column order confirmed: "Three Months Ended September 30, Nine Months Ended September 30, 2026 2025 2026 2025"; Customer A 24%, Customer B 30% in Q3 2026 -> 54% | PASS, A |
| R2-008 | yes | | PASS, A. The note's inference ("absence ... is evidence (C)") is correctly separated from the A-grade quote |
| R2-009 | yes (C-970c5f6e7a8df08a) | "$3.1 billion", "Ba2 ratings from Moody's and BB+ from Fitch", "SOFR + 4.50%", "Meaningfully oversubscribed" all present | PASS, A |
| R2-010 | yes (C-42338e09f22dea37) | "DDTL 4.0 priced at SOFR + 2.25%", "rated A3 by Moody's", two non-IG customers; second secondary (globaldatacenterhub, C-86df210162e41328) also has 2.25% and A3; 4.50 - 2.25 = 2.25 | PASS, C (two secondaries agree, but neither is the DDTL 4.0 primary; C is right) |
| R2-011 | yes (C-5ae2bca875658236) | | PASS, B |
| R2-012 | yes (C-e93307d2dafc87bc) | article dated 9 Jan 2026 in the URL; House vote 12 Jan per R2-004 | PASS, B |
| R2-013 | yes | | PASS, B |
| R2-014 | yes | "US$300mil"; "under discussion for at least four months" present | PASS, B |
| R2-015 | yes (C-f9448583fd0e64df) | speaker Vivian Wong, DC Byte; ByteDance / DayOne / Bridge sentence and "request a higher occupancy rate" present | PASS, B |
| R2-016 | yes (C-f64e89f4e98931de) | | PASS, B |
| R2-017 | yes (C-4c725f813ad8f6cd) | 6.6 / 2.8 = 2.36x, "more than double" holds | PASS, B |
| R2-018 | yes | 68.4 MW present. Timing: the same capture says the February memo followed the probe; the Star capture (C-e93307d2dafc87bc) dates the probe reports to December 2025 ("people familiar with the effort said in December"). So the supported lag is about 2-3 months from the probe reports to the memo; the "2-5 months" in RELEASE/relet_analogs stretches back to an autumn 2025 NYT report that is not captured (FMT only says Nvidia saw Megaspeed's servers at BDC "last fall"). Also "earmarked" capacity: part of it was energised (servers observed), part may have been a lease swap before energisation. | PASS, B. Note: state the lag as "about 2-3 months from the December probe reports (up to about 5 if dated from the first autumn reports)". Does not change the row |
| R2-019 | yes (C-0427e0faafbc6a17, final URL zenlayer.com/about/) | | PASS, B |
| R2-020 | yes (C-79d629a58c753b3c) | EdgeProp fragment "yet to disclose" is in C-b18415611286f14a, as the note says | PASS, C |
| R2-021 | yes (C-05863ddb90621669) | "2GW" present; DCD relays TD Cowen via Bloomberg | PASS, B |
| R2-022 | yes (C-40c1e098a63e0678) | "approximately 20-25% of Data Center revenue over the past few quarters" and the "did not have a meaningful impact ... additional demand from customers outside" sentence both present | PASS, A |
| R2-023 | yes (C-ee318f955141897a) | 27% sequential in the quote | PASS, A |
| R2-024 | yes (C-18ac2d0b49d67502) | $4.5bn in the quote | PASS, A |
| R2-025 | yes (C-e06accff18625a1b) | "$2.00 ... December 9, 2025", "$2.20 ... January 6, 2026", "$8/hr in early 2024 to the $1.50-$3.00/hr range by late 2025" all present | PASS, B |
| R2-026 | yes (C-9a1563cd90f8d6fd) | "$2.47 trough by April 8 -- about 6% in a week", "recovered most of the way back, closing April at $2.59", "$2.75 in early June, up 12.7%", "commitments of weeks or months" all present. Note the dip was a "post-GTC softening in demand", so the three-week recovery measures price re-clearing, not a freed cluster being re-let | PASS, B |
| R2-027 | yes (C-59dca7ab9cd2a89b) | 2.88/2.00 = +44%; H200 "$2.70 at the start of May to $3.09 on 27 July" (R2 text says "May-Jul", fine); Jassy "2027 is largely sold out" present | PASS, C |
| R2-028 | yes, modulo a space before the comma in the source | the same paragraph gives "shortage ($8/hr) to oversupplied ($2/hr)" | PASS, C |
| R2-029 | yes (C-0227328a9af87a38) | 200/860 = 0.233 -> 0.23 upper bound | PASS, C |
| R2-030 | yes (C-030e2565161d2562) | | PASS, C |
| R2-031 | yes (C-b6d614c86f658795) | "38,000 GPUs dedicated to ETH mining"; "$1 million in revenue ... on 500 GPUs for a whole year" present | PASS, C |
| R2-032 | yes (C-68a8108aaf70bb6e) | | PASS, B |
| R2-D01 | derived | dependencies as stated; 1.49 -> 1.43 reproduced (`rc_35.py`) | PASS, C |
| R2-D02 | derived | `finance.csv` reproduces to the printed digits: debt at risk 2.2 / 8.79 / 31.42 $bn, cost 0.022 / 0.176 / 0.942 $bn a year. Pool shares 0.20/0.31/0.44 are the 5/50/95% of `a_us_share_of_gross` in `rasa_cost.csv` (0.201/0.313/0.441), times the 1.1 / 1.5 / 2.4M average pool | PASS, D |

Grade changes: none.

Minor: `_scratch/R2/rc_tmp.py` has `relet_m = tri(1.0, 3.0, 6.0)` (gives $1.25bn), not the proposed 1/3.5/9; the 1.43 in
RELEASE.md is nonetheless correct for 1/3.5/9 (re-run here).

## 2. Per-row

| row | current | proposed | verdict | reason |
|---|---|---|---|---|
| `rasa_cost.py` `relet_m` | tri 1 / 4.5 / 9 | 1 / 3.5 / 9 | ACCEPT (grade C) | Moves the central only, tails unchanged. Range rule: a central move needs a primary or two independent A/B sources. Here: Nvidia 10-Q/8-K (A, primary; chips not clusters), Bloomberg on BDC (B), Silicon Data (B). Three independent A/B sources all point below 4.5 months; the analogs are indirect, so C stays. Effect on the dollar result reproduced ($1.49bn -> $1.43bn year 1; $1.49bn -> $1.46bn year 2) |
| `rasa_cost.py` `disc` | tri 0 / 0.10 / 0.30 | keep | ACCEPT | no A/B evidence either way beyond price direction |
| `rasa_cost.py` `strand` | tri 0.02 / 0.08 / 0.30 | keep | ACCEPT | H20 (A) supports a non-zero floor; the Merge analog is correctly not used for the centre |
| `finance_cost_us` (new separate estimate) | none | 0.02 / 0.18 / 0.9 $bn a year | ACCEPT as D, with the labelling below | Arithmetic reproduces. Keep it labelled as stacked corners, not percentiles, and keep the two caveats in RELEASE.md: (i) it overlaps the net revenue loss and must not be added to it; (ii) the 225 bp anchor is an IG-vs-non-IG customer gap, not a measured China-tenant premium. Suggest adding a third: the debt at risk uses the whole US-operated Chinese-tenant pool for a full year, but re-let capacity is re-priced only if refinanced, so the high corner is generous |
| `nonfab.rented.runoff_gf_prob` (hillclimb_v3) | 0.1 / 0.3 / 0.5 | keep | ACCEPT | no new evidence; the practitioner note was not found, and Nscale's wording (A) reads toward termination risk |
| `nonfab.rented.growth_q` (model) | PERT -0.05 / 0.05 / 0.12 | keep, flag for review | ADJUST (naming only) | The default config reads `nonfab.rented.growth_q_near` (-0.05 / 0.03 / 0.10, 2027) and `growth_q_late` (-0.10 / 0 / 0.08) under `model.nonfab_growth two_phase`; `growth_q` is read only under the single-phase variant (params/china_conversion.csv row note). Put the flag on `growth_q_near` (and `growth_q_late`), values unchanged. The finding (the chill predates the rule and already sits in the baseline) is supported by R2-012/013 (B) and is a widen-or-keep situation, so nothing moves |
| FREED.md "Time to re-lease" line | "lag of about 1-2 quarters" (C) | "1-6 months, central about a quarter" | ADJUST to "1-9 months, central about a quarter (weeks to two quarters in a short market; up to about three quarters in a glut)", C | The proposed wording drops the 9-month tail that `relet_m` keeps. The two must agree. Log the before-range in the note per CONVENTIONS.md |

## 3. Article lines

1. **Safe with two small changes.** "When the October 2023 rule cut off roughly a fifth to a quarter of Nvidia's data-centre
   sales, other buyers more than made up the gap within a quarter" is supported by R2-022/023 (A). For the BDC sentence,
   write: "When a Malaysian operator dropped a tenant the US suspected of chip smuggling, it told its lenders in February 2026
   that all 68 MW had been re-let, within months of the probe becoming public." Reasons: the drop may have happened in late
   2025, not "in 2026"; the re-let is known from a lender memo reported by Bloomberg, not from the operator publicly; and
   "suspected of chip smuggling" should be attributed to the US probe (Nvidia's own inquiry found no evidence of diversion,
   per the same Star capture).
2. **Reword.** (a) "H100 rents have risen about 40% since December 2025": supported ($2.00 -> $2.75 by early June is +37.5%
   on the B source; +44% to October on the C relay). Say "roughly 40%". (b) "freed clusters should find new tenants in
   roughly one to six months" drops the tail the row keeps; write "in roughly one to six months in a market this tight, and
   up to about nine months if the market turns to glut". (c) "US firms would still forgo something like $1-2bn a year" is
   narrower than the estimate's own 90% range (1.5, 0.4-4.5); write "something like $1.5bn a year, with a plausible range
   of roughly $0.5bn to $4.5bn" or at minimum "on the order of $1-2bn a year, with a wide range either side". (d) The H20
   sentence is safe ($4.5bn charge, A).
3. **Safe with one change.** "bankers at global lenders were backing away" and "at least one Western bank declined" are
   supported (B); write the decline as "declined to finance a Malaysian data-centre operator over a China link" (the capture
   does not say the loan was for remote access). The last sentence is an inference from two data points (DDTL 5.0
   oversubscribed, A; BDC seeking a larger loan after the swap, B); soften to "so far the chill shows up in new capacity
   built for Chinese tenants abroad, which is the bill's target, not in financing for the US build-out".

Also safe to use from this block: "the chill predates the House vote" (9 Jan article vs 12 Jan vote, both in captures); the
225 bp IG-vs-non-IG spread gap at CoreWeave (A for 4.50, C for 2.25, say "about 225 bp apart" and attribute the 2.25 to
reporting); "neocloud capacity is rented on commitments of weeks or months and freed capacity clears at the weekly rate"
(B, vendor blog, attribute to Silicon Data).
