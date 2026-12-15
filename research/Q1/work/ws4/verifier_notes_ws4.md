# WS4 verifier notes: past cases and third parties

Verifier, 2026-10-14. Inputs: `r1/r2/r3_candidates.jsonl` (30 + 24 + 18 = 72), the three researcher notes, B13/B13b/B5/B18, CTS pp. 38-45. Output: `claims_ws4.jsonl` (72 rows, W4-001 to W4-072, in R1, R2, R3 order). Builder: `v4_build.py` (all decisions sit in it, one line per candidate).

## Method and team decisions

- **Every source was reopened.** In Chrome I loaded each page in my own tab and matched quotes character for character against `innerText`. I did not rely on a model summary. PDFs (AEI) were checked by decoding the PDF's text streams in the browser. Where Chrome could not load a page (Kommersant is DNS-blocked from this browser, Habr rate-limited, the SCMP 2018 piece paywalled), I used WebFetch quote extraction. Those rows say so and are capped at C.
- **The FT original was opened.** The plain ft.com URL redirects to a paywall. The syndication link in CTS note 134 (`...?syn-25a6b1a6=1`) shows the full text without a login. The archive.org copy sits behind a Cloudflare challenge, which I did not attempt. Quotes from the FT are kept short.
- **Relays of one story count as one source.** FT Dec 2025 (Chip Briefing, Cryptopolitan, 3DNews, RTP, AEI, Tom's, CTS) is one source. Trouw Sept 2024 (Tom's, Moscow Times, Euromaidan, NOS) is one. Ekonomichna Pravda Jan 2024 (Ukrainska Pravda, OCCRP RU, The Insider) is one. AEI's six-month interval is a relay of CNAS, so that is one source too.
- **Provenance for news** is `independent`. `third-party commercial` is reserved for vendors, brokers and job postings. ASML statements reported in news are tagged `official`, with grade C because they reach us second-hand.
- **Proxy quality** is flagged in every PAS 5500 row. A dry stepper/scanner from the 1990s or 2000s is a poor proxy for NXT immersion: it has no immersion hood or NXT encoder grid, and its overlay and focus budgets are about 10x looser.
- **Hiring for X is not doing X.** The BNE (新毅东) postings are graded C as statements of intent, with no claim of capability.

## Counts

| Status | n |
|---|---|
| accepted | 45 |
| corrected | 22 |
| rejected | 5 |

Grades, non-rejected rows only: A 16, B 2, C 35, D 14. Including rejected rows: A 16, B 2, C 36, D 18.

The 5 rejected rows:
- W4-012: Sweetspot's AI summary of the NIST notice. It duplicates W4-029, the SAM.gov original.
- W4-032: Cryptopolitan's FT relay. It overstates the FT: it says SMIC and Huawei use the retrofitted tools.
- W4-033: 3DNews, which could not be opened, and the FT original supersedes it.
- W4-054: ijiwei, which could not be opened. The same point is supported by LTN in W4-071.
- W4-055: the SCMP/Bloomberg 2018 claim that ASML "pulled out within days". Neither the phrase nor ASML appears in the accessible text.

Main corrections:
- **FT original replaces the relays** (W4-031, W4-034, W4-069).
- **AEI's six-month interval is footnoted after all.** The footnote leads to an anonymous expert quoted by CNAS (W4-035).
- **ASML PAS 5500 software licence, section 18** (W4-005). It is "paid-up", "revocable only in the event of default", "site-specific" and "nontransferable".
- **Date fixes:** SCMP YMTC piece 2023-09-20 (W4-049); ithome 2021-09-17 (W4-051); Kommersant 2023-12-19 and 2021-02-26 (W4-065, -066); Huxiu 2026-09-29 (W4-058).
- **Quotes replaced or dropped** where the researcher's wording was not on the page: W4-049, W4-056, W4-071, and the "continued access to ASML equipment and maintenance" phrase in W4-040.

## Main findings by grade

**A (OEM or regulator text, opened)**
- **The independent servicer model for old ASML tools.** The 2021 NIST notice and the 2024 NIST sole-source notice (W4-011, W4-029) require engineers "fully trained through ASML", "access to any special tooling", and software updates and patches. Under the 2024 notice, the service goes to ASML US LLC if no alternate source appears.
- **PAS 5500 licence and keys** (W4-005, -006). The software is under a paid-up, site-specific, non-transferable licence. Options are unlocked by per-stepper configuration keys. Nothing found makes the tool time out without ASML.
- **PAS 5500 maintenance and data link** (W4-009, -010). Monthly plus quarterly periodic maintenance is in the OEM package. ASML collects data remotely for as long as the customer owns or operates the tool.
- **IQC spec line, "Machine Focus: ± 0.1 µm per month"** (W4-007). It is ambiguous and a PAS i-line figure, so it cannot be transferred to NXT.
- **Light-source OEM service loops.** Cymer refurbishes chambers in-house through core return, and OnPulse is tied to monitoring (W4-020, -021). Gigaphoton plans parts from remote monitoring of every source (W4-025).
- **ASML-gated support infrastructure** (W4-022). CustomerNet software tools, training centres and relocation tooling are all ASML's.
- **NXT upgrades** come through SNEP packages from ASML (W4-030).

**B**
- The Dutch 1% cap on ASML throughput upgrades for China (FT plus CTS p.42; W4-034). FT's wording may extend the cap to overlay; CTS says throughput.
- The Dutch licence requirement for servicing, parts and software of 1970i/1980i tools from 6 Sept 2024 (Reuters plus CTS p.38; W4-046). The date itself rests on Reuters alone.

**C, main ones**
- **FT Dec 2025** (W4-031). Secondary-market stages, lenses and alignment sensors were fitted by "third-party companies" doing on-site engineering. There are no numbers, no named vendor or fab, and no nationality for the third parties.
- **Wennink, April 2024** (W4-045): US-content spares are barred for "a limited number of systems".
- **YMTC spare parts** (W4-042): 40.99% to 58.99% of raw-material purchases between 2023 and 2026Q1, with the largest supplier a trader.
- **Trouw, Russia** (W4-059): at least 170 PAS 5500 parts shipments between Feb 2022 and Dec 2023.
- **Jinhua** (W4-057, -058): stable at about 40k wafers a month by 2026, after taking imported tools apart.
- **EOTS** (W4-003, -004, -023, -024): absorbed into ASML in July 2023.
- **BNE hiring** (W4-015, -016).

**D**
- AEI/CNAS: ASML maintenance "about every six months", from one anonymous expert (W4-035).
- "a machine can break down after only a year" (Euromaidan; W4-060).
- TrendForce's "as early as 2025" (W4-047). This is a forecast inferred from the date the licences expire.
- The Asia Times claim that stages need vendor software keys to recalibrate (W4-052).
- The Wccftech broken-tool rumour (W4-070).

## Disagreements between sources

- **Did SMIC and Huawei upgrade?** Cryptopolitan and MEXC say yes. The FT says it is "unclear if they have secured further component upgrades". The FT wins.
- **Who did the work, and what work?** CTS p.42 says "Chinese vendors for installation and servicing". The FT says "third-party companies provided on-site engineering to upgrade". It gives no nationality and does not use the word "servicing". CTS overstates.
- **What does the 1% cap cover?** FT's sentence can be read as covering overlay and throughput; CTS says throughput (3B801.f.7).
- **Mikron's lithography toolset.** The Insider says STMicroelectronics equipment, Kyiv Post says Screen SOKUDO (a track, not a scanner) plus an ASML tool, and BFM says "Western". None names a scanner model.
- **Jinhua's "fully domestic" line** (Huxiu) cannot be squared with any known domestic DRAM-capable scanner. The source of its lithography is unexplained.
- **Six-month OEM maintenance** (CNAS, anonymous) against the ASML PAS 5500 package, which has monthly plus quarterly periodic maintenance (W4-010), and against the B13b position that daily baselining is automated. These are different kinds of task, so they do not truly conflict. The six-month figure has no stated content.

## Per case

### 1. Third-party servicers and refurbishers (outside China)
- **Period:** 2010 to 2023 (EOTS independent), then 2023 onward (EOTS inside ASML MPS).
- **Tools:** PAS 2500, 5000 and 5500 only. No independent servicer of XT, NXT or immersion tools was found anywhere outside China. No third-party rebuilder of Cymer or Gigaphoton chambers, line-narrowing modules or projection lenses was found.
- **What was lost and what the fab did:** university and government fabs (CMU, NIST) bought third-party PM and repair for PAS tools. By 2024 NIST expected to sole-source to ASML.
- **What independents could do:** module repair and exchange for robots, power, PCBs, TCUs, shutters and REMA, with an average turnaround of 3-4 weeks. This depended on an in-house test stepper, ASML-trained ex-staff and customer-side ASML software access.
- **Verified effects:** none quantified. EOTS offers "no guarantees of response time or uptimes" for PAS 2500/5000.
- **Proxy quality for NXT immersion:** poor. The lens, stage, encoder and light source, which are the modules that matter for NXT drift, were never in the independent scope.

### 2. China: NXT:1980i upgrades by third parties (FT, 18/19 Dec 2025)
- **Period:** before Dec 2025. ASML service was still running.
- **Tools:** NXT:1980i.
- **Support lost:** none. What was barred was OEM upgrades beyond 1%.
- **What the fabs did:** bought stages, lenses and alignment sensors on the secondary market, sourced overseas and shipped to China. "Third-party companies" provided on-site engineering.
- **Verified effects:** qualitative only. The upgrades "bolstered the performance" and let fabs "mitigate some of these constraints and raise output". No time-to-effect and no numbers.
- **Proxy quality:** high on platform (same tool) but the wrong question. It shows non-OEM teams can swap and commission major NXT modules **while ASML still services the fleet**. It says nothing about degradation without service, or about who recalibrated against what reference.
- **Corroboration:** none independent. Every relay traces to the FT. A separate FT piece (Sept 2026, through TNW) says Zeiss lenses can be had on China's secondary market.

### 3. October 2022 withdrawal of US persons (YMTC, SMIC)
- **Period:** Oct 2022 to 2023.
- **Tools:** US etch, deposition and metrology (KLA, Lam, Applied). **Not scanners.** Dutch and Japanese staff stayed (W4-040). YMTC was "not short of exposure tools" (W4-071).
- **Support lost:** "dozens" of KLA and Lam support staff at YMTC, and upgrades paused (W4-038). All US personnel were pulled at controlled fabs (W4-040).
- **What the fabs did:** Naura replaced US tools at YMTC (W4-040). YMTC worked with domestic suppliers, including a Beijing company, to replace US parts (W4-049). Spare parts went through trading companies (W4-042). The YMTC chairman asked vendors to buy back tools YMTC could not use (W4-041).
- **Verified effects:** none for scanners. Prior passes (B5, B18) record about 2-4 quarters of disruption at YMTC and then recovery.
- **Proxy quality for NXT:** low, because these are different tool classes and the lithography vendor kept servicing.

### 4. SMIC 2025Q1 maintenance incident
- More than a month of yield trouble during annual maintenance and new-tool validation (Tom's/DigiTimes, W4-043).
- No tools are named and no lithography link is made.

### 5. ASML access limits in China
- **April 2024:** Wennink says US-content spares are barred for "a limited number of systems" (W4-045).
- **6 Sept 2024:** a Dutch licence is required for servicing, parts and software of 1970i/1980i tools (W4-046).
- **Aug 2024:** Bloomberg reports licences expiring at end-2024 that might not be renewed (W4-047). No follow-up report found of any tool stopping.
- **Dec 2025:** BIS was probing ASML's China servicing support (FT, W4-031).
- No fab-level denial of service has been documented.

### 6. Russia after Feb 2022 (Mikron, Angstrem-T/NM-Tech and others)
- **Period:** Feb 2022 to 2024+. Angstrem-T reportedly lost OEM maintenance after the 2014-16 sanctions (W4-063).
- **Tools:** PAS 5500-class ASML tools from the late 1990s and early 2000s. Five ASML installations from 365 to 193 nm are reported, at NIISI, Mapper, the Zelenograd Nanotechnology Center and Mikron (The Insider relaying Ekonomichna Pravda, W4-062). Plus non-ASML tools.
- **Support lost:** ASML says it does not service the tools there (W4-062).
- **What the fabs did:**
  - Bought spare parts at least 170 times through Chinese intermediaries, Feb 2022 to Dec 2023 (W4-059).
  - Bought used ASML items worth $1.8m from Aug 2023 ("construction set", W4-061).
  - Bought used tools on the secondary market (Mikron, W4-065).
  - Replaced Western tools with Chinese and Belarusian ones (W4-064).
  - Bought Planar steppers (Kremniy EL, W4-067).
- **Verified effects:** no uptime, yield or overlay figure anywhere. NM-Tech was still "debugging and restoring" equipment in 2023, after Angstrem-T stopped in about 2019 (W4-065, -066), which puts restoration of an idled fab at 2-4 years. Lead, wording unverified: Kommersant says the early-2023 shortage of passport chips was partly blamed on re-tuning equipment at Mikron.
- **Proxy quality:** poor. These are dry tools 20-30 years old with loose budgets and a large grey-market supply of PAS parts.

### 7. Fujian Jinhua (Oct 2018 onward)
- **Period:** cut off in Oct 2018 during ramp, before volume production.
- **Support lost:** US vendors and "even European suppliers skipped town" (W4-056). ASML is not named in the accessible text.
- **What the fab did:** took imported tools apart to study them, then built a mature-node line with AMEC and Naura (W4-058).
- **Verified effects:** "tool supply cut, line stopped". Output was stable at about 40k wafers a month by 2026, against a 60k target (W4-057, -058). That is about 7 years to stable output.
- **Proxy quality:** very low. This was a ramp-stage cut-off, so the tools were never in service, and the lithography source after 2018 is unknown.

### 8. Others
- Belarus Integral: output and profit grew; nothing on tools (W4-068).
- SCL Mohali: spends ₹127 crore a year maintaining old equipment, and the new tender requires 10 years of OEM support for refurbished tools (W4-072). This is an age-cost datum, not an orphaned fleet.
- No usable source for Iran, Qimonda or East Germany.

## Whole-tool evidence usable for a top-down bracket

**There is no measured whole-tool degradation for any scanner run without OEM service, for immersion or for dry tools.** What exists is listed below. None of it should set a quantitative rate.

| Item | What it says | Grade | Usable as |
|---|---|---|---|
| CNAS Insights 2025-12-19 (relayed by AEI p.5) | ASML maintains tools "about every six months" (one anonymous expert). The authors add that a cut-off "would significantly degrade its DUVi fleet in just a year". | D | At most a fast-end story to test in interviews. No content, tolerance or metric. |
| Euromaidan/Trouw 2024 | "Without new spare parts, a machine can break down after only a year, experts say" (PAS 5500) | D | Same. It is also a parts claim, not a service claim. |
| TrendForce/Bloomberg Aug 2024 | Tools "may be unable to function properly as early as 2025" if licences lapse | D | A forecast. No stoppage reported through Oct 2026, but no follow-up exists to say whether licences lapsed. |
| Russia PAS fleet 2022-2024 | Still in use 2-3 years after the cut-off, kept going on grey-market parts (Trouw: at least 170 shipments) | C (qualitative) | A weak lower bound: dry PAS-era tools did not collapse within about 2.5 years when grey-market parts were available. Poor proxy for NXT. |
| CTS n.118 | Availability "dips from the typical ~97% to ~90%" | an assumption, not data | Do not use as evidence. |
| FT Dec 2025 | Non-OEM teams commission bought-in NXT modules | C | Supports a non-zero `china_recal` for module swaps. It is not a decay rate. |

Bottom line: the only "within a year" claims come from anonymous experts (D). The only real-world observation, Russia's dry fleet, points the other way, and its proxy quality is poor. No top-down bracket for NXT immersion can be built from public sources found in WS4.

## Consolidated interview leads (public roles; contact routes are public)

| Person | Affiliation / role | Why relevant | Public route | Subsystem questions |
|---|---|---|---|---|
| Michelle Nie, Autumn Dorsey, Janet Egan | CNAS (authors of the CNAS Insight, 19 Dec 2025) | Their unnamed expert is the source of the "every six months" and "degrade in a year" claims | CNAS staff pages | What the six-monthly task is; whether it is condition- or counter-based; which subsystems (lens, stage grid, source) would drift first |
| Ryan Fedasiuk, Julia Torres | AEI (Lithography Loophole, Apr 2026) | Relay the six-month claim; claim the fleet could run "indefinitely" if serviced | AEI scholar pages | Basis for "indefinitely"; any data on fleet age and service |
| Eleanor Olcott | FT, Beijing | Only report of third-party NXT:1980i upgrades | FT byline page / newsroom | Whether sources named vendors; Chinese or foreign; were modules recalibrated, and against what reference |
| Dan Kim | TechInsights CSO (quoted by FT) | Teardown view of Chinese 7 nm and below | TechInsights | Overlay or yield signatures of non-OEM upgrades |
| Paul Triolo | author, American Affairs Feb 2024 (affiliation changes; check current) | Who replaced US engineers after Oct 2022 | Public profile | What lithography service stayed; time to recover |
| Brown & Khan | CTS (DUV report 2026) | n.134 paraphrase ("Chinese vendors ... servicing") and the 97% to 90% assumption | CTS website | Source for "Chinese vendors" and "servicing"; basis for 90% |
| Toby Sterling, Fanny Potkin | Reuters | ASML China servicing; secondary market for parts | Reuters byline pages | Any fab-level denial of service; parts flows |
| Lucy Chen | Isaiah Research | Pace of China after 2022 | Isaiah Research | Tool idling after Oct 2022 |
| Ted Shafer; ASML refurbished-systems contacts (Joe Wang, Dustin Wu, Mike McBurney, Jacky Bao, Clark Chang) | ASML Mature Products | OEM refurb and licence practice; XT/NXT relicensing | Contacts listed on asml.com refurbished-systems page | Do NXT licences or keys lapse; what "agreed performance baseline" means for overlay and focus |
| Former EOTS engineers | now ASML MPS | What an independent PAS rebuilder could and could not do | Media@eotechnical.com (public on site) | Why lens, stage and source were out of scope; dependence on a test stepper |
| Matthew Moneck | Exec. Director, CMU Bertucci Nanotech Lab | Ran a PAS 5500/80 on EOTS service for years | Address on public labnetwork post | Uptime and overlay on third-party versus OEM service; what failed |
| Demis D. John | Process Group Manager, UCSB Nanofab | Long-run CD and particle SPC on an ASML-serviced PAS 5500/300 | Contacts on UCSB wiki page | Share drift data around ASML's quarterly PM |
| Stanford SNF maintenance staff (G. Sosa, M. Vilanova) | SNF | In-house maintained PAS 5500/60 | snfguide page | What they fix in-house versus what needs ASML |
| NIST contracting officers (J. Bortner, F. Crumpler) and CNST NanoFab staff | NIST | Who answered the 2021 and 2024 notices | Emails in SAM.gov notice | Whether any non-ASML firm qualified |
| Theo Kok | Neways, Global Sales Director | ASML supplier-side refurbishment | Email on case page | Requalification needs for electronics modules |
| Gigaphoton service org | Oyama | ArF sources in China | gigaphoton.com contact | Source behaviour when the remote monitoring link stops |
| Sergey Ranchin | Mikron, deputy CEO operations | On record about replacing Western tools | Kommersant/Habr reports | Fate of ASML tools; downtime |
| Ivan Pokrovsky | APRE executive director | NM-Tech restoration; spares supply | APRE | Time to restore idle lithography tools |

## Gap list for round 2

1. **The six-month interval.** Identify CNAS's "semiconductor manufacturing expert" (through the authors). Find any ASML document on NXT periodic maintenance (PMM content and intervals), for example customer contracts filed with the SEC for XT/NXT, like the Akoustis exhibit for the PAS.
2. **XT/NXT licence terms.** Look for an SEC-filed ASML quote or contract for XT/NXT (US MEMS, RF or photonics buyers of refurbished XT/NXT tools) and check section 18-type terms for time limits and key checks.
3. **FT corroboration.** Find any independent report (Nikkei, Caixin, DigiTimes, Chinese-language press) that names the third-party firms or the subsystems swapped on NXT:1980i tools, or any overlay figure.
4. **Russia.** The Trouw original (paywalled) for the "breaks down after a year" claim and the importer list. Mikron/NM-Tech job ads for lithography service engineers. Kommersant on the early-2023 passport-chip shortage tied to re-tuning Mikron equipment (wording unverified).
5. **Jinhua's lithography after 2018.** Which scanners run the 40k-wafer line, and whether they came from ASML before the listing or are domestic.
6. **EOTS acquisition.** Confirmation from ASML's side (annual report or 20-F subsidiary list).
7. **UCSB Stepper 3 SPC data** (Google-hosted). Long-run CD and particle drift under OEM quarterly PM: the serviced baseline.
8. **YMTC prospectus PDF** (SSE): spare-part amounts by tool class and any text on foreign vendor service.
9. **Bloomberg/SCMP 2018 Jinhua feature.** Whether ASML staff left Jinhua, and when.
10. **Whether the licences lapsed at end-2024**, and whether any ASML China service licence was denied in 2025-26 (Dutch parliamentary answers; ASML 20-F 2025 risk text).
