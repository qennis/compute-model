# R3 notes: regulatory texts on servicing (Workstream 2, subsystem "regulation")

Candidates: `r3_candidates.jsonl`, ids W2R3-001 to W2R3-032 (32 rows). Date of work 2026-10-14.

## Access log
- `curl` through the agent proxy returned 403 on every regulator host tried (officielebekendmakingen.nl, rijksoverheid.nl, government.nl, eur-lex, ecfr.gov, congress.gov, federalregister.gov, meti.go.jp, bis.gov). I did not retry or route around it. All primary texts below were opened in the Chrome tab (page text / DOM text), which worked.
- WebFetch refuses to reproduce long verbatim text (returns summaries). I used it only for orientation and for the House Select Committee PDF (W2R3-031, flagged "WebFetch summary; exact wording unverified").
- WebSearch: 7 queries before the shared search budget ran out (the 8th was refused); no further searches possible. Lead URLs below were therefore found by search once, or taken from CTS footnotes.

| Query / source | Result |
|---|---|
| "Regeling geavanceerde productieapparatuur voor halfgeleiders wetten.overheid.nl" | Hit: Staatscourant 2023-18212, 2025-1894, rijksoverheid releases 2023-06-30, 2024-09-06, 2025-01-15 |
| Same + "installatie, bediening, onderhoud of reparatie" | Hit: pointed to kst 22054 384, stcrt 2023 18212 |
| Dutch gov / ASML servicing 1970i 1980i Sept 2024 | Hit (relays only): AJOT, Taipei Times, AOL (Reuters). AJOT blocked for reading by Chrome permission; AOL link dead (404 redirect). Not used. |
| Kamerbrief/Kamervragen servicing Sept 2024 | Hit: berthub.eu relays of 2024D32647 (questions) and 2024D36886 (answers); official text opened at officielebekendmakingen `ah-tk-20242025-176` |
| BIS 2026 / Dec 2024 servicing rule searches (3 queries) | Dead end for rules; the Federal Register API gave the null result (W2R3-025) |
| wetten.overheid.nl BWBR0050950 (guessed ID) | Wrong document (an unrelated prosecution guideline). No wetten.overheid.nl consolidated page was opened for the Regeling; I used the Staatscourant texts instead. |

## What the texts say (all verbatim quotes are in the jsonl)

### Netherlands
1. **2023 Regeling** (Stcrt 2023, 18212; in force 2023-09-01): the licence duty is on exporting "productieapparatuur, programmatuur en technologie" (equipment, software and technology). Annex item 3B001.f.4 (DCO <= 1.50 nm) with software 3D007 and technology 3E005 ("noodzakelijk voor de ontwikkeling, productie of het gebruik"). The 2023 text and its Toelichting say nothing about servicing, maintenance or spare parts, and the Annex of 2023 does not import the EU general notes.
2. **Sept 2024 amendment** (Stcrt 2024, 29008; minister's regulation of 2 Sept 2024, in force the day after publication; government release says 7 Sept 2024): adds 3B801.f.6, DCO > 1.50 and <= 2.40 nm (NXT:1970i/1980i), with 3D806 software and 3E806 technology. The Annex now opens with "Algemene noten, acroniemen, afkortingen en definities in bijlage I ... zijn van overeenkomstige toepassing". This sentence is where the EU General Technology Note and General Software Note enter the Dutch rule. Toelichting: nine licences once, then five a year expected. No servicing text.
3. **Jan 2025 amendment** (Stcrt 2025, 1894; in force 2025-04-01): adds 3B801.f.7 (equipment designed or modified to raise wafers per hour by at least 1% for f.5/f.6 tools) and art. 5a (legal basis also "artikel 2, vijfde lid, van de Wet strategische diensten"). 3B802.c.2 (overlay/focus metrology with accuracy <= 0.5 nm) is in the annex.
4. **Nov 2025 replacement annex** (Stcrt 2025, 38653; in force 2025-11-15): Annex replaced after the EU delegated regulation 2025/2003 moved items into EU Annex I. 3B801.f.6, 3D806, 3E806 survive; the EU list now carries 3B501.f.1.b (I saw 3B501 text in the consolidated EU Annex I but did not read the DCO wording because the page tool blocked that output).
5. **Official ministerial statement on servicing**: Kamervragen Aanhangsel 2024-2025 nr. 176 (answers of 2024-10-04): servicing is controlled "in de vorm van uitvoer van speciaal ontworpen onderdelen, software en technologie"; extended on 7 Sept 2024 to older types of lithography machines "inclusief specifieke reserveonderdelen"; and "De aankondiging van een vergunningplicht betekent niet dat vergunningen ook niet meer verstrekt worden." The answers never mention the minimum-necessary exemption. The government press release of 2024-09-06 contains no word on servicing or spare parts.

### EU
- GTN para 3: "Controls do not apply to that technology which is the minimum necessary for the installation, operation, maintenance (checking) or repair of those goods which are not controlled or whose export has been authorised."
- Annex I definition of "use": operation, installation (including on-site installation), maintenance (checking), repair, **overhaul and refurbishing**. The GTN exemption names four of these six; overhaul and refurbishing are not in it (this is CTS fn.60).
- "Required" is only the portion of technology "peculiarly responsible for achieving or extending the controlled performance levels" (W2R3-004). "Technology" includes "technical assistance" (instructions, skills, training, working knowledge, consulting) (W2R3-004 notes).
- GSN entry c: "minimum necessary object code" for the same four activities, for items "whose export has been authorised" (W2R3-032).
- Export includes electronic and oral transmission of software and technology (Art. 2(2)(d), W2R3-009).

### United States
- 15 CFR 744.6(c)(2)-(3): licence needed for US persons to ship, transfer, or "service, including maintaining, repairing, overhauling, or refurbishing" items not subject to the EAR when destined to an advanced-node fab in D:5 (or Category 3 items for any IC fab where advanced-node status is unknown). Exclusion (d)(4)(i): no licence for natural US persons employed by or acting for companies headquartered in the US or Country Group A:5/A:6. (d)(5): SME servicing (3B001.f.1 etc.) is excluded from (c)(2)(iii) unless at an advanced-node production facility. License review (e)(3): presumption of denial for D:5 entities unless a case-by-case path applies (functional substitute not covered by the rule).
- Dec 2024 rule (89 FR 96790): License Exception RFF bars use of exported items to maintain listed SME (incl. 3B993) at "restricted fabrication facilities"; reporting duties on installation and an annual end-use confirmation during servicing; Red Flags 22-25 make "requests to service, install, upgrade, or otherwise maintain" a trigger for due diligence.
- Oct 2022 preamble confirms the intent: control "support, including the provision of services".
- FDPR: 734.9(k) SME FDP rule product scope covers foreign-made 3B001 tools listed; licence exclusions in 742.6(a)(6)(i)(A)(2) for exporters located in Supplement 4 countries. I found no FDPR text that reaches servicing; Japan and the Netherlands are handled by their own regimes.
- General Prohibition 10 (736.2(b)(10)) forbids servicing any EAR item with knowledge of a violation; CTS proposes it as a unilateral tool. Not applied to DUVi scanners as far as I found.
- 2025-2026: no Federal Register BIS rule on SME servicing found (API query, W2R3-025). Private "is-informed" letters (Hua Hong, April 2026, via CTS fn.125) are not published; I did not open that Reuters article.

### MATCH Act
- S.4281 as introduced 2026-04-13 (Sen. Ricketts; cosponsors Kim, Risch, Schumer at introduction; 11 cosponsors on the page; referred to Banking). Servicing definition (3(g)(13)): "any servicing of equipment or components, whether in-person or remote, including installation, calibration, repair, overhauling, refurbishing, testing, diagnosing, updating software or firmware, training, field services, application support engineering, customization, technical assistance, process adjustments, troubleshooting, and transfer of industry best practices for maintenance."
- "Countrywide controls" = licences "with a policy of denying" for "export, reexport, in-country transfer, or servicing"; excluded: fabs existing at enactment and owned by non-concern-headquartered companies.
- Same definition appears word for word in Senate Amendment 6691 (Wicker) to S.4784, Sec. 6040, in the Congressional Record of 2026-07-14, but there the policy is "presumption of denial" (not "denying"), with a 30-day deferral and a 90-day waiver. That is a materially softer standard: licences stay possible.

### Japan
- METI Q&A (updated 2026-04-23): "use" = operation, installation, maintenance (checking), repair, overhaul, disassembly repair (A1-23). Minimum-necessary technology for installation, operation, maintenance and repair needs no licence, except technology that improves performance or repair know-how equivalent to design/manufacturing technology (A2-10). Object-code programs without source code need no licence (A2-13). Like-for-like repair of returned goods to the original counterparty needs none (A2-14).
- I did not open the Japanese 2023 SME ordinance text or the services notice itself; only the Q&A.

## What the texts imply for corrections ASML may still do (my reading, not stated in the texts)
Class labels from the brief: (a) in-tool automated, (b) fab-run on fab metrology, (c) OEM periodic.

| Correction | Reading | Strength of the text |
|---|---|---|
| Class (a) in-tool corrections and class (b) fab-run process control | Outside every regime read here: no vendor actor, no transfer. The only new hook is the Dutch 3B802.c.2 and EU/US controls on *new* overlay-metrology tools, not on tools already in a fab. | Clear from text |
| Routine hardware repair, module swap | Inside "repair" under GTN/Japan. Needs the tool's export to be authorised, and a parts licence (Kamervragen: "specifieke reserveonderdelen" are licensed since 2024-09-07). | Clear on parts licensing; clear on repair exemption for technology |
| On-site recalibration, alignment, reference-wafer qualification | Only covered if it counts as "maintenance (checking)" or "repair". Not stated either way. The technology is controlled only where "required", meaning peculiarly responsible for the controlled performance (overlay/DCO), which is exactly what calibration to spec is about. Gray zone. Under Japan A2-10, know-how that "improves performance" is excluded. | Ambiguous: no definition of "checking" |
| Software or firmware patches | EU GSN c allows the "minimum necessary object code" for the four activities for authorised tools; Japan A2-13 allows object code without source. Feature or performance upgrades are not included (Dutch 3B801.f.7 licenses throughput kits explicitly). | Clear for object code; "minimum necessary" is undefined |
| Remote diagnosis / support | EU export definition covers electronic and oral transmission of technology; so remote support is "export" of technology and needs the same exemption. Nothing excludes remote from the exemption; nothing grants it. | Moderately clear |
| Overhaul / refurbishment (lens re-polish/re-coat, stage rebuild, chamber rebuilds) | Not covered by the exemption (EU, CTS fn.60); Japan lists "overhaul" and "disassembly repair" inside "use" for definition but exemption wording for min-necessary covers "据付、操作、保守、修理" only. Needs a licence. | Clear |
| Upgrades that increase productivity or capability | Licence-controlled (3B801.f.7; Japan A2-10 carve-out). | Clear |
| Tools exported without authorisation, or modified after export | No exemption (GTN condition); US Red Flags 23-25 apply to US-subject suppliers. | Clear |
| US-person staff or US-origin parts | 744.6 stops US persons from servicing at advanced-node fabs unless the (d)(4) exclusion applies (ASML's staff with Dutch employer qualify). US-content parts can still be separately blocked by licence conditions. | Clear for persons |
| Under MATCH (as introduced or as amended) | Every correction in the definition (calibration, diagnosing, software/firmware, process adjustments, application support, remote work) would need a licence, with denial as policy (S.4281) or presumption (Sec. 6040). No minimum-necessary carve-out in either text. Fabs existing at enactment and non-Chinese-owned are excluded. | Clear from text |

Implication for the drift model: today the legal line is *authorised-export + minimum necessary*, which leaves most class (c) work technically available to ASML for licensed tools, subject to the "required technology" and "checking" interpretation; MATCH removes that line for covered fabs. Overlay-relevant calibration (reference wafers, matched-machine recalibration) is the activity where the text is most ambiguous, and no regulator has said how it reads it.

## Official statement on fraction of the Chinese fleet covered by the exception
None found. The Dutch government has published no count of licensed tools or serviced fabs (Kamervragen 176 gives none). The House Select Committee report gives none. The only fraction statements are CTS's own: p.8 "most controlled DUVi in China were exported under Dutch licenses" and p.38 "A large fraction of controlled DUVi systems now in China were exported under Dutch licenses". Both are CTS inferences (secondary); CTS Appendix E counts ~270 NXT:1980i, 22 NXT:2050i, 6 NXT:2100i, ~45 older DUVi at Chinese-owned fabs (p.39). The 2050i/2100i were imported 2021-2023 "before China-wide restrictions took effect in January 2024" (p.39), i.e. before any Dutch licence duty on them in the 3B801 form (the 2023 rule covered DCO <= 1.50 nm from 2023-09-01), so whether their exports counted as "authorised" is unclear from the text: the 2023 rule needed a licence for the NXT:2000i+ class, and CTS says imports occurred before restrictions took effect. This is a point for the verifier. Do not use CTS's "most" as a measured fraction.

## Gaps and leads (not opened)
- ASML's 2024-09-06 statement on the Dutch rule: not found/opened (B5 also could not open it).
- Reuters (Sept 2024) via AJOT: Chrome returned "Permission denied" for the domain; AOL relay 404. The ministry sentence quoted in B5 ("is vetted under the licensing requirement (and includes)...parts, software and technology developed specially for this equipment") should be treated as unverified here. Kamervragen 176 is the opened primary.
- The Dutch legal basis for services: "Wet strategische diensten" art. 2(5) is cited in Stcrt 2025-1894; the Besluit strategische goederen art. 4 is the base for the Regeling. I did not open those statutes. Whether the *services* law creates a separate licence duty for ASML's Dutch employees servicing in China is unknown; the Regeling's own text is only an export-licence duty.
- The gap between "technology" in the Dutch annex and "export from the Netherlands" (art. 2): a Chinese-based ASML subsidiary's engineers using manuals already in China arguably do not re-export. Not addressed by any text I read.
- BIS "Guidance on Application of General Prohibition 10" (CTS fn.152/153): not opened.
- Reuters 2026-04-28 (US orders chip equipment firms to halt some shipments to Hua Hong): not opened; private orders.
- The status of Sec. 6040 after July 2026 (conference outcome of the FY2027 NDAA): not checked.
- Japan: the METI ordinance revision of July 2023 for SME and the "役務通達" and "使用技術告示" texts; not opened. Japanese Nikon/Canon exposure to China is small per CTS fn.77.
- EU 3B501.f.1.b wording: seen in the consolidated Annex I, not read.
- Supplement No. 4 to Part 742 (country list): not opened.
- No text I found distinguishes in-person from remote work for the Dutch/EU/Japan exemptions; only MATCH does ("whether in-person or remote").

## Summary
Opened and quoted: Dutch Staatscourant 2023-18212, 2024-29008, 2025-1894, 2025-38653; Dutch Kamervragen Aanhangsel 176 (2024-25); EU 2021/821 consolidated (GTN, GSN, "use", "required", "technology", Art. 2(2)(d), Art. 8(3)(f)); eCFR 744.6, 736.2(b)(10), 742.6 and 734.9; Federal Register 2022-21658 and 2024-28270; S.4281 and Sec. 6040 of SA 6691; METI Q&A. No official fleet-coverage fraction exists in what I found.
