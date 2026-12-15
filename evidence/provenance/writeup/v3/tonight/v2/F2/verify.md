# F2 verification (independent, other model)

Verifier: Claude (Fable 5.1), 13 Nov 2026. Scope: `CLIFF.md`, `h200.md`, `claims.csv` (34 rows), `h200_units.py`,
`h200_units_by_draw.csv`. Method: every quote re-matched against the local evkit capture (`evidence/evkit/store/<cid>/payload.html`,
tag-stripped, whitespace and curly quotes normalised, zero-width characters removed); no re-fetching was needed. `h200_units.py` re-run
with `.venv/bin/python -I` against run `p6-423ef162465e`; output byte-identical to the researcher's CSV. Model mechanics read from
`model/china.py` (lines 53-80, 1870-1945, 2195-2215) and `configs/toy.yaml`. Scripts and outputs in `_scratch/ver_F2/`
(`quote_check.py`, `h200_rerun.csv`). Nothing in the researcher's files was edited.

## 1. Claims

28 sourced claims: 28 quotes present in their captures (26 exact; 2 exact once invisible characters are removed, see below).
6 derived claims: arithmetic reproduced. Grade changes: 2 (F2-020, F2-024 B to C). No FAIL.

| Claim | Quote in capture | Grade | Verdict | Notes |
|---|---|---|---|---|
| F2-001 | exact (C-ec5ea0677e115917, AJOT, 200, robots allowed) | C | PASS | Two anonymous sources, wire via relay; "about 600,000" is the only figure, no second report. Keep "as reported". |
| F2-002 | exact | C | PASS | One source. |
| F2-003 | exact | C | PASS | Relay (Reuters) of a relay (The Information). C is generous but within the block's scheme; do not print as a fact, only "reported". |
| F2-004 | exact | C | PASS | |
| F2-005 | exact (C-b3ab1d0507952026, SEC 10-Q) | A | PASS | Context confirmed in the capture: "such sales were restricted by the PRC government", "$0.4 billion charge ... for excess inventory and purchase obligations" (first half FY2027), "less than 1% of Data Center revenue in our most recent quarter". |
| F2-006 | exact | A | PASS | |
| F2-007 | exact (C-57f6a5750c40343a) | B | PASS | Capture also confirms: critical-minerals waivers to 10 Jan 2027; port-fee suspension to 10 Jan 2027 (transport ministry); $60bn reciprocal-cut package. |
| F2-008 | exact | B | PASS | 10 Nov 2026 is a Tuesday; two months from it is about 10 Jan 2027 (F2-009 "starting Tuesday"). Arithmetic holds. |
| F2-009 | exact (C-32a0906458ced7d3, Xinhua via BRI portal) | B | PASS | |
| F2-010 | exact (C-5ea1543d14473885) | B | PASS | |
| F2-011 | exact (C-6c123d812afa512a) | B | PASS | "$30-billion of products" present in the capture (twice). |
| F2-012 | exact | B | PASS | |
| F2-013 | exact (C-86dec3a31a19ae46, mofcom.gov.cn) | A | PASS | Translation checked: accurate ("will seriously damage the international economic and trade order ... resolutely take necessary measures"). Ties nothing to the truce. |
| F2-014 | exact after normalisation (capture has "Congress , was" from a tag boundary) | C | PASS | |
| F2-015 | exact (C-d46471005976ceff) | C | PASS | |
| F2-016 | exact (C-c0f1eea8ad8266e9) | C | PASS | Embassy, not MOFCOM, as noted. |
| F2-017 | exact after removing zero-width characters inserted by the site (C-897878a3d85e738e) | B | PASS | Capture confirms spokesperson Mao Ning, briefing Thursday, published 12 Nov 2026. |
| F2-018 | exact (C-d74eca3ea5ec4b90, CNBC) | B | PASS | Kroeber's rare-earths warning present ("if the U.S. tried to restrict China further with the MATCH Act or Affiliates Rule"). B for the quote, D as forecast, as the researcher says. APEC 18-19 Nov Shenzhen confirmed in the Korea Times captures ("from Nov. 18 to 19 in Shenzhen"). |
| F2-019 | exact (C-d013a6d0ca5d0ff8) | B | PASS | The G20 Miami meeting is "expected", in a reporter's gloss on an analyst's remark. Keep B but always write "expected". |
| F2-020 | exact (C-96f320677f1c6f00) | B -> **C** | PASS-with-grade-change | Two anonymous sources on a wire, relayed; the block graded the identically sourced F2-001 C. Consistency requires C. |
| F2-021 | exact (C-1b4440c2b5c400cb) | B | PASS | "proactively agreed to appear voluntarily" (Lutnick's spokesperson) present. |
| F2-022 | exact (C-e638ce0e051f90a2) | B | PASS | |
| F2-023 | exact | B | PASS | One outlet's statement of a checkable fact (last Entity List addition Oct 2025); not independently checked tonight (BIS/FR not fetched). Print as "according to press reports" or verify against the Federal Register before print. |
| F2-024 | exact | B -> **C** | PASS-with-grade-change | A relay of an earlier Reuters report whose sourcing is not visible in the capture. |
| F2-025 | exact (C-7d66fa0a0e34fb44) | C | PASS | Brookings relaying NYT. |
| F2-026 | exact (C-991ac76c0e714f75, PIIE) | B | PASS | |
| F2-027 | exact | B | PASS | |
| F2-028 | exact (C-fa359696e3f6872e, Reed Smith) | B | PASS | "extending its suspension of the Affiliates Rule until January 10, 2027" present. B until the FR text is captured, as the researcher says. |
| F2-D01 | n/a | C | PASS | 0.6/0.30 = 2.0 exact; on drawn `conv.output_mh100e_q`: median 1.67, 5-95% 1.33-2.33 (reproduced). Memory-bandwidth note (4.8/3.35 = 1.43) correct. |
| F2-D02 | n/a | C | PASS | Reproduced: median 0.147, 5-95% 0.098-0.232; on drawn output 0.126 (0.078-0.212). Assumes the Hong Kong chips are not already in the stock rows (stated). |
| F2-D03 | n/a | C | PASS | Reproduced: median 0.741, 5-95% 0.628-1.004; stock <= cap in 94.8% of draws (98.5% after `cap_rise`). "About 95%" holds. |
| F2-D04 | n/a | C | PASS | Reproduced: median 5.0 quarters, 5-95% 3.0-9.9. |
| F2-D05 | n/a | C | PASS | 0.4 x (2.5 + 4) x 0.30 = 0.78 M H100e; year 1 0.30. The ramp arithmetic matches the code: `risen = clip(cumsum(eased) dt / ramp_q)` is linear over 4 quarters at `steps_per_quarter 1`, and the addition is `add x risen` on top of the state flow. Ration: 0.07 x 6.5 x 0.30 = 0.137. Cap after rise median 0.95 (0.69-1.17) reproduced. |
| F2-D06 | n/a | D | PASS (as judgement) | See row `concession.release_prob` below: the low should include lower values. |

Model-mechanics statements in `h200.md` sec. 3 checked against `model/china.py`: the state is drawn once from
`nonfab.licensed.u < nonfab.licensed.fill_prob` (fill share of draws 20.5%, reproduced); a concession resolves to
`concession.licensed_add_<state>`; the cap is `nonfab.licensed.cap / x_unit`, raised by `concession.cap_rise` on the concession's ramp
under `licensed_cap_rise: concession`, and under the default `licensed_cap: all` it binds in both states (the researcher says "fill state
only", a small imprecision; the conclusion is unaffected). The demand-response lift tests `u < fill_prob + kappa x s` with `s` the
shortfall in China's own output and latches (`licensed_lift: latch`); it exists only in scenarios with a shortfall, never in the baseline
and not from a deal. So the central structural finding stands: **the model never links a deal to Beijing lifting its rationing**, and
the deal case understates a release in about 80% of draws.

One item in `h200.md` sec. 1 is **not supported by its capture**: "Oct 2026 guidance: Nvidia's quarter to late Oct assumed no China
data-centre compute revenue (DCD relay, C-fa8fa179ea32b395)". That capture is a 7 kB navigation shell with no article body (the page is
script-rendered). Treat the line as unverified; do not use it in the article. The same capture is listed as a relay of the 600,000
figure; the title in the shell does carry "Almost 600,000 Nvidia H200s stranded in Hong Kong", so the relay exists, but only AJOT
carries the body text.

Items cited from other blocks and not re-verified here: the 850,000 cap (Q5-R1-016, Q6-2-035), the Jan 2026 400,000 approval
(Q6-2-032), the 10,000-per-firm August figures (Q6-2-003/005), RA1's fold table (checked: EVENTS.md line 118-119 gives 38 days to
Geneva and 26 days to Busan, as the researcher cites), N1-021/022 on Ann. 72 (present in N1/claims.csv), Axios on Trump's 5 Nov
re-authorisation (C, news.md).

## 2. Proposed rows (range rule: narrowing needs A/B; otherwise widen or keep)

| Row | Researcher | Verdict | Values and reason |
|---|---|---|---|
| **new** `retal.p0` | 0.08 / 0.2 / 0.4, D | **ADJUST** | **0.08 / 0.2 / 0.6.** A new row has no prior to narrow, so the range rule asks only that the range be supported. The researcher anchors the central on one TC-depth event (Ann. 61) in about 18 months of truce, folded in four weeks; that is a fair central for "an unfolded cut that bites". But the high of 0.4 is below what the same record implies for the event itself: one US-answered TC-depth cut per 18 months gives a two-year probability of 0.5-0.75 on a constant-hazard reading, and the record since Dec 2024 holds three escalations answering US executive actions (Ga/Ge ban, Ann. 18, Ann. 61). Two triggers that do not depend on Congress are dated or live: the Affiliates rule's suspension ends 10 Jan (F2-028) and executive listings after the Huang affair (C). So the high should reach 0.6. Keep the low (every deadline since May 2025 rolled; two leader meetings before 10 Jan; F2-017's continued commitment to the consensus). Grade D. This is a structural change (a variant with the old rule kept), so it needs a deviation entry, not a parameter edit. |
| **new** `concession.release_prob` (variant `deal_release`) | 0.2 / 0.35 / 0.6, D | **ADJUST** | **0.1 / 0.3 / 0.6.** The only graded evidence on how Beijing answers a US licensing easing is B and points to about zero: `concession.licensed_add_ration` note ("both past licensing concessions moved imports by about zero"), the 10-Q (A: sales "restricted by the PRC government"), F2-025 (no H200 sold by mid-May), F2-002/003 (about 10,000 per firm; under 200,000 signalled). A low of 0.2 excludes the recorded outcome. The high of 0.6 is supportable (the Jan 2026 conditional approval of 400,000 shows Beijing can approve at scale; a deal that also opens Blackwell-class licences). Central 0.3 as a judgement. Default off, as a variant; the fix is a link, as the researcher says. |
| alternative `concession.release_stock` | 0.2 / 0.4 / 0.6 M H100e, C size / D release | ACCEPT as the alternative, not in addition | Sizes are supported: 0.6M is the whole reported stock at 1 H200 = 1 H100e (RCC basis), 0.2M is The Information's under-200,000. The release probability still belongs to the row above. Implement one of the two, not both. |
| `concession.licensed_add_fill` | keep 0 / 0.1 / 0.4; cite F2-D01, F2-D05 as the anchor for the high | ACCEPT | No change in range. The high (0.4x a quarter, 0.78M by year 2 before the cap) is about 1.3x the stock; the note is an anchor for the high, not a narrowing. |
| `concession.q` | keep 0.25 / 1 / 12; note on renewal points | ACCEPT | Geneva 38 days and Busan 26 days confirmed in RA1 EVENTS.md. The note adds information, not a range change. |
| `fold.relief_goods` | keep 0.2 / 0.6 / 1.0 (text ceilings read by default) | ACCEPT | The record here (no deal has touched tool controls) argues against raising; a keep is the correct range-rule outcome. |
| `nonfab.licensed.fill_prob` | keep 0.03 / 0.12 / 0.7; add note | ACCEPT | The Nov 2026 record (600,000 held, about 10,000 per firm) is C and supports a low central; no narrowing proposed, so compliant. |
| `nonfab.licensed.cap` | keep 0.4 / 0.85 / 1 | ACCEPT | Stock under the cap in 94.8% of draws (reproduced). |

## 3. Article lines

Safe as written:

- (CLIFF 1) "The truce is not a treaty but a stack of dated suspensions, and most of them, on both sides, now expire on 10 January
  2027, a week after the new Congress sits. That includes Washington's own Affiliates rule and Beijing's rare-earth rule that
  answered it." Supported by F2-007, F2-028, N1-022, F2-027. ("Most" is right: Ann. 72 lapses 27 Nov and the US port fees 9 Jan.)
- (h200 3) "Nvidia's own filing says its licensed H200 sales so far are under 1 percent of its data-centre revenue: the stock is a
  lever, not yet a flow." Supported by F2-005 (A).

Reword:

- (CLIFF 2) "Beijing has not tied the truce to MATCH or RASA in public; its last formal word on MATCH (April) was that it would take
  'necessary measures' if the bill became law. Its leverage does not need a threat: every concession it has made since 2023 is a
  suspension that can be reversed in days."
  Problems: an absence claim stated as a fact; "last formal word" is wrong (the foreign ministry spoke in May, F2-014, and the embassy in
  July, F2-016); "every concession ... since 2023" overreaches (general licences and firm exemptions are also revocable, but they are
  not all "suspensions"). Safe version: "On the public record we could find, Beijing has not tied the truce to MATCH or RASA. Its
  commerce ministry's last statement on the bill (April) promised 'necessary measures' if it became law, and nothing more. Its
  leverage does not need a threat: every major concession it has made since 2023 has left the rule on the books, suspended or
  licensed, and can be reversed in days."
- (CLIFF 3) "... about 600,000 H200s reported to be waiting in Hong Kong, roughly two quarters of China's own AI-chip output."
  The two-quarter figure is the fixed-unit value; on the drawn output row it is 1.3-2.3 (median 1.7). Safe version: "... about 600,000
  H200s reported to be waiting in Hong Kong: on our estimate, one and a half to two quarters of China's own AI-chip output." Keep
  "reported" (single wire, two anonymous sources).
- (h200 1) "About 600,000 Nvidia H200s are reported to be sitting in Hong Kong ... roughly two quarters of China's own AI-chip
  output, or about a tenth to a quarter of the frontier-usable compute it starts 2027 with (our estimate)." The FU range (0.10-0.23)
  and "(our estimate)" are right; change "roughly two quarters" to "roughly one and a half to two quarters" for the same reason.
- (h200 2) "Washington's current rule allows them (the stock fits under its reported cap); Beijing is the one holding them back. So the
  cheapest concession Beijing can offer in a deal is to let in chips it has so far refused: a concession on paper and a gain in compute
  for China." The first sentence is supported (the cap is C-grade; the 10-Q says sales were restricted by the PRC; chips in Hong Kong
  have already cleared US licensing). "The cheapest concession" is an inference; write "one of the cheapest concessions Beijing could
  offer". Add "if it chooses to" or keep the 10-Q caveat, since the record is that Beijing has not.

Do not print: any month figure for the deal case (the researcher agrees), the DCD "no China revenue in guidance" line (capture is
empty), or "China has 600,000 H200s" (ownership unknown).

## 4. Summary

All 28 quotes verified in local captures; two grades lowered (F2-020, F2-024 to C); all six derivations reproduced exactly, and the
per-draw CSV is byte-identical on re-run. The structural finding (no deal-to-release link in the model) is confirmed in the code.
Two new rows need wider ranges (`retal.p0` high to 0.6; `concession.release_prob` low to 0.1); the five keeps are correct under the
range rule. One unsupported table line (DCD guidance) and two article lines need rewording as above.
