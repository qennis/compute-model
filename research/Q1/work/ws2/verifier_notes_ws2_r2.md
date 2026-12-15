# WS2 verifier notes, round 2 (filings, official statements, regulation)

Verifier r2, 2026-10-14. Output: `claims_ws2_r2.jsonl`, 27 rows.
- W2-163 to W2-187 are R4's candidates W2R4-001 to 025, in order.
- W2-188 and W2-189 are verifier-added (cand_id V2R2-001/002).
- Decisions and notes are in `v23b_build_ws2.py`.

## Method
- Every source was opened by the verifier in its own Chrome tab, closed at the end.
- Transcripts and HTML pages were checked as follows: whitespace-normalised exact-substring match of each quote fragment, plus full-text term counts for the negative findings.
- Chart labels in ASML decks are rasterised. They were read by eye in the Chrome PDF viewer at 150%.
- Dutch answers were checked on the official HTML publication (zoek.officielebekendmakingen.nl), not the OData PDF.
- The YMTC prospectus PDF host is blocked from the sandbox. It was checked on the same announcement's text via the Eastmoney content API: 80 of 81 text pages, 250k characters.
- No logins and no submissions.

## Counts
| status | A | B | C | D | total |
|---|---|---|---|---|---|
| accepted | 2 | 0 | 7 | 0 | 9 |
| corrected | 8 | 0 | 9 | 0 | 17 |
| rejected | 1 | 0 | 0 | 0 | 1 |
| **total** | 11 | 0 | 16 | 0 | 27 |

Every quote was found verbatim. Nothing was fabricated.

The one rejection is W2R4-022 (OnPulse banner), a duplicate of W2-109.

The corrections are:
- **YMTC "spares" (W2-182/183).** The prospectus says the growth of 备品备件 is "mainly due to purchases of system-level product materials". So the category is not equipment-maintenance spares. Traders' share of the top spares suppliers is 79%, not about 2/3.
- **Speakers and dates.**
  - AGM 2025: the speaker was Supervisory Board chair Nils Andersen, on 23 Apr 2025.
  - AGM 2026: the speaker was CFO Dassen, on 22 Apr 2026.
- **Scope relabels.** IBM statements are worldwide, so they are relabelled ASML company (W2-163, 170, 171).
- **Value fix.** W2-164 changes from 1,444 to 1,443.
- **Cymer offices.** Cymer lists 8 offices, not 7 (W2-186).
- **Jiangsu Fengyue.** XLR is Cymer's ArFi family. Jiangsu Fengyue therefore does claim ArFi-family refurbishment, but generically (W2-187).
- **Dutch answers.** URLs were moved to the official publications (1903 and 2251).

## What round 2 changes

### 1. China IBM series (service + field options), derived, grade C
Method: China total net sales (20-F, by customer-facility location, A) minus China share of net system sales (ASML deck pies, ship-to, A) times net system sales (A). Range = ±0.5 pt rounding of the integer share only.

| year | China share of system sales | China IBM, EUR m (central) | range | % of ASML IBM | % of China total sales | claim |
|---|---|---|---|---|---|---|
| 2022 | 14% | 756 | 679–833 | 13.2% (11.8–14.5) | 25.9% | W2-189 |
| 2023 | 29% | 890 | 780–999 | 15.8% (13.9–17.8) | 12.3% | W2-189 |
| 2024 | 41% | 1,270 | 1,161–1,379 | 19.6% (17.9–21.2) | 12.5% | W2-165 |
| 2025 | 33% | 1,443 | 1,321–1,566 | 17.6% (16.1–19.1) | 15.2% | W2-164 |

- **Inputs are now all primary.**
  - The 33% and 41% are on the Q4 2025 deck p.9 (W2-163, A).
  - The 29% and 14% are on the Q4 2023 deck p.10 (W2-188, A, verifier-found). This fills the 2023 gap.
  - CTS's EUR 1.44bn (fn 80) is reproduced exactly.
- **Systematic error is larger than the rounding band.** It comes from mixing the ship-to and customer-facility geographic bases, and it is not quantified.
  - A cautious reading: about EUR 0.75–0.85bn (2022), 0.8–1.0bn (2023), 1.15–1.4bn (2024), 1.3–1.6bn (2025).
  - Treat each value as uncertain by ±0.3bn.
- **Composition.** IBM includes upgrades, and ASML says IBM growth is upgrade-led (W2-057, W2-170). No service-versus-field-option split exists in any opened document. The Capital Markets Day Nov 2024 slides were not opened.
- **Reading.** China IBM roughly doubled from 2022 to 2025 while China system sales fell after 2024. Most of China IBM is likely ordinary service and spares on a ~1,400-tool base. This is consistent with the "$1–1.5bn service revenue" figure that FD relays (W2-130).

### 2. ASML statements on MATCH and servicing (all C, third-party transcript hosts)
- **AGM 2026, 22 Apr (W2-166), CFO Dassen.**
  - This is the only management mention of the MATCH Act found.
  - Dassen says "we don't write the rules" and "I cannot definitively tell you whether or not export controls will be further expanded". He adds that much still needs to be reconciled between House, Senate and administration, and that "the need for capacity remains".
  - He says nothing on servicing mechanics, licences or China fleet coverage.
- **Earnings calls Q3 2025, Q4 2025, Q1 2026, Q2 2026 and Q3 2026.**
  - Zero hits in each for MATCH, Congress, legislation, licence and Dutch (W2-168, 172, 173, 174).
  - The only export-control sentence is Q1 2026: the guidance bandwidth "accommodates potential outcomes of ongoing discussions around export control".
- **AGM 2025, 23 Apr (W2-175), chair Andersen.** Without ASML service, EUV tools would "with high probability" stop functioning because they "require a lot of care every day". ASML has no kill switch. This is EUV only.
- **AGM 2026, wafer stage (W2-167).** Diagnosing one wafer-stage failure took more than 10 hours for an ASML specialist, versus 8 minutes with an ML model. This is a single anecdote, ASML-wide. It is qualitative support that root-causing stage failures is class (c) OEM expertise.

### 3. Dutch government statements (A, official publications)
- **Ah-TK 2025-2026 nr. 1903 (12 May 2026, W2-177..180).**
  - MATCH "could mean" a licence for maintenance at certain end users, including for already-delivered machines, with "presumption of denial".
  - Final impact depends on implementing regulations and exceptions.
  - The government objects to the extraterritoriality and has raised it in Washington.
  - Policy is case-by-case, and "export control is not an export ban".
  - The wording "presumption of denial" matches the NDAA Sec. 6040 version (W2-160), not S.4281's "policy of denying" (W2-148).
  - The government did not answer the MP's contract-breach question.
- **Nr. 2251 (15 Jun 2026, W2-181).** This largely restates nr. 1903. It again does not address contract-breach liability. It mentions China's decree on countering foreign extraterritorial measures.
- **Still not found anywhere:** a count of Dutch service licences granted or denied for China, or any statement that service licences lapsed.

### 4. Customer filings
- **YMTC prospectus:** ASML 0, 阿斯麦 0, 维保 0, 售后服务 0. No ASML service fee is disclosed.
  - The 备品备件 line (RMB 3.7bn → 8.4bn, 2023-2025) is real (A) but mixes in system-level product materials, so it is not a tool-spares indicator.
  - Spares come largely via traders: 79% of the top-3 spares suppliers' spend in 2025. One trader was 23% of all Q1 2026 purchases.
  - This is context only.
- **SMIC 2026 interim:** a dead end (researcher). Not re-opened; negative finding only.

### 5. Cymer in China
- **Offices.** One China office, in Shanghai Zhangjiang (W2-186). Cymer lists 8 offices worldwide. No staff count is given.
- **Fleet support.** Cymer "maintains" fleets up to 20 years old (W2-185, A).
- **OnPulse.** The OnPulse stats are a duplicate of W2-109. They are undated and give no China split.
- **Chinese third party.** Jiangsu Fengyue (Wuxi) advertises refurbishment, spares and diagnostics for Cymer ELS-5000/6000/7000, XLA and XLR. It aims to break the "Cymer OEM chokehold" (W2-187, C, self-description, no models or customers named).

## Disagreements and cautions (new)
1. **China share framing.** "33% of revenue" (Dutch MP, press) is the system-sales share. The total-sales share is 29.1%.
2. **2026 China ~20%.** ASML describes it as a share of total net sales and equates it with the system backlog share (W2-173). The two bases are conflated in the CFO's own wording.
3. **YMTC 备品备件.** It is not equipment spares (see above). Do not use it as a proxy for spares stockpiling.
4. **The "Field Service Engineer – Excimer, Beijing" Liepin lead** (R4 notes) remains unopened. It is a lead, not evidence.

## Remaining gaps
- **Dutch licence counts.** Probably only via a Woo request or the annual Jaarverslag strategische goederen (not opened).
- **Capital Markets Day Nov 2024 slides.** Needed for a service-versus-upgrade split of IBM.
- **Customer-side filings.** SMIC 2025 annual report, Hua Hong and CXMT filings. Chinese tenders (中国国际招标网/ccgp) for ASML service contracts. Tender sites need logins, so this is not done.
- **20-F FY2025 risk-factor text** on service licences (round-1 W2-011 covers the US part).
- **Legal questions.** These remain open: the GTN "authorised" status of pre-Sep-2023 NXT:2000i+ exports, and the meaning of "maintenance (checking)".

## Saturation judgement
**Near saturation for public ASML and Dutch-government text.**
- Five consecutive earnings calls and two AGMs contain no servicing or licence substance.
- The Dutch government's answers repeat themselves.
- The China IBM series is now complete for 2022–2025 from primary inputs. Its main uncertainty is methodological (basis mismatch), and no further public document resolves it.

**Remaining value lies outside filings:**
- Woo requests for licence counts.
- Customer tender records.
- Interviews (B5 question list) on contract coverage and the effect of the Sept 2024 Dutch licence regime on service practice.

A third filings pass would have low expected yield.
