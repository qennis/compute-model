# D1 / verify.md: independent verification of BUILD.md and claims.csv

Verifier: a different model from the researcher. Checked 13 Nov 2026, about 02:10 ET. Method: every capture id in
`claims.csv` was re-loaded from `evidence/evkit/store` and re-extracted with `pipeline.evkit.extract` (not the researcher's
`_scratch/D1/txt` files); each quote was matched as a whitespace-normalised substring, with line-end hyphenation joined and
Federal Register page headers stripped for PDFs; the capture URL was compared with the claim URL; the surrounding text was read
for every claim. Script and re-extracted texts: `_scratch/ver_D1/check_quotes.py`, `_scratch/ver_D1/txt/`. No re-fetch was
needed, no Bright Data, nothing ingested, no researcher file edited.

**Result:** 39 of 39 quotes present in their captured sources; 39 of 39 capture URLs match the claim URLs. 36 PASS,
3 PASS-with-grade-change or wording change (D1-016, D1-019, D1-028), 0 FAIL. Rows: 5 ACCEPT, 1 ADJUST
(`west.gtpart.resp_lag_q`), 1 ACCEPT with a corrected "current" value. Four BUILD.md statements that sit outside the
claims table are unsupported by any capture and are listed in section 4.

## 1. Per-claim verdicts

| Claim | Quote in capture | Grade | Verdict | Notes |
|---|---|---|---|---|
| D1-001 | yes (exact) | A | PASS | EPW release names the act and the acronym "(BAAJA)". |
| D1-002 | yes | A | PASS | Floor log: "voting on the motion to proceed to H.R.2347, the Survivor Justice Tax Prevention Act; the legislative vehicle for the permitting reform bill. Cloture was invoked by a roll call vote of 73-25." Roll call 257 capture (C-449f288029208543) confirms YEAs 73, NAYs 25, 9 Nov 2026 5:31 p.m., "Cloture on the Motion to Proceed". |
| D1-003 | yes | A | PASS | 62-21, 9:02 p.m. 10 Nov, motion to proceed adopted. |
| D1-004 | yes | A | PASS | 12:29 p.m. 11 Nov: Thune filed cloture on Capito substitute #6883 and on H.R. 2347 itself. |
| D1-005 | yes | A | PASS | UC: "the cloture motions filed during Wednesday's session ... ripen at 5:30 p.m. on Monday, November 16th." Wednesday = 11 Nov, so this covers the two BAAJA motions. |
| D1-006 | yes | B | PASS | Single regional paper; the Democratic-majority statement is election fact, the "opposition" framing is the paper's. B holds. |
| D1-007 | yes | C | PASS | ENB relays Axios (Jefferies) and the Guardian (Jeffries). Context confirms both relayed quotes and Trump's "I will not approve wind turbines" (via AP). C is right. |
| D1-008 | yes | B | PASS | Tech Review: White House backed via CEA finding. |
| D1-009 | yes | A | PASS | Passage confirmed by the committee release. The 221-196 tally and "referred to EPW, no action" are not in the capture; claims.csv already marks them as per press / C. |
| D1-010 | yes (dehyphenated) | A | PASS | Sec. 2107(a)(1) policy statement, verbatim. |
| D1-011 | yes | A | PASS | Sec. 2107(a)(3)(A): within 90 days FERC must both revise the 1994 pricing policy statement and issue a NOPR; (3)(B): final rule not later than 1 year after the NOPR. Timing arithmetic (enacted Jan 2027 -> NOPR by Apr 2027 -> final rule by Apr 2028, "roughly 2028") holds. |
| D1-012 | yes | C | PASS | Recomputed independently on my own extraction: transformer 0, supply chain 0, critical mineral 0, China 0, Defense Production 0, circuit breaker 0, manufactur- 1 (in sec. 2107, "manufacturing, or commercial loads"), reconductor 8, computational load site 44 (researcher: 45; header-stripping difference, immaterial). Grade C is right for a count. |
| D1-013 | yes | B | PASS | IFP: 150-day limit, appeals court. |
| D1-014 | yes | B | PASS | IFP: state denial or silence over a year -> FERC "shall" consider; 230 kV threshold is from ENB, correctly marked. |
| D1-015 | yes | B | PASS | |
| D1-016 | yes | C -> **C (confirmed, not B-eligible as written)** | PASS-with-note | IFP footnote 25 could not be traced to LBNL in the capture (the only Berkeley Lab citation found is a retail-price study). "Relays LBNL" is the researcher's inference. Keep C; do not call it LBNL in the article unless LBNL Queued Up is captured. |
| D1-017 | yes | B | PASS | Foley Hoag: sec. 2107(b) "covered load" >= 20 MW, single or common-control sites. |
| D1-018 | yes | B | PASS | |
| D1-019 | yes | A -> **A for the numbering; the EO 14420 clause is uncaptured** | PASS-with-wording-change | "Executive Order 14421 of August 26, 2026" is in the FR capture. The second half of the quantity ("EO 14420 is an unrelated vaccine order") has no supporting capture: the only EO 14420 capture in the store (C-122eaa55a4ca9c36, UCSB) is a 404 page. The mini's two-order story is still wrong, because D1-020 shows BESS and UPS inside EO 14421; but strike "vaccine order" or capture it. |
| D1-020 | yes | A | PASS | Scope list also contains "high voltage circuit breakers, generation turbines, industrial control systems"; 69 kV floor and local-distribution exclusion confirmed. |
| D1-021 | yes | A | PASS | 26 Aug + 120 days = 24 Dec 2026 (Aug 5 + Sep 30 + Oct 31 + Nov 30 = 96; +24 = 120). Correct. |
| D1-022 | yes (dehyphenated) | A | PASS | Sec. 2(e) pre-qualification, "exempt from subsection (a)". |
| D1-023 | yes (dehyphenated) | A | PASS | PD 2026-10 list verbatim. |
| D1-024 | yes | A | PASS | Also confirmed: waiver of sec. 303(a)(1)-(6); "making necessary purchases, commitments, and financial instruments". |
| D1-025 | yes (dehyphenated) | A | PASS | |
| D1-026 | yes (dehyphenated) | A | PASS | EO 14427 amends EO 13603 sec. 203; "each of whom may exercise such delegated authority independently". |
| D1-027 | yes | B | PASS | Context: refers to the $500M IRA appropriation (P.L. 117-169); $250M went to heat pumps and $250M to DoD. Correctly described. |
| D1-028 | yes | B -> **C** | PASS-with-grade-change | Two reasons. (i) CRS is relaying an unnamed "industry report" estimate, so this is a single secondary relay of a secondary, which is C under the researcher's own scheme. (ii) R48933 is about **distribution** transformers; the quote sits in a paragraph on distribution-transformer wait times. Applied to `west.transformer.resp_lag_q` (large power and GSU units) it is an analogy. The row verdict below does not depend on it. |
| D1-029 | yes | A | PASS | Full MIP schedule confirmed: $21/kg polysilicon, $100/kg ingots and wafers, $0.22/W cells, $0.38/W modules; 15% ad valorem on derivatives; effective 12:01 a.m. ET 4 Dec 2026. |
| D1-030 | yes | A | PASS | Cl. (6)(a): construction start by 20 Jan 2029. |
| D1-031 | yes | A | PASS | The 15% tier for "fixed industrial machinery and power equipment" is a recital describing Proclamation 11021. See section 4 on the "to 31 Dec 2027" date. |
| D1-032 | yes | A | PASS | Procl. 11077 of 28 Oct 2026: negotiations; "alternative remedies in the future" including tariffs and an investment program. |
| D1-033 | yes (dehyphenated) | A | PASS | Procl. 11074 of 22 Oct 2026. |
| D1-034 | yes | B | PASS | Willkie: six show-cause orders 18 Jun 2026, loads > 50 MW at > 69 kV; RM26-4 ANOPR filed 23 Oct 2025 (footnote 2 of the note, so B not C). |
| D1-035 | yes | A | PASS | Table confirmed as the **three-month** (Q3) end-market table: Gas Turbines 349 (2026) vs 241 (2025); nine-month 954 vs 678. Arithmetic: 349/241 = 1.448 (+44.8%); 1.448^(1/4) = 1.097, so 0.097 per quarter compounded, nominal. Nine-month check: 954/678 = 1.407 (+40.7%). |
| D1-036 | yes | A | PASS | |
| D1-037 | yes | C | PASS | Quote says "committed to in August" without a year; the piece is dated Oct 2026 and cites the Q2/Q3 2026 calls, so Aug 2026 is a fair reading. 8 quarters. Same piece: "Its gas turbine revenue grew 38% in the second quarter" (the mini's number), Japan plant "essentially fully spoken for", Doncasters "allocation mode" with full rate from 2029. |
| D1-038 | yes | C | PASS | Siemens Energy quote dated "in March" by the newsletter; secondhand, C. |
| D1-039 | yes | B | PASS | Full schedule confirmed: 75% 2030, 50% 2031, 25% 2032, expiry start of 2033; wind components ineligible after 2027; P.L. 119-21 applied four "foreign entity" restrictions. |

## 2. Arithmetic and conversions recomputed

- D1-035: 349/241 = 1.4481; quarterly compound = 1.0970; the "0.097 a quarter nominal" in the proposed-rows table is right.
- D1-021: 24 Dec 2026 is right.
- D1-011: NOPR by about Apr 2027 and final rule by about Apr 2028 if enacted early Jan 2027; "roughly 2028" is right.
- D1-012 term counts: reproduced (see table).
- Article line "two and a half to three years": mini lead times 125-128 weeks = 2.4-2.5 years, GSUs over 160 weeks = 3.1 years. Holds.
- Mini citations used in BUILD section 3 were spot-checked against `mini/x/match_power/SUMMARY.md`: China 3-3.46% of grid-class transformer imports, 30% power-transformer shortfall in 2025 (Wood Mackenzie), Mexico 61% Chinese GOES, Cliffs Butler about +25% by early 2028, Big River 2028 or later, about 26% of Japan's GOES exports, 5.3 GW of US wafers, lead times 128-160+ weeks. All present as stated.

## 3. Proposed rows

Range rule (CONVENTIONS.md section 2): narrowing a range or moving its central needs grade A/B evidence; otherwise widen-only
union of the prior range and the proposal, with the proposal's central as the PERT mode.

| Row | Prior (verified) | Researcher proposed | Verdict | Values and reason |
|---|---|---|---|---|
| `west.gtpart.supply_growth` | mini `proposals.csv`: 0.02 / 0.04 / 0.07, grade C (not yet in `params/west.csv`) | 0.02 / 0.045 / 0.09, C | **ACCEPT** | High end widens (allowed on any grade). The central moves 0.04 -> 0.045 on a primary source (Howmet 10-Q, A: +44.8% y/y nominal), which the rule permits. Grade stays C: one firm, nominal revenue, part price. Log the before-range in the note. |
| `west.gtpart.resp_lag_q` | **not "none"**: mini `proposals.csv` already has 6 / 10 / 16, grade C (PW-NEWB-025, -028) | 4 / 8 / 12, C | **ADJUST to 4 / 8 / 16** | The researcher missed the mini row. 4/8/12 lowers the central and the high end on C evidence (D1-037 is a newsletter relay of an earnings call), which the rule forbids. Widen-only union of 6-16 and 4-12 is 4-16; the proposal's central 8 is the mode. The low end 4 is supported by the Japan plant already in service (D1-037 context) and the high end 16 keeps the mini's qualification-time allowance (Doncasters full rate 2029 = about 12 q from 2026; part qualification on top). |
| `west.transformer.resp_lag_q` | `params/west.csv`: 4 / 8 / 20, B | keep | **ACCEPT (keep)** | No narrowing proposed. D1-028 (now C, distribution transformers) is consistent with the high end but should not be cited as support for large-unit lags. The mini SUMMARY proposes 4/9/14 for this row; that is a separate pending handoff and is not changed here. |
| `west.transformer.pre_cut` | mini `proposals.csv`: 0 / 0.3 / 0.9, grade **D** (BUILD says C) | keep | **ACCEPT (keep), grade D** | Nothing in D1 moves it; EO 14421 pre-qualification (A) is a mechanism, not a measurement. Revisit after the 24 Dec 2026 rules. The mini's note cites "EO 14420"; the number should be corrected to 14421 on ingest (D1-019, D1-020). |
| `west.goes.sub_end_yr` | `params/west.csv`: **2028 / 2030 / 2033** (BUILD's "2028 / 2029 / 2033" is the pre-D-HC-66 value) | keep | **ACCEPT (keep) with the current value corrected** | Butler early 2028 and Big River 2028+ are unchanged; no award under PD 2026-10 found. |
| `west.gate_growth` | `params/west.csv`: -0.02 / 0.03 / 0.13, D | keep | **ACCEPT (keep)** | BAAJA is not law; a `baaja` variant would be judgement. Agreed. |
| `west.pv.sub_end_yr` | `params/west.csv` already holds 2028 / 2030 / 2033 (BUILD calls it "mini new"; it is already in the table, pending ingest PW-PV) | keep | **ACCEPT (keep)** | Construction-start deadline Jan 2029 (A) and 45X full value ending for goods sold from 2030 (B) are consistent with a 2030 central. |

## 4. BUILD.md statements outside the claims table that no capture supports

1. **"EO 14420 is a vaccine order"** (sec. 2b.1, D1-019 quantity): uncaptured; the UCSB page fetched for EO 14420 is a 404. Drop the clause or capture the FR entry. The numbering correction itself stands on D1-019 and D1-020.
2. **"fixed industrial machinery and power equipment sits at a temporarily reduced 15% to 31 Dec 2027"** (sec. 2b.4 ii): the 31 Dec 2027 end date in Procl. 11032 cl. (2) attaches to the Annex I-C articles (25%, with the 15% ally formula), not explicitly to the power-equipment tier created in Procl. 11021 (not captured). Say "temporarily reduced 15% (Procl. 11021; end date not confirmed)".
3. **"the 2020 laminations and cores finding"** (sec. 2b.4 iii): CRS confirms a Sec. 232 finding on laminations, stacked cores and wound cores that "has not yet led to any trade action", but the year 2020 is not in the captured text. Write "an earlier Sec. 232 finding" or capture the Commerce report.
4. **"$323M or $375M in FY26 money"** (sec. 2b.3): not in any capture; BUILD already marks both as unconfirmed. Keep out of the article.
5. Minor: "2,061 GW ... (relays LBNL)" (D1-016) is an inference; "H.R. 7977 (Casten)" and "CIRCUIT Act" are in CRS only as "S. 448 and H.R. 4128" (CIRCUIT confirmed; H.R. 7977 not in the capture, C as marked). The ASSUMPTION_REGISTER does cite EO 14421 (line 1459), as BUILD says. `research/credits.log` is at `docs/writeup/v3/tonight/research/credits.log`, entry present, 0 credits.

## 5. Article lines

Paragraph 1, line by line:

- "the vehicle is the Bipartisan American Affordability and Jobs Act (BAAJA)": **safe** (A).
- "cleared its first Senate hurdle 73-25 on 9 November": **safe** (A). Precisely, cloture on the motion to proceed.
- "faces its next votes from 16 November": **safe** (A; cloture motions ripen 5:30 p.m. 16 Nov).
- "must still get through the House before this Congress ends on 3 January": **safe** (calendar; H.R. 2347 is a House bill that the Senate is amending).
- "It would put deadlines on environmental reviews": **safe** (IFP: "sets deadlines"; captured, B).
- "give federal regulators a backstop to site interstate power lines": **safe** (D1-014, B).
- "and make data centres pay their own grid costs": **reword**. Sec. 2107 declares a policy and orders FERC to write pricing rules; it does not itself set rates. Use: "and tell FERC to write rules so that data centres pay their own grid costs".
- "Passing it is the cheapest thing Congress can do for the build-out": opinion, not evidence. Acceptable as an authorial judgement if the article's voice allows it; otherwise "Passing it is the easiest lever Congress has left this year".
- "it is a bill about permits, not parts: its 494 pages never mention transformers": **safe** (D1-012, recomputed). Say "the 494-page substitute text" if space allows, since it is the substitute, not S. 5653 as introduced.

Paragraph 2:

- "Large transformers and high-voltage breakers take roughly two and a half to three years to arrive": **safe** (mini lead times 125-160+ weeks; A/B there).
- "and turbine blades are rationed": **reword to attribute**. Evidence is C (Doncasters "allocation mode", Siemens "principal bottleneck", both relayed by one newsletter). Use: "and blade makers say they are on allocation".
- "Grain-oriented steel reaches US transformers through Mexican plants that buy most of theirs from China": **safe** (mini: Mexico 61% Chinese GOES, A; Mexico has no GOES mill).
- "The administration has already declared this grid equipment essential to national defense": **safe** (D1-023, A).
- "but it has not yet spent money under that determination": **reword**. This is an absence-of-evidence claim (C). Use: "but no award under that determination has been announced" or "but we could find no spending under it".
- "Turning it into purchase commitments": **safe** (PD 2026-10 authorises "purchases, purchase commitments"; CRS lays out the virtual-reserve option).
- "writing December's grid-security rules so allied suppliers are not caught in the net": **safe** (D1-021, D1-022, A; rules due 24 Dec 2026).
- "would do more for American compute in 2028-30 than any export control": **reword**. It is a D judgement and a comparative claim the model has not tested. The researcher's own fallback is right; use it unconditionally: "would matter as much for American compute in 2028-30 as any export control", or drop the comparison: "is where the 2028-30 gains are".

Safe text, as I would print it:

> On permitting, the vehicle is the Bipartisan American Affordability and Jobs Act (BAAJA). It cleared its first Senate
> hurdle 73-25 on 9 November, faces its next votes from 16 November, and must still get through the House before this
> Congress ends on 3 January. It would put deadlines on environmental reviews, give federal regulators a backstop to site
> interstate power lines, and tell FERC to write rules so that data centres pay their own grid costs. It is a bill about
> permits, not parts: the 494-page text never mentions transformers.
>
> The harder bottleneck is equipment the West makes too little of. Large transformers and high-voltage breakers take
> roughly two and a half to three years to arrive, and blade makers say they are on allocation. Grain-oriented steel
> reaches US transformers through Mexican plants that buy most of theirs from China. The administration has already
> declared this grid equipment essential to national defense, but no award under that determination has been announced.
> Turning it into purchase commitments, and writing December's grid-security rules so allied suppliers are not caught in
> the net, would matter as much for American compute in 2028-30 as any export control.

## 6. What this verification did not do

- Did not re-fetch any page; every check is against the existing captures. congress.gov status pages remain uncaptured (403), so bill status rests on the Senate floor log and roll call, which is adequate (A).
- Did not parse the Procl. 11032 annexes (which transformer HTS lines sit at 15%); BUILD does not rely on it.
- Did not verify EO 14420's subject; see section 4, item 1.
