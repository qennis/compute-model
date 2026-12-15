# N1 verification (independent verifier, different model from the researcher)

Checked 13 Nov 2026 against the local evkit captures only (no re-fetch was needed; no Bright Data; no sign-in).
Scripts: `v2/_scratch/ver_N1/check_quotes.py` (substring check of every quote against its capture payload, raw and
after tag-stripping / quote-mark / zero-width normalisation) and `v2/_scratch/ver_N1/ctx.py` (context greps).
All 28 captures cited by N1 are `tier: http`, `robots: allowed`, HTTP 200, fetched 13 Nov 2026 UTC.

**Headline.** 35 claims: 32 PASS, 3 PASS-with-change (N1-008 source misattributed, N1-013 dates under-graded,
N1-029/6e clause number), 0 FAIL. Quotes: 34/34 present (26 raw, 8 after normalisation; N1-020 is a derivation
claim with no quote and its search was re-run and confirmed). Rows: 5 ACCEPT, 2 ADJUST. Article lines: 1 and 4 need
one-phrase rewording each; 2 and 3 need small fixes; the fixed text is at the end.

## 1. Per-claim

| Claim | Quote in capture | Grade | Verdict | Notes |
|---|---|---|---|---|
| N1-001 | RAW, C-b2a427cf | A | PASS | HFAC release, 12 Nov. A call, not text, as the researcher says. |
| N1-002 | RAW, C-4efb75fd | B | PASS | **"no deal yet" is Semafor's paraphrase** ("both Thune and ... Wicker acknowledged there is no deal yet"), not a quotation of either senator. Fine as a claim; do not put it in quotation marks attributed to them in the article (see line 1). |
| N1-003 | RAW | B | PASS | Thune "high probability", direct quote to Semafor. |
| N1-004 | RAW | B | PASS | Iran link confirmed in the same capture ("Democratic efforts to add provisions to sunset the war in Iran"; Smith: "I want the war in Iran stopped"). Leverage is "over President Donald Trump", not over the chip bills; the chip bills are the collateral ("could poison Republican support for the bills"). |
| N1-005 | RAW, C-f466f808 | B | PASS | "Current funding expires Dec. 11." |
| N1-006 | after tag-strip, C-2f78bf29 | B | PASS | Roll Call; Rogers quote and "The House NDAA does not contain similar language" confirmed. Rogers' party misprint noted correctly. |
| N1-007 | after tag-strip | B | PASS | Mast's "directive ... straight from the admin" is in the preceding sentence as stated. |
| N1-008 | RAW, C-5cf61aed | B | **PASS-with-correction (source, not grade)** | The capture is **not Bloomberg**. The page ends: "This story originally appeared on POLITICO and is courtesy of the Axel Springer Global Reporters Network". There is no "Bloomberg" string anywhere in the payload. Grade B holds (Politico, Mast on record, named), but `source_title` and NEWS2 1c, sec. 3 and sec. 5 must read "Politico (syndicated copy on jingletree.com)". Independent corroboration of the position (not the exact words): Roll Call (Mast: revelations "could give new momentum"), Seoul Economic Daily relay ("very high chance", machine-translated). |
| N1-009 | RAW, C-4f74f13d | C | PASS | SCMP via Korea Times; Punchbowl "technical feedback" sentence is in the capture. One outlet relaying Mast; C is right. |
| N1-010 | RAW, C-00e0b2e2 | C | PASS | Tech Times names the seven countries (SG, MY, TH, BR, ID, NO, ZA) and itself says every account is anonymous or secondhand. C is right. |
| N1-011 | RAW, C-9e293ccd | B | PASS | Reuters via VnExpress, two anonymous sources; B for a Reuters wire is consistent with the researcher's scale. |
| N1-012 | RAW, C-c926e545 | B | PASS | NBC via AOL; the VnExpress/Reuters capture carries the same "complete confidence" wording from "a White House official". Two outlets. |
| N1-013 | RAW | B | **PASS-with-grade-change (up)** | The researcher's note says the 3 Dec / 10 Dec dates are "per Politico relays (C, not captured)". They are **in this captured NBC piece**: "In the letters, Scott asked that Huang and Lutnick voluntarily appear before the Senate Banking Committee to testify on Dec. 3 and Dec. 10, respectively." The dates are B (requested dates, not confirmed hearings). NEWS2 2b and "What we could not find" should be corrected accordingly. |
| N1-014 | RAW | B | PASS | "has not posted any additions to that list since October 2025, the longest stretch ... in more than a decade." Reuters. |
| N1-015 | RAW, C-a5a5cef4 | C | PASS | A47 summary of FT; FT not captured. C is right. |
| N1-016 | RAW, C-dff426fe; ABSENT in C-bf6bea47 (expected) | C | PASS | Reuters byline confirmed on the Northland copy. The CNBC employee-emails capture contains neither "export control" nor "Washington", which confirms the negative the researcher states. |
| N1-017 | after tag-strip, C-55e7c30c | A | PASS | Banks release dated "Monday, November 9, 2026" (claims.csv `date` is "2026-11"; fill in 2026-11-09). "close export control loopholes" is in the same release. |
| N1-018 | RAW, C-523f3d85 | A | PASS | Kim release dated November 12, 2026 (fill `date`). |
| N1-019 | RAW, C-96f32067 | B | PASS | Reuters via Korea Times. |
| N1-020 | derivation; re-run | A | PASS | Re-ran the search on the three captures. S. 4784 RS: 0 hits for Multilateral Alignment / MATCH Act / Chip Security / OVERWATCH / covered integrated circuit / location verification / Remote Access Security; its 3 "remote(ly) access" hits are cellular-module and network-equipment language. H.R. 8800 EH: 0 hits on all; its 3 "remote access" hits are humanoid-robot and maritime clauses. SA 6691 (CREC 14 Jul, C-d953f9bf): "SEC. 6040. MULTILATERAL ALIGNMENT OF CONTROLS ON SEMICONDUCTOR MANUFACTURING EQUIPMENT", 75 "Chip Security", 70 "covered integrated circuit", and the OVERWATCH-as-amended certification clause "Not fewer than 15 days prior to approving any license ..." (a notice, as NEWS2 sec. 4 says); 0 "Remote Access Security" (its remote-access hits are ICT-supply-chain and mining text). So RASA is in none of the three texts, which the researcher asserts but did not list in the derivation; add 'Remote Access Security' to the derivation's term list. |
| N1-021 | RAW, C-8f6081d5 | A | PASS | MOFCOM Ann. 2025 No. 72, dated 2025-11-09, "自即日起至2026年11月27日 ... 第二款暂停实施". The content of Ann. 2024 No. 46 para. 2 (in-principle refusal of Ga/Ge/Sb/superhard exports to the US; stricter end-use review for graphite) is not in this capture; it matches the repo's earlier A-grade reading (evidence B3-018, B3_episodes-005) and my own reading of Ann. 46. |
| N1-022 | RAW, C-66e68540; CNA C-79284cb3 absent for the quote (expected, different text) | B | PASS (superseded by N1-025) | CNA capture confirms the list and adds the unreliable-entity, control-list, 24% tariff and port-fee suspensions to 10 Jan 2027; it does not mention gallium or Ann. 72. |
| N1-023 | RAW, C-de9a5722 | A | PASS (superseded by N1-027) | UCSB copy, "August 26, 2026", published FR 31 Aug. |
| N1-024 | after tag-strip, C-9b13aeb9 | A | PASS (superseded by N1-029) | First Solar 10-Q. |
| N1-025 | RAW, C-8b0ad49f | A | PASS | MOFCOM's own page, 发文日期 2026-11-09, lists exactly Nos. 55, 56, 57, 58, 61, 62 to 2027-01-10. The string "72号" does not occur on the page. Confirmed: Ann. 72 is not in this instrument. (Whether some other 9-13 Nov MOFCOM instrument extended it is a negative the researcher established by search; I did not re-fetch MOFCOM's listing. Treat "not extended as of 13 Nov" as B until a re-check of the listing page.) |
| N1-026 | after tag-strip, C-2a25720c | A | PASS | FR 2026-16730: "Executive Order 14420 of August 10, 2026 Delivering Gold Standard Childhood Vaccine Recommendations for Americans". The mini's "EO 14420" is a misnumber (sites: mini/x/match_power/SUMMARY.md l.13, 16, 116; LOG.md l.62; interview_questions.md l.34; DECISIONS_POWER.md l.51; claims PW-TRF-010; PLAN_TONIGHT_v2 l.136 already says so). |
| N1-027 | RAW, C-a29880e6 | A | PASS | FR 2026-17843, "Executive Order 14421 of August 26, 2026", signed "THE WHITE HOUSE, August 26, 2026". Arithmetic: 26 Aug + 120 d = 24 Dec 2026 (5 + 30 + 31 + 30 + 24 = 120). Correct. Sec. 2(a) "initiated after the date of this order" and "has determined" both present. "as needed" present. |
| N1-028 | RAW | A | PASS | Sec. 5(b) list and the 69 kV / local-distribution exclusion confirmed. |
| N1-029 | RAW, C-171f3664 | A | **PASS-with-correction (NEWS2 6e only)** | Proclamation 11052 of August 6, 2026; 4 Dec 2026 12:01 a.m. ET start confirmed. The MIPs ($21/kg, $100/kg, $0.22/W, $0.38/W) are in **clause (1)(a)**, not "clause 2" as NEWS2 6e says; clause (2) is the start date. claims.csv's note has it right. |
| N1-030 | after tag-strip | A | PASS | Clause (4), 15 percent ad valorem. |
| N1-031 | RAW, C-6b02f07d | B | PASS | "The Republican chair of the Senate Intelligence Committee, US Senator Tom Cotton of Arkansas, urged Lutnick on Thursday to bar CXMT". Reuters. |
| N1-032 | RAW, C-bbc18428 | C | PASS | Investing.com relay of The Information; C is right. |
| N1-033 | after tag-strip, C-b7ed9bbd | D | PASS | JSON-LD datePublished 2026-11-09T21:02:29+00:00 confirmed (before the 12 Nov resignation). Its "left on the cutting room floor" list is GAIN AI / OVERWATCH / CSA, the FY2026 outcome. Agree: do not use. |
| N1-034 | RAW, C-f851c84b | B | PASS | RFA. The analyst is Sylvia Chen of DSET; "one export control officer stationed in Beijing ... worldwide, there are only 15". Jinan listed April 2021. The quoted sentence is RFA's own awkward English; fine as a status statement. |
| N1-035 | RAW, C-3e038eb3 | C | PASS | Page says "AI-translated from Korean. Quotes from foreign sources ... may not reflect exact original wording." C is right. **But note:** the exact Johnson words are in the Semafor capture (B, C-4efb75fd): Johnson "told reporters Thursday that there's 'a developing consensus in Congress' around more chip restrictions". So the article may quote "a developing consensus" on Semafor's authority (B), not on this relay. |

Other checks on NEWS2 prose: Rounds "reinforces", Lieu "fix that in the upcoming National Defense Authorization",
Moolenaar "strongest proponents", Kennedy "I don't know yet", Cramer/Blumenthal/Banks/Warren on testimony, Mast
keeping confidence in Lutnick but not Kessler, Mast's letter asking Kessler for 3 Dec: all present in the cited
captures. Sec. 1a's "SA 6691 submitted and never adopted" is inherited from news.md 6a and not re-verified here.

## 2. Per-row

Current values confirmed in `params/`: `nonfab.rented.rule_prob` PERT 0.03/0.1/0.35 (C); `nonfab.rented.rule_enact_q`
uniform 0/2/4 (D); `nonfab.rented.rule_enact_q.RASA` PERT 0/0/4 (C); `nonfab.licensed.reach.NDAA` PERT 0/0/0.1 (C).

| Row | Proposal | Verdict | Values / reason |
|---|---|---|---|
| `nonfab.rented.rule_prob` | PERT 0.05 / 0.2 / 0.5 | **ADJUST: PERT 0.03 / 0.2 / 0.5** | The low may not rise: 0.03 to 0.05 is a narrowing, and everything new about the rule itself is C (The Information relays, N1-010, N1-032). The high to 0.5 is a widening: allowed. The central: CONVENTIONS sec. 2 l.26-29 lets a research proposal's central become the PERT mode inside the widen-only union of the two ranges when the narrowing evidence is C/D, which is this case; and there is A/B evidence pointing the same way (three House chairs' on-record call for RASA in the NDAA, A, N1-001; Thune B, N1-003; Cotton pressing Commerce, B, N1-031). Log the before-range (0.03/0.1/0.35) in the note. If the lead applies the strict reading of l.24 instead, the fallback is PERT 0.03 / 0.1 / 0.5. Keep the researcher's revert clause (nothing published by end-Jan 2027). |
| `nonfab.rented.rule_enact_q` | PERT 0 / 1 / 4 | **ADJUST: keep uniform 0 / 2 / 4** | A move of the mode toward 0 rests on one anonymous relay ("could be announced this month", C, N1-032) and the researcher's own grade is D. No A/B evidence bears on the quarter of an exogenous Commerce rule. Narrowing a uniform into a PERT with mode 1 is a narrowing on C/D evidence: widen or keep, so keep. Revisit if a Federal Register text appears (then the floor 0 is a fact, not a mode). |
| `nonfab.rented.rule_enact_q.RASA` | keep PERT 0 / 0 / 4 | **ACCEPT** | Nothing new on timing; SA 6211 in no text (confirmed by re-search, N1-020). |
| `nonfab.licensed.reach.NDAA` | keep PERT 0 / 0 / 0.1 | **ACCEPT** | SA 6691's OVERWATCH text is a 15-day certification with no veto (confirmed in C-d953f9bf); sponsors say "codifies" (A). Keep. |
| Baseline retaliation timing (RA7 `p0` / RETALIATION_MAP X20) | 27 Nov 2026 for Ann. 46 para. 2; 10 Jan 2027 for Nos. 55-58, 61, 62 and the rest | **ACCEPT** (A for both dates) | MOFCOM's own pages (N1-021, N1-025). Two caveats to carry in the row note: (i) MOFCOM can still extend Ann. 72 before 27 Nov, so model it as "lapses 27 Nov unless extended", not as a certainty; (ii) the Aug 2023 licensing regime for Ga/Ge applies throughout, so the "return" is of the in-principle refusal, not of a new control. RETALIATION_MAP l.174-179 already carries this. |
| West power notes (`pre_cut`, `west.battery.site_alt` reasons) | EO 14421; "rules due 24 Dec 2026 'as needed'; bans only by Secretary's determination, for transactions initiated after 26 Aug 2026" | **ACCEPT** (A) | All four facts confirmed in FR 2026-17843. Also fix LOG.md l.62 and interview_questions.md l.34, which the researcher did not list. Values stay with the power block. |
| West solar 232 start | 4 Dec 2026, 12:01 a.m. ET; MIP plus 15% duty | **ACCEPT** (A) | Confirms the 10-Q. MIPs are clause (1)(a). |

## 3. Article lines

| # | Verdict | Fix |
|---|---|---|
| 1 | **Reword** | 'no deal yet' is Semafor's paraphrase, not the senators' words; "the Senate's leaders" is loose (Thune and the Armed Services chairman). Safe text below. |
| 2 | **Safe with two fixes** | 'developing consensus' is safe on Semafor (B), keep the quote marks; "three House chairmen have asked for all four" safe (A); "some Democrats want to use as leverage over the Iran war" is safe (Semafor: leverage over Trump, to sunset the Iran war). Fix: NEWS2 sec. 5's companion sentence attributes Mast's 'very likely' to Bloomberg; it is Politico. |
| 3 | **Reword one clause** | "Its secretary is due to testify in December" overstates: he has agreed to appear; the 10 Dec date is the committee's request (B, NBC). The rest is B (Reuters on the Entity List and the ouster talk; NBC/Reuters on 'complete confidence'). |
| 4 | **Reword one phrase** | "which carries everything else to 10 January 2027" overclaims: No. 58 carries the six October instruments; CNA adds the unreliable-entity, control-list, 24%-tariff and port-fee suspensions. Say "the October measures" rather than "everything else". Also make the conditional explicit now, since MOFCOM can extend before 27 Nov. |

Safe versions (paste-ready):

1. "None of the four bills is law. Three of them (AI OVERWATCH, the Chip Security Act and MATCH) sit in the Senate's
   never-adopted manager's package for the defense bill. The House bill carries none of them, and RASA, which passed the
   House 369-22 in January, is in neither. As of 12 November the Senate majority leader and the Armed Services chairman
   acknowledged there was no deal yet to include the chip sections, though the majority leader put a 'high probability'
   on new chip restrictions."
2. As written, with "three House chairmen" kept and no change to the quoted words. (If the Mast 'very likely' line from
   NEWS2 sec. 5 is used, attribute it to Politico, not Bloomberg.)
3. "Commerce, accused of stalling a crackdown on chip diversion, has added no company to its Entity List since October
   2025. Its secretary has agreed to testify before the Senate Banking Committee, which has asked for 10 December, and
   White House officials are reported to be discussing his exit, though the White House says the president has
   'complete confidence' in him."
4. "The truce has a cliff before the vote: China's suspension of its US ban on gallium, germanium and antimony runs only
   to 27 November 2026 and, unless Beijing extends it, lapses then. It was left out of the 9 November extension, which
   carries the October export-control measures to 10 January 2027."

The optional OVERWATCH sentence (remote-access language reported, no text) is safe as written and correctly marked C.

## 4. Corrections the researcher should make to N1 files (not applied by me)

- claims.csv N1-008 `source_title`: Politico (syndicated copy, jingletree.com), not Bloomberg; NEWS2 1c, sec. 3 and sec. 5 likewise.
- claims.csv N1-013 `notes` and NEWS2 2b / "What we could not find": the 3 Dec and 10 Dec requested dates are in the captured NBC piece (B), not uncaptured Politico relays.
- NEWS2 6e: MIPs are clause (1)(a); clause (2) is the start date.
- claims.csv N1-017 and N1-018 `date`: 2026-11-09 and 2026-11-12 (both on the captured pages).
- N1-020 derivation: add 'Remote Access Security' to the searched terms (0 hits in all three texts, confirmed).
- Add LOG.md l.62 and interview_questions.md l.34 to the EO 14420 misnumber list.
