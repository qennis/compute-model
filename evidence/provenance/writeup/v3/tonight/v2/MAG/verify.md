# MAG verification (independent verifier, Fable 5.1, 2026-11-13)

Scope: `MAGNETS.md`, `claims.csv` (35 rows), `proposed_rows.csv`, `magnet_per_mw.{py,csv}`, `import_shares.{py,csv}`,
`edgar_rare_earth_mentions.csv`. Nothing of the researcher's was edited. Scratch: `_scratch/ver_MAG/` (`qcheck.py` quote
checker, `mpm_repro.*` re-run of the magnet model). All checks on local captures; one live spot-check of EDGAR full-text search
(five CIKs, burner UA). No Bright Data.

## Method

1. Every quote in `claims.csv` was searched in the evkit capture named in `capture_id` (HTML via BeautifulSoup, PDF via pymupdf,
   whitespace and typographic quotes normalised). The auxiliary quoted strings in `notes` were searched too.
2. Census shares were recomputed from `trade_data/clean/census_us_imports.parquet` (partner `-` = all origins, confirmed to equal
   the sum of named partners); Comtrade rows against `_scratch/MAG/ct1.txt`; hub rows against `trade_data/out/C4_subtier.csv`.
3. `magnet_per_mw.py` was re-run (seed 7): identical output. Two widened variants were run (below).
4. The Carrier and Stamford PDF tables were re-read in full.
5. EDGAR FTS re-queried live for Eaton (CIK 1551182), Trane (1466258), GE Vernova (1996810), Caterpillar (18230) and Regal (82811).

Result: 23 of 23 quotes present verbatim; 12 claims have no capture (search output, computed statistics, derivations), checked by
recomputation. One arithmetic error (MAG-030), one data artefact (MAG-072, 2026), one derivation term that looks too low
(MAG-090 fans/drives), and four proposed rows that narrow on C/D evidence against the range rule.

## 1. Claims

| Claim | Verdict | Grade | Reason |
|---|---|---|---|
| MAG-001 | PASS | A | Verbatim in C-9e3b3b2f91e70b25 (Regal 10-Q Q2 2025). Also present: AMC and IPS segments list "data center" among served markets, so Regal *is* a data-centre-market supplier (bears on article line 2). |
| MAG-002 | PASS | A | Verbatim; both note quotes present. |
| MAG-003 | PASS | A | Verbatim; next sentence ("have increased, and could further increase, costs") present. |
| MAG-004 | PASS | A | Verbatim; Mar-2025 capture C-c7a4a9801c83556f exists. |
| MAG-005 | PASS | A | Verbatim, preceded by "Our supply chain is not dependent on China." The 70% is Bloom's statement about its sub-tier, grade A for the statement only (as the note says). |
| MAG-006 | PASS | A | Verbatim. A company rebuttal of a short report: A for what Bloom says, not for the supply fact (researcher's own caveat holds). |
| MAG-007 | PASS | A | Verbatim (outlook bullet). |
| MAG-008 | PASS | A | Verbatim. |
| MAG-009 | PASS | A | Verbatim. |
| MAG-010 | PASS | A | Verbatim; FY2025 capture C-ab07ffb7214b921c exists; "long qualification periods" present. |
| MAG-011 | PASS | C | `edgar_rare_earth_mentions.csv` lists 37 firms; 14 named zero-hit firms match. Live spot-check: Eaton 0, Trane 0, GE Vernova 0, Caterpillar 0, Regal 16 (8-K earnings releases and 10-Qs). Grade C is right: FTS covers filed documents and exhibits, not call transcripts; immaterial effects need no disclosure. |
| MAG-012 | PASS | A | Verbatim. Not a magnet item (yttrium). |
| **MAG-030** | **FAIL as stated; PASS after correction** | A (source) | The quote is present, but the pairing is wrong. The brochure table has two conditions. IDC1 (35 C ambient): cooling 738.3 / 737.8 kW, total power 184 / 190.6 kW, so **0.249-0.258 kW/kW**. IDC2 (45 C): cooling 587.1 / 546.6 kW, total power **181.6 / 174** kW, so **0.309-0.318**. The researcher divided IDC1 power by IDC2 capacity. Corrected value: **0.25-0.32 kW/kW** (0.35 appears nowhere; "max operation power" 202 kW / 738 kW = 0.27). The downstream factor 0.10 / 0.30 / 0.45 in MAG-090 still brackets the corrected anchor, so MAG-090 does not move on this. `claims.csv` value/low/high and the MAGNETS.md sec. 1 text ("184-191 kW per 547-587 kW", "0.31-0.35") need the fix. |
| MAG-031 | PASS | C | Verbatim (Adamas via Green Car Congress, 2019). Peak-power basis noted correctly. |
| MAG-032 | PASS | B | Verbatim; Moss et al. 0.625-0.85 t/MW present and the review says explicitly it is "for low-speed PM generators". |
| MAG-033 | PASS | B | Verbatim. Nd 2 g per HDD; the review's consumer-electronics class is 28.6 wt% NdPr, so about 7 g magnet: the note's conversion holds. P4A-049 (22 g per enterprise drive, ORNL teardown) is the better anchor for data-centre drives. |
| MAG-034 | PASS | A (sheet) / C (arithmetic) | "AVR Power PMG", "Full Load Excitation Voltage (V) 47", "Full Load Excitation Current (A) 3.9", kW ratings 3340/3520/3520/3232 all present (sheet Rev. D, 28.10.2025). 47 x 3.9 = 183 W. Caveat: that is the exciter-field power the AVR delivers; the PMG is sized to feed it with margin, so order 0.2-0.5 kW. Conclusion (negligible magnet per MW, main field wound) stands. |
| MAG-035 | PASS | C | "Data centers UPS, rectifiers" present in the applications table. |
| MAG-050 | PASS | B | Verbatim. Also in the capture: "$1.4-billion deal", "$620 million loan from the U.S. Department of War's Office of Strategic Capital", "10,000 tons of magnets annually", "$918 million facility", published 18 Nov 2025. No production date, as the note says. |
| MAG-051 | PASS | C | Verbatim; article dated 24 Aug 2023; Baotou INST Magnetic named. A 2023 plan "slated for 2025": C is right. |
| MAG-052 | PASS | B | Verbatim (relaying Business Post / Futubull). |
| MAG-070 | PASS | A | Recomputed: 2025 0.058 (USD 19,927m), Jan-Aug 2026 0.046. Identical. |
| MAG-071 | PASS | A | Recomputed: 0.130 / 0.119. Identical. |
| **MAG-072** | **PASS-with-grade-change** | A (2025) / **withdraw 2026** | 2025: 0.165 on USD 4,848m, fine. The Jan-Aug 2026 figure (0.069 on USD 903m) sits on a break in the series: all-origin imports under HTS 8532.24.0020 fall from USD 385m in Jan 2026 to USD 64-83m a month from Feb 2026 (2025 ran 175-769 a month). An 85% collapse in total MLCC imports is a classification or data-coverage break, not demand or origin shift. Drop the 2026 MLCC share and the sentence "The 2026 MLCC fall is rerouting, not decoupling" (unsupported). Use `low=high=0.165`. |
| MAG-073 | PASS | A | Recomputed: 0.282 / 0.304. Identical. |
| MAG-074 | PASS | A | Recomputed: 0.144 / 0.126. Identical. |
| MAG-075 | PASS | A | Recomputed: 0.130 / 0.119. Identical. |
| MAG-076 | PASS | A | Matches `ct1.txt` (2025: world USD 2,096m, CHN 8.6%, MEX 29 JPN 16 DEU 12). No evkit capture: provenance is the printout only; re-capture when the preview API allows. |
| MAG-077 | PASS | A | Matches (USD 1,739m, CHN 6.1%, MEX 43 JPN 14, BRA 9). Same capture caveat. |
| MAG-078 | PASS | A | Matches (USD 3,755m, CHN 13.6%, MEX 50 ITA 8 CAN 7). Same caveat. |
| MAG-079 | PASS | A | Matches (USD 507m, CHN 0.6%, CAN 43 GBR 22). Same caveat. |
| MAG-080 | PASS | A | `C4_subtier.csv` 2025 magnets: MEX 77.8%, THA 45.6%, MYS 43.3% (hub-reported). Also there: Mexico imported USD 269m of magnets from China and exported USD 7.9m of magnets to the US, so the flow is embedded, as the note argues. |
| **MAG-090** | **PASS-with-adjustment** | D | Re-run reproduces 3.95 / 9.73 / 23.54 kg/MW exactly. Two reservations. (a) The fans-and-drives term 0.2 / 1.5 / 5 kg per MW looks low for air-cooled AI halls: server fans draw roughly 5-10% of IT power, small outer-rotor BLDC fans carry of order 100-500 g of magnet per kW (far above big-motor intensities), and a share of high-static-pressure server fans use bonded NdFeB rather than ferrite, so 1-25 kg/MW is reachable (liquid-cooled racks much less). Widening that term to 0.2 / 2 / 20 gives a total of **6 / 15 / 31 kg/MW** (variant run, same seed). (b) The IEA forecast in the record (P4S-063, B, quote verified 2026-10-27): AI data centres about **3%** of magnet rare-earth demand by 2030. That is an order of magnitude above the researcher's world-market reading (0.02-0.4%), and it is a B source against a D derivation. The difference is probably intensity (the IEA counts the whole data-centre stock and its servers), not an error here, but it means the high end cannot be tightened. Headline "a few kilograms to a few tens of kilograms per MW" survives both. Recommend restating MAG-090 as 4 / 10 / 30 kg/MW, grade D. |
| **MAG-091** | **PASS-with-adjustment** | D | Arithmetic reproduced (10 GW: 0.4-2.1%; 20 GW: 0.7-4.2% of 11,100 t). But 11,100 t is US_EXPOSURE's central with a stated range 5,500-22,200 t (embedded multiple 1-4). At the low denominator and 20 GW the base model gives 1.4-8.6%, the widened-fans variant 2.2-11%. State the central-denominator range and add "under about a tenth on any reading". The 10-20 GW/yr of "US AI build" is itself generous next to BNEF's about 14 GW/yr of all US data-centre additions (GATE-014, MODW), so the shares are, if anything, upper bounds. |
| MAG-092 | PASS | D | Judgement, labelled as such. |

Cross-references checked: P4A-049 (22 g per enterprise HDD, ORNL), P4A-063, P4S-063, P4S-055 (USA Rare Earth 10-Q plus SMM on the
Moog MOU), RMGR-008 (133-200 kt outside China, Neo slide, verified), RNDM-015..022 present in `evidence.csv`. 6,141 t = 2025
all-origin sintered NdFeB imports in `C1_census_ndfeb_tonnes_monthly.csv` (China 5,548 t), confirmed.

## 2. Proposed rows

The range rule (CONVENTIONS.md sec. 2): narrowing a range or moving its central needs grade A/B evidence; on C/D the row takes the
widen-only union of the prior range and the proposal, with the proposal's central as the PERT mode. Every narrowing row below is
graded C or D by the researcher, so none may narrow as proposed.

| Row | Proposed | Verdict | Values | Reason |
|---|---|---|---|---|
| `west.nd_magnet.dc_share` | 0.002 / 0.01 / 0.05, C | **ADJUST** | **0.002 / 0.01 / 0.1** | The evidence is a D derivation (MAG-090) on B/C anchors; the proposal's own grade is C. Rule: union with the prior 0.003 / 0.02 / 0.1, mode at the proposal's 0.01. The high end must stay at 0.1 on the substance too: the IEA's 3% world share (P4S-063, B) is above the proposed top on the world reading, and the US reading with the low denominator and a wider fan term reaches 0.06-0.11. The low end 0.002 is the world-market reading at 10 GW and is a widening, so it is allowed. |
| `west.dy_magnet.dc_share` | 0.001 / 0.005 / 0.05, D | **ADJUST** | **0.001 / 0.005 / 0.1** | Same rule; D evidence (a scaling of MAG-090 by the exposure centrals). Low end widens (allowed); top stays. |
| `west.electronics.china_share` (only if `ai_board` adopted) | 0.1 / 0.35 / 0.7, C | **ADJUST** | **0.1 / 0.35 / 0.8**, conditional | C evidence (Census shares are A, but the step from direct and routed shares to "boards bind, discounted" is judgement). Union with 0.15 / 0.45 / 0.8, mode 0.35. Low end widens. Note the current row's note already rests on the same Census and hub figures; the new information is only that the AI boards leave the row. Without `ai_board`, keep 0.15 / 0.45 / 0.8 (researcher agrees). |
| `west.electronics.dc_share` (only if `ai_board` adopted) | 0.03 / 0.1 / 0.3, D | **ADJUST** | **0.03 / 0.1 / 0.6**, conditional | D, no measured figure (researcher's own words). Union with 0.1 / 0.3 / 0.6, mode 0.1. |
| `west.nd_magnet.exposure` | unchanged | **ACCEPT** | 0.05 / 0.41 / 0.95 | No new share evidence. Correct call. |
| `west.nd_magnet.outbid` | unchanged, evidence to P1a | **ACCEPT** | 0 / 0.3 / 1 | The Regal record (licence rationing hitting high-margin lines for two quarters) is real evidence against a high `outbid` and belongs with P1a. |
| `electronics` three-way split | not proposed | **ACCEPT** | | Reasoning sound: complements, one mechanism, no separate stock or lag evidence. |
| genset / turbine magnet row | not proposed | **ACCEPT** | | MAG-034 supports it: wound-field main machines, PMG pilot exciter of order 0.2-0.5 kW on a 3 MW alternator. |

Corrections to carry into the researcher's files before ingest: MAG-030 value 0.25 / 0.32 (not 0.31 / 0.35) and the matching text
in MAGNETS.md sec. 1; MAG-072 2026 figure withdrawn and the "rerouting" sentence removed from sec. 3; MAG-090 high end 30 kg/MW;
MAG-091 note with the denominator range.

## 3. Article lines

1. **Reword.** "Roughly 1-4%" drops the low end and depends on one denominator. Safe: *"Data centres use strikingly few rare-earth
   magnets. By our bottom-up estimate a new AI hall needs a few kilograms to a few tens of kilograms per megawatt, so even a
   20-gigawatt year of US AI construction would take a few per cent of America's Chinese-made magnet supply, by our estimate
   about 1-5%, and under a tenth on any reading we can construct."*
2. **Reword.** Regal Rexnord lists "data center" among the markets of the two segments concerned, so it *is* a US-listed maker
   serving data-centre equipment; the line as written contradicts itself. "Least price-sensitive" is editorial; Regal's word is
   "higher margin". Safe: *"In the 2025 squeeze, no US-listed maker of data-centre power or cooling equipment reported a
   disruption to its data-centre lines in its filings; fourteen never mentioned rare earths at all. The one motor maker that
   reported lost shipments, Regal Rexnord, lost them in defence and medical, its higher-margin markets, because China's licence
   approvals slowed; its data-centre weakness it put down to project timing."*
3. **Reword.** The first sentence is supported (MAG-001/002 and Ann. 61 Art. 4's case-by-case review); the second is a
   forecast and should read as one. Safe: *"That is the point: in 2025 Beijing rationed magnets by licence and end use, not by
   price. If it wanted to slow the Western build-out through magnets, the instrument would be refusing licences to the firms
   that build data-centre chillers and pumps, not waiting for their chequebooks to run dry."*
4. **Reword.** "Most of those magnets" is not shown: Mexico supplies 29-50% of US imports of motors and chillers (MAG-076..078),
   not most, and US-assembled chillers and pumps carry imported magnets too. The Mexico figure (78%) and the embedded-flow
   point (USD 269m of magnets in, USD 8m out) are solid. Safe: *"Many of those magnets reach US data centres inside motors and
   chillers assembled in Mexico, the largest foreign source of both, which buys about four-fifths of its magnets from China; so
   tariffs and direct import figures understate the exposure."*

## 4. Other notes

- `MAGNETS.md` sec. 1 cites P4S-055 for the Moog / USA Rare Earth CDU-pump MOU; the ledger row P4S-055 is the USA Rare Earth
  10-Q with SMM on the Moog MOU, so the cite holds (B10-035 is the SMM extract).
- The Comtrade rows (MAG-076..079) have no capture; `import_shares.py` hard-codes them from the printout. Fine for tonight, but
  they should be re-captured before ingest or marked provenance "printout".
- The EDGAR table covers 37 firms; the claim's "14 with no mention" is a selection (10 further zero-hit firms are listed, e.g.
  Powell, Amphenol, Jabil). Say "14 of the data-centre equipment makers searched" or give the whole count.
- `edgar_rare_earth_mentions.csv` cites `fts.py` for the CIKs; that script is not in the MAG folder (presumably in `_scratch/MAG`).
