# F2 / CLIFF: the 10 January 2027 cliff, the deal case and the H200 stock

Block F2 (old RA7 + AN1), night of 12-13 Nov 2026. Sources captured with evkit (burner User-Agent, http tier,
`--no-unblock`, 0 Bright Data credits; `research/credits.log`). Claims: `claims.csv` (F2-001..F2-028 sourced, F2-D01..D06
derived), built and quote-checked by `build_claims.py` (34 rows, 0 quote failures). All `unverified`; nothing ingested.
The H200 conversion is in `h200.md`. Grades: A official text/filing, B good press, C one secondary or anonymous source or
arithmetic on A/B, D judgement.

## 1. The cliff: what expires when, and what the truce talks cover

### 1a. Dates (updated to 13 Nov 2026)

| Date | Item | Status | Grade | Claim |
|---|---|---|---|---|
| 18-19 Nov 2026 | Trump-Xi at APEC, Shenzhen (third meeting this year) | scheduled | B | F2-018, F2-007 |
| **27 Nov 2026** | MOFCOM Ann. 72 (suspends Ann. 46 para. 2: the Ga/Ge/Sb/superhard ban to the US) | **lapses unless extended**; not in the 9 Nov package | A/B | N1-021, N1-022 (N1 block) |
| by end Nov | US-China AI incident-channel dialogue | agreed in Sept | B | F2-012 |
| 3 Dec / 10 Dec | Senate Banking: Huang (asked), Lutnick (agreed to appear) | requested dates | B | F2-021 |
| December | Further Trump-Xi meeting expected at the G20 in Miami | expected | B | F2-019 |
| 11 Dec | US government funding expires (NDAA leverage) | | B | N1 1f |
| before end 2026 | Trade council's agriculture working group, first meeting | agreed | B | F2-011 |
| 3 Jan 2027 | New Congress; Democrats won both chambers on 3 Nov | | B | F2-027 |
| **9-10 Jan 2027** | China: 24% tariff suspension; critical-minerals export-control waivers (Ann. 2025 Nos. 55-58, 61-62, incl. the Ann. 61 extraterritorial and tool rules); 11 UEL firms and 16 export-control-list firms; port fees and the shipbuilding probe; **Hanwha Ocean's five US units (extended 9 Nov, two months)**. US: Section 301 port fees (to 9 Jan); **BIS Affiliates rule suspension (to 10 Jan)** | all suspensions, none repealed | B | F2-007, F2-008, F2-009, F2-028 |

Two corrections to RETALIATION_MAP sec. 3: (i) **Hanwha is settled**: China extended the suspension of its
countermeasures against the five Hanwha units by two months on 9 Nov, to about 10 Jan 2027 (Reuters, Xinhua; B). (ii) As
N1 found, "every truce item lands on 9-10 Jan" is wrong for Ann. 72 (27 Nov). Both sides' suspensions now share one
date, 10 Jan, so the cliff is mutual: if the truce lapses, the Affiliates rule and Ann. 61 come back together (Reed
Smith, B: "both ... could go into effect in January if the parties cannot reach a permanent bilateral agreement").

### 1b. What the "working group" covers

- The September summit (eighth round of consultations) set up a **Trade Council**. Its first task is a reciprocal tariff
  cut on about $30bn of goods. Its only named working group is **agriculture** (market access, regulation), meeting
  before year-end. Separately there is an **AI incident channel**, with a follow-up dialogue by end November. (Reuters
  via Engineering News, B; F2-011, F2-012.)
- **No working group on export controls is reported**, and USTR Greer said of the May summit: "We did not talk about chip
  export controls at the meeting" (C, F2-015). CSIS's summit panel read the outcome as a ceasefire extension with "no new
  U.S. export controls on chips" (expectation, not a commitment; capture C-e426973bf083485e).
- The November extensions are framed by MOFCOM as implementing "the consensus reached during the eighth round"
  (F2-010, F2-009). MOFCOM said in September that it expects a further extension "through high-level interactions before
  the end of the year" (investinglive relay, C).
- **So the truce is a sequence of short, dated suspensions** (one year from Nov 2025, then two months from Nov 2026),
  renewed at or before each leader meeting. Since May 2025 every deadline has been rolled over; none has lapsed. Two leader
  meetings (Shenzhen, Miami) fall before 10 Jan.

### 1c. Has Beijing tied the truce to MATCH or RASA since May 2026?

**No such statement found.** What is on record:

| Date | Who | What | Ties to truce? | Grade | Claim |
|---|---|---|---|---|---|
| 25 Apr 2026 | MOFCOM spokesperson | If enacted, the bills "will seriously damage the international economic and trade order"; China "will resolutely take necessary measures" | no | **A** | F2-013 |
| May 2026 (eve of Beijing summit) | MFA, Lin Jian | MATCH shows "overstretching of the concept of national security" | no | C | F2-014 |
| 18 Jul 2026 | Chinese embassy, Liu Chang | Beijing "firmly reject[s]" putting the chip bills in the NDAA | no | C | F2-016 |
| 12 Nov 2026 | MFA, Mao Ning | US should stop "fabricating" spy narratives "as a pretext for imposing a technological blockade"; Beijing willing to implement the leaders' consensus | no; pairs a complaint with continued commitment to the consensus | B | F2-017 |

No MOFCOM statement on RASA was found at all (consistent with RA1: 0/6 rental-or-licensing actions drew a counter).
Since April the threat ("necessary measures") has not been repeated by MOFCOM, and nothing makes the truce's renewal
conditional on the NDAA. The instruments that would carry a threat are on the books: State Council Order 834
(supply-chain security, April) and Decree 835 (malicious entity list, April; RA1-K17). An analyst (Kroeber, Gavekal)
expects the truce to be kept at Shenzhen but warns Beijing "could cut off supplies of rare earths or chipmaking
materials" if MATCH or the Affiliates rule goes ahead (B for the quote; D as a forecast; F2-018).

### 1d. Lutnick, to 13 Nov

- Axios (11 Nov; B that it was reported, C for the events): Lutnick held up Trump's diversion crackdown three times
  (news.md 3a). Reuters (13 Nov): senior White House officials discussing whether he "should be pushed out" (two
  sources; B, F2-020). White House: Trump "maintains complete confidence" (B, F2-022).
- **New since N1:** Lutnick has **agreed to testify** to Senate Banking (Chair Scott asked for 10 Dec); Huang asked for
  3 Dec, and HFAC (Mast) wants a transcribed interview on 1 Dec. Republicans Banks, Tillis, Kennedy and Cramer, and
  Democrats Warren and Blumenthal, want him to testify (B, F2-021, capture C-1b4440c2b5c400cb).
- The Entity List has had **no additions since October 2025** (B, F2-023). That is the executive's quiet concession
  during the truce (X17). Note too: Chinese AI firms are reported to be renting offshore capacity now, ahead of tighter
  remote-access rules (Reuters, B, F2-024): a pull-forward for R1/R2.
- Draft line: N1's option 1 stands, with "has agreed to testify on 10 December" in place of "is called to testify".

## 2. The H200 stock (summary; detail in `h200.md`)

- Reuters (5 Nov, C): about 600,000 H200 in Hong Kong awaiting Beijing's approval. Nvidia 10-Q (A): licensed sales
  "restricted by the PRC government", under 1% of Data Center revenue, $0.4bn charge. Approval history: 400,000
  "conditionally" approved for three firms in Jan 2026 (C), "fewer than 200,000" signalled in July (C), about 10,000 per
  large firm actually let in (C).
- **In model units:** 2.0 quarters of 2027Q1 domestic output (1.3-2.3 on the drawn output row); about 0.15 (0.10-0.23)
  of the frontier-usable stock at 2027Q1; 0.74 (0.63-1.0) of the US licensed cap, so it fits under the cap in about 95%
  of draws (C, F2-D01..D04).
- **Does `concession.licensed_add_fill` high (0.4) cover it?** In size yes (0.78M H100e by year 2, 1.3x the stock), but
  only in fill-state draws (about 20%). In ration-state draws (80%) the deal adds at most 0.14M H100e by year 2. The
  model does not link the deal to Beijing lifting its rationing, and that link is what releasing the stock would be.
  Proposed fix: a `deal_release` variant (h200.md, Proposed rows).

## 3. What a deal would trade

Draws on RA1's fold table (2025 magnets and Nexperia episodes), `retaliation_holds/`, and the precedents below.
"Lasting" = needs a new statute or a formal rescission to undo; "revocable" = undone by an agency or a leader at will, or
lapses by date.

### 3a. What each side can give

| Side | Concession | Lasting or revocable | Precedent | Grade |
|---|---|---|---|---|
| US | **Keep MATCH (and/or RASA) out of the final NDAA**, or strip the dated "shall" | lasting for this Congress (it ends 3 Jan 2027); the new Democratic Congress can re-introduce | none for a bill; closest: the White House reportedly urged Congress to oppose chip-export restrictions (Nov 2025; search result only, not captured) | D |
| US | Slow-walk a MATCH statute: certification, the rule, licences, enforcement | revocable (an agency choice), but it is how a statute folds (X17) | Entity List frozen since Oct 2025 while the truce held (F2-023); Lutnick's three holds (C) | B/C |
| US | Keep the Affiliates rule suspended | revocable, dated (to 10 Jan 2027) | suspended at Busan Nov 2025, extended Nov 2026 (F2-028) | B |
| US | Loosen chip licensing (H200 already; Blackwell-class next) | revocable: an executive rule; licences can be revoked | H20 licence requirement Apr 2025, reversed Jul 2025 "in the trade deal with the magnets"; H200 Dec 2025/Jan 2026 (RA1) | A/B |
| US | Grant servicing licences under MATCH; lighter enforcement | revocable | model's `fold.relief_service.*`; no case yet | D |
| US | Tariff and port-fee suspensions (Section 301 port fees) | revocable, dated | Busan; port fees to 9 Jan 2027 | B |
| US | Lift a specific denial (ZTE-style) | lasting once the order is terminated | ZTE denial order suspended then terminated 2018 for a $1.4bn settlement (Q5-R1-001..003) | B |
| China | **Suspend Ann. 61/62** (extraterritorial rare-earth and tool rules) and the Ga/Ge/Sb ban | revocable, dated: the rules stay on the books; licensing under Ann. 18 (Apr 2025) and the Aug 2023 Ga/Ge regime never lifted | Ann. 72 (Nov 2025, to 27 Nov 2026); Ann. 61 suspension to 10 Jan 2027 (F2-007) | A/B |
| China | General licences / faster approvals for magnets | revocable; flows can be throttled without a new rule | magnet exports -93% in May 2025, back by Jul-Aug after Geneva/London (RA1, B3) | B |
| China | **Let the Hong Kong H200 stock in** (lift rationing) | revocable by CAC/NDRC sign-off; reverses at will | Jan 2026 conditional approval of 400k, then about 10k per firm; customs block 14 Jan 2026 (RA1-K16, F2-001..003) | C |
| China | Drop or pause SAMR/MOFCOM probes of US chip firms; suspend UEL and control-list measures | revocable, dated | UEL/control-list suspensions to 10 Jan 2027 (F2-007, F2-010) | B |
| China | Lift Hanwha and port-fee countermeasures | revocable, dated | two-month extension 9 Nov 2026 (F2-008, F2-009) | B |
| China | Purchases (farm goods; coal 10Mt a year in 2027-28 per the Sept White House list, F2-011 capture) | revocable in practice | Phase One: China bought 58% of its committed purchases in 2020-21 (PIIE, B, F2-026) | B |
| China | Exempt a named firm's supply (Nexperia exemption) | revocable | Nexperia export ban 4 Oct 2025 (RA1); civilian-use exemptions after Busan (from memory, not re-captured tonight) | C |

### 3b. The asymmetry

- **Every Chinese concession on record since 2023 is a suspension with a date, over rules that stay in force.** None
  has been a repeal: Ann. 46 para. 2 (suspended to 27 Nov 2026), Ann. 61 (to 10 Jan 2027), UEL and control-list
  measures (to 10 Jan 2027), Hanwha (to about 10 Jan 2027). The licensing machinery from 2023-25 was never suspended. So
  China can re-impose the cut in days (RA1: median lag 3-5 days) without a new instrument.
- **US executive concessions are as revocable** (H20 then H200 licences, the Affiliates rule suspension, port fees, the
  Entity List freeze). The exception is a statute. Leaving MATCH out of the NDAA, or a MATCH whose certification is
  slow-walked, is the one US concession that outlasts the truce's next date.
- So the deal Beijing is most likely to seek is lasting-for-revocable: drop or neuter the statute (lasting) in exchange
  for extending dated suspensions (revocable). The 2025 record also shows Beijing's own easings drew Chinese
  self-denial, not purchases (RA1 finding 4). A deal that adds licensed chips adds them only if Beijing chooses to buy.
- **What would make a Chinese concession lasting:** repeal of Ann. 61/62 or of the 50% rule, not suspension; or general
  licences with fixed terms. Neither has happened on the record (D that they would).

### 3c. Implications for the model (deal case, X20, X28)

- **`p0` (truce collapse into a TC-depth cut whatever Congress does).** The cliff is mutual and dated; two leader
  meetings come first; every deadline since May 2025 has been rolled. But the one TC-depth event in that period (Ann. 61,
  Oct 2025) answered a US executive action (the Affiliates rule), not Congress, and that rule's suspension ends on the
  same day as China's. After the Huang affair, executive listings (Megaspeed, CXMT) are more likely whatever Congress
  does (Trump re-authorised the crackdown on 5 Nov, Axios, C). Proposed `retal.p0`: 0.08 / 0.2 / 0.4 over the first two
  years (D; anchored on 1 TC-depth event in about 18 months of truce, folded in about 4 weeks).
- **Fold relief:** a deal in this window is likely to be "extend suspensions + no new listings + H200 licences kept",
  not a lifting of tool controls. That matches the model's mild `fold.relief_*` and the SA 6691 ceilings. It is evidence
  against a larger `fold.relief_goods`, not for it.
- **Deal case compute:** a deal adds Chinese compute mainly through the H200 release (h200.md), which the model does
  not tie to the deal.

## Article lines

- "The truce is not a treaty but a stack of dated suspensions, and most of them, on both sides, now expire on 10 January
  2027, a week after the new Congress sits. That includes Washington's own Affiliates rule and Beijing's rare-earth rule
  that answered it."
- "Beijing has not tied the truce to MATCH or RASA in public; its last formal word on MATCH (April) was that it would take
  'necessary measures' if the bill became law. Its leverage does not need a threat: every concession it has made since
  2023 is a suspension that can be reversed in days."
- "A deal would most likely trade something lasting for something revocable: a statute kept out of the defense bill for
  suspensions that run for months. And the chips a deal would release are chips Beijing has so far refused: about 600,000
  H200s reported to be waiting in Hong Kong, roughly two quarters of China's own AI-chip output."

## What we could not find

- Any MOFCOM statement since May 2026 that ties the truce's renewal to MATCH, RASA or the NDAA (searched English and
  Chinese; MOFCOM's English spokesman page could not be fetched: robots.txt unreadable).
- A US or Chinese readout naming an export-control working group; the Trade Council's published mandate (MOFCOM said
  "details to be published later").
- The Federal Register text of the Affiliates-rule extension (FR 2026-22793): the site's robots blocks the tool's path; law
  firms agree on the date.
- Whether Ann. 72 will be extended before 27 Nov (re-check MOFCOM 20-27 Nov; N1).
- The Reuters original of the H200 story, and who owns the stock.
- Lutnick's status after 13 Nov (no resignation found as of this writing).

## Proposed rows

| Row | Current | Proposed (low / central / high) | Unit | Grade | Narrows or widens |
|---|---|---|---|---|---|
| **new** `retal.p0` (blindspots_strategy item 3; R2 trigger matrix) | none (all retaliation charged to the bill) | 0.08 / 0.2 / 0.4 | probability of a TC-depth cut within 2 years absent the bills | D (anchors B: F2-007, F2-028; C: Axios) | new row; lowers the bill's charged share |
| **new** `concession.release_prob` (variant `deal_release`) | none | 0.2 / 0.35 / 0.6 | probability | D (F2-D06) | widens the deal case (more Chinese compute) |
| `concession.licensed_add_fill` | 0 / 0.1 / 0.4 (C) | keep; anchor the high on F2-D05 | x per quarter at 2027Q1 | C | neither |
| `concession.q` | 0.25 / 1 / 12 quarters (placeholder) | keep; note: the next renewal points are 18-19 Nov, December (G20) and 10 Jan, so a deal inside one quarter of a cut is on the record (Geneva 38 days, Busan 26 days) | quarters | B (RA1 fold table) | neither |
| `fold.relief_goods` | 0.2 / 0.6 / 1.0 (C; text ceilings read by default) | keep the text ceilings; evidence here is against raising them: no deal on record has touched tool controls | share | C | neither (argues against widening up) |
| `nonfab.licensed.fill_prob` | 0.03 / 0.12 / 0.7 (D) | keep; Nov 2026 record supports the low central (h200.md) | probability | C | neither |
