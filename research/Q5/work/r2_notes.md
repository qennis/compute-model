# R2 notes: legal ceiling under each MATCH text (running log)

Researcher R2, started 2026-10-15. Tab: own Chrome tab 174387311 (closed at end). Candidates: `r2_candidates.jsonl` (quotes machine-checked against the saved source files, whitespace and quote-normalised, before each was appended).

## 0. Saved texts (`work/sources/`)
| file | content | method | complete? |
|---|---|---|---|
| bill_S4281.txt | S. 4281 IS, full | govinfo HTML, Chrome get_page_text, re-keyed | yes |
| bill_HR8170.txt | H.R. 8170 IH, full | same | yes |
| bill_SA6691_sec6040.txt | SA 6691 sec. 6040 (Cong. Rec. 14 Jul 2026 S3971-72) | govinfo CREC page, isolated chars 270400-287900, get_page_text | sec. 6040 only |
| bill_HSUB.txt | House ANS (20 Apr) + Amdt no. 1 (21 Apr) | docs.house.gov PDFs; same-origin fetch + pdf.js 3.11.174 from cdnjs; text IS extractable (not scanned) | yes, both |
| sa6585_identity_check.txt | SA 6585 (Ricketts-Kim) sec. 1094 identity with sec. 6040 | congress.gov + checksum | comparison only |
| ecra_sections.txt | 50 USC 4812, 4813, 4815, 4821 excerpts | Cornell LII | excerpts |
| pafaca_statute.txt, eo14166_tiktok.txt, tiktok_lawfare_rozenshtein.txt, reuters_scaleback_2026-04-16.txt | background | Chrome | excerpts |
Note: bill files are re-keyed from page text by me (not byte copies). The verifier should treat them as transcriptions: greps work after whitespace normalisation; any quote mismatch should be checked against the live URL.

## 1. Newer versions (checked 2026-10-15)
- govinfo BILLSTATUS (bulk XML, fetched in Chrome): H.R. 8170 latest action 22 Apr 2026 (ordered reported 36-8), record updated 2026-10-02, only text version Introduced in House; S. 4281 latest action 13 Apr 2026, updated 2026-09-15. No reported print, no Senate Banking markup, no committee report.
- S. 4784 (Senate FY27 NDAA): cloture on the motion to proceed not invoked 14 Jul 2026, 50-46 (Record Vote 195); further "Senate amendment submitted" entries on 17 Sep and 29 Sep 2026 (SA 6791-6792 Crapo, 6841-6842 Kelly); 884 amendments listed; record updated 2026-10-15. No conference text. S. 4784 as reported (BILLS-119s4784rs) and H.R. 8800 as engrossed (passed House 22 Jul 2026, 216-212; received in Senate 14 Sep) contain no MATCH text (page search for "Multilateral Alignment", "allied supplier countr").
- NEW vs B1: SA 6585 (Ricketts, Kim; submitted 13 Jul 2026; Cong. Rec. S3782-83; sec. 1094) is the same text as SA 6691 sec. 6040 (identical normalised length 12964 and checksum). So the Senate NDAA text sits in two filed amendments. Both on the table.
- Not checked: congress.gov for post-2 Oct events beyond the bulk records; Senate amendments filed after 13 Jul that may reproduce sec. 6040 (amendment descriptions are empty in the bulk XML). A re-run of the same checksum test on any amendment from Ricketts/Kim/Wicker/Banks after 14 Jul would settle it.

## 2. Findings from going back to the texts that are NOT in B1 (or correct it)
1. Confidential submission (non-publication) of certifications and reports: SA 6691 sec. 6040(e) (and SA 6585 sec. 1094(e)) cover the sec. (a) list, sec. (c) certifications/waiver reports and sec. (d) reports. House Amdt no. 1 adds new sec. 3(j) covering the all-allies certification (f)(2)(A), the waiver determination (g)(1) and the reports (g)(2) and (i). It does NOT cover the (f)(2)(B) list of non-aligned allies. S. 4281 and H.R. 8170 as introduced have no such clause. Effect: a delay or a waiver can be signalled to the committees only, not the public.
2. Waiver prohibition in the House substitute, sec. 3(h): waiver may not be used so that allied controls lack "the same practical effect" or "in a manner that would harm the technology leadership of United States companies in relation to companies from allied supplier countries". B1 mentioned "Sec. 3(h) limits the waiver" without quoting.
3. All three House/Senate-NDAA texts re-incorporate ECRA sec. 1762 (50 USC 4821): H.R. 8170 sec. 3(g), HSUB sec. 3(l), SA 6691 sec. 6040(h). Its subsection (a) exempts functions from APA sections 551, 553-559, 701-706, so no APA suit; 4821(c) requires advance notice to Banking/HFAC of any proposed EAR amendment. S. 4281 has no such clause, but its regulations would be EAR amendments under ECRA so 4821(a) would apply anyway ("functions exercised under this subchapter"). My inference, no case law found.
4. SA 6691 sec. 6040(c)(1) says "update" United States countrywide controls (S. 4281 and H.R. 8170: "apply"/"ensure ... include"; HSUB: "ensure ... include"). "Update" invites a minimal-compliance rule.
5. SA 6691 (c)(2)(B): the 30-day deferral requires only a joint report that the ally "has committed to adopt, or is otherwise expected to adopt" equivalent controls. (c)(3)(B)(ii): "if applicable".
6. HSUB sec. 6(9)(B)(ii) (floor: 3B001, 3B002, 3B993.f.1) has NO "except any item ..." clause, unlike S. 4281 (iii), SA 6691 (ii) and H.R. 8170 (iii) "presumptively". The HSUB's executive discretion is in 3(a)/(b) (what is "key chokepoint", "warrant export controls") and 6(9)(A)(ii) (China "high volume" test; Amdt 1 changes the comparator from the global market leader to "the United States and allied supplier countries").
7. Termination/modification clauses: S. 4281 3(e)(1) and SA 6691 6040(g)(1) need no prior notice to Congress; H.R. 8170 3(f)(1) and HSUB 3(k)(1) require notice (HSUB: with evidence and monitoring mechanisms). HSUB reimposition looks at "licensing administration policies or practices". None of the termination clauses touches the US-equipment layer.
8. Reuters (16 Apr 2026) confirms the servicing "policy of denial" was dropped on purpose in the House substitute (Q5R2-066; secondary source).
9. Covered/key facilities are fixed by statute in all four texts (Q5R2-076 to -079). The executive cannot delist SMIC, Hua Hong and the other named entities; what it controls is the content of the "comprehensive" facility restrictions and the licence policy. SA 6691 names five firms in the text; S. 4281 cross-refers to sec. 5949(j)(3) of the FY2023 NDAA; H.R. 8170 adds "is or ever has been" owned or controlled.
10. SA 6691 sec. 6040(b)(1): the "same practical effect" phrase attaches to the tool controls (A) but not to the facility licence and servicing limb (B). So certifying an ally aligned is harder on servicing than on tools in SA 6691; in S. 4281 test A carries the phrase for both limbs.
11. ZTE 2018 shows the opposite failure of a bounding statute: the Senate NDAA text ("no Federal official may modify any penalty" until 30 days after a certification) was dropped in conference for CFIUS reform (Q5R2-074/-075). None of the four MATCH texts has a "no official may modify" clause.

## 3. Absence checks (grep of saved files, case-insensitive)
- "private" / "civil action": 0 in all four. No private enforcement or right of action in any text.
- "judicial review": S. 4281 0; SA 6691 6040 0; HSUB 1 (heading of 3(l)); HR 8170 1 (heading of 3(g)).
- "sunset"/"cease to have effect": S. 4281 0; SA 6691 6040 0; HSUB 1+1; HR 8170 1+1.
- "exception"/"license exception": 0 in all four. No exception power, no case-by-case national-interest licence exception, no Presidential waiver of the controls themselves. The only waivers extend deadlines.
- "disapproval"/"joint resolution": 0. Congress has no review/disapproval mechanism; reports and certifications go to committees only.
- "national interest": S. 4281 0 ("national security interest" appears in the waivers).

## 4. Central open question (no authority found)
Can ECRA 50 USC 4813(a)(14) (create exceptions to licensing requirements) or the residual power in 4813(a)(16) be used against a later, more specific mandate (a flat "policy of denial")? Text of (a)(16) is limited to action "that is not otherwise prohibited by law", which points to no. I found no CRS report, court decision or law-firm note on specific-versus-general under ECRA or on MATCH itself (searches below). The CSV therefore keeps the exception route out of the "low" (lawful) column and puts it into "central". If the verifier finds authority, move that share.

## 5. How the CSV is defined
- 28 rows = 4 texts x 7 levers. Values are shares (0-1) of the lever's bite the executive could give back without new legislation.
- low = lawful only (rule-writing, definitional latitude, statutory waivers as written, case-by-case licensing inside the stated policy). central = lawful on aggressive but colourable readings (ECRA exceptions allowed; generous equivalence findings; undated rules issued late). high = also non-enforcement (missed dates, minimal rules, licences against policy), i.e. unlawful in form but with no actor in the text able to stop it. Central is therefore NOT a forecast of what the executive does; no prior on folding was used.
- Timing rows: unit is share of a 365-day delay horizon (the param file caps fold.cert_extra_q at 4 quarters).
- needs_congress: n = lawful low is at least 0.4 or the lever is entirely executive-triggered; y = lawful low at or below 0.10 on a lever fixed by "policy of denial"; partly = in between.
- Numbers are my judgement from the text structure (grade C where text is explicit, D where the number rests on the open question above or on facility-restriction practice I could not find). The verifier should treat them as inputs to be challenged, not as sourced facts. Sourced facts are the candidates.

## 6. Precedent summary (what the precedents say about each form of softening)
- Deadline-only waivers (PAFACA 90-day extension; MATCH waivers): lawful, short, report-and-certify (Q5R2-058, -004, -018, -031, -044).
- Non-enforcement of a self-executing statute (EO 14166, 75 days, then further orders; R1 holds the dates): practised, unlawful in form, no court stopped it; reliance protections thin (Q5R2-061 to -064). MATCH is not self-executing, so the equivalent is not issuing or hollowing out the rule; same practical result, but there is no private party with a penalty exposure to reassure.
- Slow-walk of a mandatory sanctions statute (CAATSA 231 Turkey, 17 months; Q5R2-069): corrected only by a second statute with a hard date. China EDD sanctioned (Q5R2-070) shows imposition without waiver also happens.
- Bounded waivers with a report-and-wait or findings requirement (CAATSA 231(d), NDAA 889(d)): Q5R2-067, -068, -071, -072, -073. None of the four MATCH texts has a waiver of the controls themselves.
- ZTE 2018: Congress tried to freeze the executive (Q5R2-074) and failed in conference (Q5R2-075).

## 7. Search log (approximate; pages opened in my Chrome tab, now closed)
Roughly 30 searches/fetches in total, budget 40. Opened: govinfo (S.4281, H.R.8170, BILLSTATUS, CREC 14 Jul 2026, S.4784, H.R.8800), docs.house.gov PDFs (substitute, Amdt 1), congress.gov SA 6585, Cornell LII (50 USC 4812, 4813, 4815, 4821), govinfo PLAW-118publ50 (PAFACA), presidency.ucsb.edu (EO 14166), Lawfare (Rozenshtein), marketscreener (Reuters 16 Apr 2026), govinfo PLAW-115publ232 (sec. 889, sec. 1294), Heritage (CAATSA/India), Van Hollen press release (ZTE amendment), Engadget (20 Jul 2018). Searches not run, or run without a usable hit: CRS on ECRA and statutory mandates; MATCH legal analysis by a law firm; OLC opinion on TikTok non-enforcement; AG letters.

## 8. Unopened leads
- AG letters to TikTok providers (Jan/Feb 2025): muckrock / 9to5mac copies; not opened; the EO text (opened) describes them.
- DoD sec. 889 waiver extensions (PilieroMazza note) and DNI waiver use: not opened; the statute is in sources/ndaa2019_sec889.txt (note: that saved page skips sub-section (e)).
- Whether the ECRA 4815(e) report on Entity List licences was delivered (due 19 Aug 2026).
- CRS reports on ECRA (e.g. IF/R series) and on BIS rulemaking exemptions.
- Later TikTok EO extension dates (R1).
- Text of the 15 Apr 2018 ZTE order (83 FR 17644) and the Jun/Jul 2018 Commerce settlement: only described in the Engadget piece and amendment title.

## 9. Gaps
- SA 6691: only sec. 6040 read, not the rest of the amendment; SA 6585 sec. 1094 compared by checksum, not by eye.
- Bill files are re-keyed transcriptions (see sec. 0); URLs are in the candidates.
- No OLC opinion or AG letter text opened; the non-enforcement legal assessment is a single commentator (Lawfare, Q5R2-063/-064).
- No case law on mandamus or standing under ECRA 4821; the "low litigation risk" call is an inference.
- No source for the EAR meaning of "policy of denial" versus "presumption of denial"; I rely on B1 ambiguity 17 and the plain text.
- Allied-lever lawful ceilings depend on what NL and JP have actually adopted, which I did not assess.

## 10. For account memory (suggestions to the main session)
- Chrome JS tool truncates output at ~1000 chars; isolate the DOM slice and use get_page_text.
- House committee PDFs on docs.house.gov are text-extractable via pdf.js loaded from cdnjs on a same-origin page.
- MATCH family in Oct 2026: nothing has moved since 22 Apr (House committee) / 13 Apr (S.4281); Senate NDAA text sits in two identical amendments (SA 6585, SA 6691 sec. 6040).
