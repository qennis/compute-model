# P1c verification (independent, other model), 2026-11-13

Checked: `COERCION.md`, `claims.csv` (36 rows), `revenue_share.csv`. Method: my own script
(`_scratch/ver_P1c/check.py`, output `check_out.txt`; `aux.py` for note-cited captures and figures) re-extracted every capture
from `evidence/evkit/store` with `pipeline.evkit.extract` and every corpus item from `build/corpus_text` by sha256, and looked
for each quote as a whitespace/quote-normalised substring, printing 250 characters of context either side so the meaning could
be read, not just the match. No re-fetches were needed; no Bright Data; Python -I throughout. Researcher's files untouched.

**Result in one line.** 36/36 quotes present in their captured source (all captures HTTP 200, URL matches the claim, fetched
2026-11-13); all arithmetic and date counts recompute; grades hold with three notes (one upgrade available, two
support-chain cautions); every proposed row is ACCEPT, one with a structural caveat; all three article lines need rewording
(two overclaims, one misattribution of the legal basis).

## 1. Per-claim

| Claim | Quote | Grade | Verdict | Notes |
|---|---|---|---|---|
| P1c-N01 | present (Evertiq, 200) | B | PASS | Context confirms "suspending my order", "show of goodwill", and "the Netherlands pointed to the recent US-China 'Deal on Economic and Trade Relations'". Court measures separate. |
| P1c-N02 | present | B | PASS | "remain in force" refers to the CEO suspension and share administration, as claimed. |
| P1c-N03 | present | B | PASS | DutchNews relaying a December debate; B is right (no Handelingen text). |
| P1c-N04 | present | B | PASS | EUR 6.8bn (DutchNews) vs "approximately $8 billion ... arbitration" (IO+, C-cc83522c68c67f90, checked). Researcher flags the disagreement; keep both. |
| P1c-N05 | present (Caixin) | B | PASS | AFSL basis confirmed in TNW capture (C-0d5ffa9fb308e148: "The lawsuit invokes China's Anti-Foreign Sanctions Law"). NL Times (C-e5958428ae5d1f09) dates it Saturday 23 May 2026; gives "1 billion euros (8 billion yuan)". |
| P1c-N06 | present (Evertiq) | B | PASS | Body says CNY 2.14bn = "approximately EUR 274 million" (headline rounds to 270). Implied rate 7.81 CNY/EUR; Tom's Hardware's $318m implies 6.73 CNY/USD; Caixin's CNY 8bn = $1.2bn implies 6.67. All consistent. |
| P1c-N07 | present (Tom's Hardware) | B | PASS | Names the three managers (CLO, COO, CFO/interim CEO). |
| P1c-N08 | present (Bits&Chips) | B | **PASS-with-grade-change (up)** | The extracted text does carry the date: "Headline ... 4 November 2026 Paul van Gerven". The researcher's note "date not shown in the extracted text; grade C for the date" is wrong; the date can be B. Capture also confirms "Nexperia remains split between its Dutch and Chinese operations". |
| P1c-H01 | present (HKSOA PDF) | B | PASS | Quote is the document title fragment; body confirms "Order of the Ministry of Commerce No. 7 [2025]", "Date of Issuance: November 10, 2025", countermeasures of "Order No. 6 (2025) ... suspended for one year" from Beijing time 10 Nov 2025. B (third-party English rendering) is right. |
| P1c-H02 | present (Reuters via gCaptain) | B | PASS | Same wire: port fees to 10 Jan 2027; "11 US firms on China's unreliable entities list and 16 on its export control list ... suspended through to January 10, 2027"; critical-mineral waivers to 10 Jan 2027. Hanwha "by two months" from the 10 Nov 2025 anniversary = about 10 Jan 2027. |
| P1c-K01 | present (bis.gov) | A | PASS | |
| P1c-K02 | present | B | PASS | |
| P1c-K03 | present (Korea Times/Reuters) | B | PASS | Note the capture's nuance: Kessler "would not allow" expansion "though the department had not formally denied a license". COERCION.md's "Kessler refuses expansion" is slightly stronger than the source; "$45 billion" confirmed. |
| P1c-D01 | present (Reuters via The Standard) | B | PASS | 23 June 2026 was a Tuesday; DutchNews (C-af3a8aadc99a7e2e, 24 Jun) and Bits&Chips (C-7eda1d60b59bae6f) both confirm Pax Silica signed that trip. Note the same Reuters piece says the two governments "disagree on whether ASML should be allowed to sell and service" (so revenue is in the Dutch position too; see article line 2). |
| P1c-D02 | present (IO+) | C | PASS | Relay of FD, no official text; C is right. "$1 billion to $1.5 billion in service revenue" and "up to $9 billion" confirmed. |
| P1c-D03 | present (Export Compliance Daily) | B | PASS | Only the lede is outside the paywall; it carries the quote. |
| P1c-D04 | present | B | PASS | Capture spells the ambassador "Tian" in one place; claim's "Tan Jian" is the correct name. |
| P1c-C01 | present (Xinhua via CTILS) | B | PASS | Names no ally, as the note says. |
| P1c-C02 | present (gov.cn) | A | **PASS, support-chain note** | The gov.cn text is A for the content quoted. The decree number "835" is **not** in the gov.cn capture (it says "a decree of the State Council"); the number comes from MoFo (C-9b41ce13950a5633, "State Council Decree No. 835"), grade B. Fine as written if the number is understood to rest on MoFo. |
| P1c-C03 | present (MoFo) | B | PASS | Capture also confirms Prohibition Execution Orders, malicious-entity list, dawn raids, "potential path to criminal liability", Decree No. 834 (31 Mar 2026). |
| P1c-C04 | present (Asia Times) | B | PASS | |
| P1c-J01 | present (Modern Diplomacy) | C | PASS | Commentary citing Chinese customs not seen at source; C is right. "-51% H1, -81% June", "retracted nothing", Trump's September request all confirmed in capture. |
| P1c-J02 | present (Reuters via The Star) | B | PASS | |
| P1c-J03 | present | B | PASS | |
| P1c-J04 | present (Jiji) | B | PASS | 24 Feb 2026 was a Tuesday, matching "on Tuesday". |
| P1c-S01 | present (Bloomberg via Taipei Times) | B | PASS | Also confirms "ASML ... told its employees in the US to refrain from servicing customers in China". |
| P1c-S02 | present (Asia Times relaying TechNews) | C | PASS | |
| P1c-S03 | present | B | PASS | Capture also has "for a limited number of systems ... Anything else that we have sold, we can install and service." |
| P1c-S04 | present (TrendForce citing Bloomberg) | B | PASS | |
| P1c-S05 | present (20-F 2025 corpus) | A | PASS | |
| P1c-R01 | present (20-F 2025 corpus) | A | PASS | 29.1% / 36.1% confirmed; the countermeasures sentence follows it. 2023 figure checked separately in the 20-F 2023 corpus item (768221bc35e3...): "Customers in China represented 26.3% of our 2023 total net sales". |
| P1c-R02 | present (6-K) | A | PASS | Q3 2026: total net sales 11,662, IBM 3,289 (EUR m) confirmed. |
| P1c-R03 | present (Xenospectrum) | C | **PASS, support-chain note** | 23% / 14% / 42% confirmed in capture (the author derives them from ASML slides). The "about 20% guided for 2026" rests on TrendForce DataTrack (C-019724243e52193e, confirmed: "about 20% of its full-year net sales") **only**: the Takshashila capture (C-229c94e3d07ff594) contains no 20% figure. TrendForce also says China was "approximately 33%" of 2025 revenue, against the 20-F's 29.1%, which justifies C for anything read from it. `revenue_share.csv` row "ASML 2026 guide" should cite TrendForce, not "P1c-R03 notes" generally. |
| P1c-R04 | present (TEL yuho, EDINET corpus) | A | PASS | Recomputed: 832,555 / 2,443,533 = 0.3407; 1,015,060 / 2,431,568 = 0.4175. Denominators are the table's 外部顧客への売上高. Basis "顧客の所在地" as stated. |
| P1c-R05 | present (Lam 10-Q corpus) | A | PASS | 35 / 26 / 43% confirmed. |
| P1c-R06 | present (Legis1) | C | PASS | $110,000 + $30,000 (Girard) = $140,000 confirmed in capture. ASML US LLC listed among associated organisations. |

Cross-references used in `COERCION.md` that I checked: RA1-R08/R09/R10 (Lam 33.8%, KLA 29.8%, AMAT 30.1%; accepted by RA1's
verifier); AL-US-04/07/08/09, AL-NL-14 (present in the allies claims table as described); B17 l.337 (Honda about 110,000
vehicles, B); B19 l.11 (46 days / 18 days / 9 days); N16 in OUTLINE_FINAL (9.16 to 7.33 at year 4, 5.89 to 5.48 at year 2).

## 2. Arithmetic and dates (all recompute)

- Nexperia: 4 Oct to 19 Nov 2025 = 46 days. Busan 30 Oct-1 Nov to 19 Nov = 18-20 days; 10 Nov (US affiliates-rule suspension
  in effect) to 19 Nov = 9 days. The researcher's "9-18 days after the US-China deal" compresses two different anchors; B19's
  wording ("18 days after China's exemptions, 9 days after the US suspension took legal effect") is the precise one. Minor.
- Japan: 7 Nov 2025 to 13 Nov 2026 = 12.2 months; 6 Jan 2026 to 13 Nov 2026 = 10.2 months. OK.
- Entities: section 3 says 20 (24 Feb) + 40 (29 Jun); section 8's table says "80 entities". B19 l.60/62: 20 export-control +
  20 watch-list in February, 20 + 20 in June, i.e. 40 controlled + 40 watched. "80" is right only if the watch list is counted;
  say "40 on the export-control list and 40 more on a watch list".
- Hanwha: one year from 10 Nov 2025, plus two months = about 10 Jan 2027. OK.
- TEL shares, Lam shares, ASML shares, lobbying sum, currency cross-checks: see table.

## 3. Grades

No downgrade needed. One upgrade available (P1c-N08 date to B). Two notes where the chain is weaker than the headline grade
suggests (P1c-C02's decree number rests on MoFo B; P1c-R03's 20% guide rests on a single C relay). The bottom-line grades in
`COERCION.md` ("A/B for the instruments, D for their use against toolmakers") are right.

## 4. Proposed rows

Range rule (CONVENTIONS.md sec. 2): narrowing or moving the central needs a primary source or two independent A/B sources
**on the quantity**; otherwise widen only, with the handoff clause (C/D evidence: widen-only union of ranges, handoff central as
PERT mode). None of P1c's evidence measures a compliance share or a fold probability, so the researcher is right that every
move is a handoff-clause mode move or a hold.

| Row | Proposed | Verdict | Reason / values |
|---|---|---|---|
| `scenario.service_compliance.imposed` (PERT 0.2 / 0.8 / 1) | 0.2 / 0.6 / 1 | **ACCEPT** (mode move under the handoff clause; range 0.2-1 unchanged; grade C, mode placement D; log before-range "0.2 / 0.8 / 1" in the note) | Evidence is A (gov.cn text of the decree) and B (AFSL suit against named managers; granted three-year freeze) for the instruments; nothing measures the share, so the range may not narrow and does not. The current 0.8 mode rests on ASML's compliance with a *US-person* rule (AL-US-08), which, as P1c-S01/S02 show, was met by Americans leaving: that does not transfer to Chinese nationals in Chinese subsidiaries now under Decree 835. Seagate (about 0 for 13 months) already anchors the low end. **Caveat (structural):** `configs/phase8b_changes.yaml` l.298-300 records this row as "tied to `scenario.service_denial.imposed` (same range, comonotonic)". Moving one mode and not the other breaks that tie's "same range" premise. Either move `service_denial.imposed` the same way (the same Chinese legal compulsion applies to local staff under a US-imposed rule) or record the split explicitly in the D-HC note and the register. I lean to moving both; this is the modeler's call. |
| same, coupling: in the retaliation copula, `down` | named variant first, not default | **ACCEPT** as proposed (grade D) | RETALIATION_MAP X24 already asks for exactly this. Use is discretionary and no case against a toolmaker exists, so default-off is right. Check the sign convention in code: "deeper retaliation, lower compliance" must come out as compliance falling with the depth quantile. |
| `allyfold.NL.solo_prob` (PERT 0.02 / 0.1 / 0.35) | hold | **ACCEPT** | Nothing in P1c is a Dutch solo easing of tool rules; Nexperia remains a follow case (N01 confirms the government cited the US-China deal). |
| `allyfold.JP.solo_prob` (PERT 0.02 / 0.1 / 0.45) | hold | **ACCEPT** | Japan's 10-12 month hold is on a Taiwan question, not tool rules; holding, not narrowing, is right. |
| `allyfold.NL.follow_prob` (PERT 0.15 / 0.5 / 0.9) | hold | **ACCEPT** | |
| `allyfold.NL.follow_relief_service` (PERT 0.2 / 0.7 / 1), `.JP.follow_relief_service` (uniform 0.2 / 0.6 / 1) | hold | **ACCEPT** | Researcher's table omits that the JP row is uniform, not PERT; no consequence for a hold. |
| `allyfold.*.solo_u` | keep independent by default; named sensitivity Spearman about +0.3 `down`, beside a hardening case (0) | **ACCEPT** | Section 8's two clean cases do go opposite ways; a default coupling would be judgement on judgement. The hardening case belongs in the same sensitivity report. Note these rows are registered as aleatory uniforms "by construction"; coupling them is a structural change and needs a deviation entry, not a parameter edit. |
| `ally.leakage_ca.NL` / C-B-partial weight | no change; flag for T/F1 | **ACCEPT** | ALLIES.md sec. 2 (1980i, 7 Sep 2024, A) supports the framing that the likely "fold" is loose licensing under an aligned rule, which the model carries as C-A / C-B-partial. |

## 5. Article lines

Line 1 (allies and lost sales): **reword**. "allies have not folded over lost sales" is an absolute drawn from two cases, and
Japan's country-level rare-earth cut is 10 months old (the wider coercion 12). Safe version:
> "On the record so far, no ally has folded over lost sales alone. The Netherlands suspended its Nexperia order only after
> Washington cut its own deal with Beijing, and the Dutch courts kept the substance. Japan has absorbed close to a year of
> Chinese coercion, including rare-earth cuts, without conceding."

Line 2 (sovereignty, ASML's China share, 2027-28 supply, 1980i): **reword in three places**. (a) "sovereignty rather than
revenue": Sjoerdsma's stated objection is sovereignty, but the same Reuters report records the sell-and-service disagreement,
and the FD relay says the government wants the bill off the table; say "stated objection". (b) "from about a third to about a
fifth": 36.1% (2024) and 29.1% (2025) are A; "about a fifth" is 2026 *guidance* relayed by one C source. (c) "cannot meet demand
elsewhere": the 6-K says planned 2027-28 supply "will not fully meet the demand of our customers"; it says nothing about
"elsewhere". Safe version:
> "The Hague's stated objection to MATCH is sovereignty, not revenue. China's share of ASML's sales has already fallen from
> over a third in 2024 to 29% in 2025, with about a fifth guided for 2026, and ASML says its planned 2027-28 supply will not
> fully meet customer demand. So the likelier failure is quiet: allied rules that match on paper and are licensed loosely, as
> the Dutch did with the 1980i from September 2024."

Line 3 (servicing, Decree 835, Nexperia freeze): **reword**. Two problems. (a) Decree 835 bars enforcing a foreign measure
*that Beijing has identified* as unlawful extraterritorial jurisdiction, and gives a right of suit to "affected" citizens and
organisations, not specifically customers; "lets Beijing forbid that" needs the designation step. (b) The Wingtech freeze is
**not** "a case of this kind" under Decree 835: it is an Anti-Foreign Sanctions Law (2021) suit by the *parent company*,
and the freeze is a preservation order on CNY 2.14bn of China equity. The nationality of the field force is D (no filing
counts it). Safe version:
> "The weakest link is servicing. MATCH would ask the China units of ASML and Tokyo Electron, staffed largely by Chinese
> engineers, to stop work. Since April 2026 Chinese law lets Beijing designate such a rule as unlawful, bars anyone in China
> from enforcing it, and lets those affected sue the managers who do. Under the older Anti-Foreign Sanctions Law a Chinese
> court has already frozen CNY 2.1 billion of a Dutch chipmaker's China equity and named three of its managers for carrying
> out Dutch measures."

Also safe, from `COERCION.md` sec. 9: the N16 caution (9.2 to 7.3 months at year 4) is correctly quoted; "probably understates
the effect if the draw is tied to depth" is a claim about a run not yet made and should stay out of the article until it is.

## 6. Small corrections for the researcher's files (not made)

- `claims.csv` P1c-N08 notes: date is in the capture (4 Nov 2026); drop "grade C for the date".
- `claims.csv` P1c-C02 notes: say the decree number comes from MoFo (B); P1c-R03 notes: drop Takshashila as support for 20%.
- `revenue_share.csv` "ASML 2026 guide" row: basis should name TrendForce DataTrack C-019724243e52193e.
- `COERCION.md` sec. 8 table: "80 entities" to "40 listed + 40 watched"; sec. 1 "9-18 days after the US-China deal" to B19's
  two anchors; sec. 4 "Kessler refuses expansion" to "Kessler says he will not allow expansion (no formal denial yet)".
