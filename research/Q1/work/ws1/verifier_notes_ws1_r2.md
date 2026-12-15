# WS1 round-2 verifier notes (technical literature), 2026-10-14

Scope: all 82 round-2 candidates (R4 27, R5 25, R6 30) checked against the opened source. Output: `claims_ws1_r2.jsonl` (W1-169 to W1-250, in candidate order: W1-169–195 = R4, W1-196–220 = R5, W1-221–250 = R6). Helpers: `v1b_verdicts.py` (per-row verdicts), `v1b_build.py` (rebuilds the file), `v1b_mkjs.py` / `v1b_pdfjs.py` / `v1b_ieee.py` (quote-check scripts). Conventions are the round-1 ones: an "e.g." number in a patent is C, an OEM mechanism statement is A, a bound built on an assumed input is D and rejected.

## How sources were opened (all in my own Chrome tab, now closed)
- **Patents (28 documents):** full text from Google Patents by same-origin fetch. Every quote was string-matched after whitespace and punctuation normalisation. Chinese filings were matched against the Chinese original on the /zh page. Assignee and filing dates were read from the page metadata.
- **IEEE ASMC/IWAPS papers (4):** Shih 2010, Wiltshire 2011, Carr 2016 and Song 2023. I opened them through the IEEE stamp page in the user's Chrome, where the PDF carries the institutional stamp "Columbia University Libraries"; I did not log in. Text was extracted with pdf.js. Quotes are kept short, because this access depends on that licence.
- **SPIE (6):** I could read abstracts only. Each abstract was rebuilt from the OpenAlex inverted index, and every quote was found in it. The full texts are still closed.
- **TU/e theses (Adaloudis 2024, Cai 2021) and Mulkens JM3 2014 (Univ. Twente):** extracted with pdf.js.
- **Web pages and filings:** I opened the Akoustis EX-10.39 exhibit, the ASML FY2025 20-F, the NIST SOW PDF (pdf.js; earlier it existed only as a WebFetch summary), and the pages from CNAS, asml.com (3), the UCSB wiki, MDPI, jsgmtlaser.com (4 pages) and neweastech.com (2 pages).
- **Quote checks:** no quote was found to be wrong. Two quotes are interrupted in the PDF text layer by figure labels or a page footer (W1-182, W1-183); both are verbatim otherwise. One URL was wrong: the W1-242 quote is on the JSGMT home page, not on /cp.

## Counts
| status \ grade | A | C | D | total |
|---|---|---|---|---|
| accepted | 53 | 4 | 3 | 60 |
| corrected | 11 | 4 | 0 | 15 |
| rejected | 6 | 0 | 1 | 7 |
| **total** | 70 | 8 | 4 | 82 |

- **Rejected (7):** 6 are duplicates of round-1 claims: W1-196 = W1-064; W1-206 = W1-101; W1-207 = W1-102; W1-208 = W1-165; W1-221 = W1-126 (CN text of the same ASML family); W1-222 = W1-127/128. The seventh, W1-175, is the Cai thesis's hypothetical "breakdown every 2 years" assumption.
- **Superseded:** W1-213 (W1R5-018) supersedes **W1-128**. It is the same sentence, quoted in full, and adds the per-wafer "wafer error correction file".
- **No B grades.** The pairs that agree (W1-169 and W1-183, both giving 1–2 updates per week) share ASML authors and the same product.
- **Main corrections:**
  - "e.g." numbers moved out of the value fields: W1-215 (scheduler "once an hour/once a day") and W1-241 (Cymer "about 50 fm").
  - Labelling windows wrongly entered as measurements: W1-174.
  - W1-170 "70%" re-scoped to component-X events.
  - Overstatement removed: W1-171 "dual-stage" is not in the text.
  - EUV-clamp row downgraded to C: W1-240.
  - Grades raised to A after I read the full text: W1-210 (NIST SOW) and W1-193 (Nikon co-authored).
  - Class fixes: W1-171 b→c; W1-200 c→n/a; W1-224 b→n/a.
  - Assignee fixes: W1-225, W1-232.

## What round 2 changes, by subsystem

### Software and calibration: the class of the BaseLiner/stability loop (the main result of this round)
The loop has three tiers, and its class depends on the state the tool is in.
1. **In-tool, class (a).** The tool's own "maintenance scheduler" starts recurring calibrations automatically, and each one carries a time-interval attribute (W1-215 mechanism; W1-218 for the NXT:1980Di product). Lens Zernike drift is measured about once a day and partly corrected in-tool ("Residual drift = Total drift − System corrections"; NXT:1950i–1980Di fleet, W1-173).
2. **Stability loop, class (b) in steady state.** It runs 1–2 times a week (W1-169 ASML; W1-183 TSMC+ASML, "as an example"), compared with the patent's "each day / every few days" (W1-120).
   - Every non-software input can be fab-made. IBM built its reference monitor wafers on its own XT1400E with its own reticle and etch (W1-191). Samsung "make[s] reference wafers" (W1-180). TSMC's reference was a wafer exposed on its reference scanner and etched (W1-182 notes). The baseline is defined by the reference layer on the fab's own monitor wafers (W1-214). Metrology runs on the fab's YieldStar.
   - **The ASML-only input is software:** the BaseLiner server, "marketed by ASML" (W1-191), together with GridMapper. No public text says whether that software is licence-gated or time-limited. The only "time-based" licences that can be traced are for computational lithography (W1-201 C, W1-202 A).
3. **Base and reference-wafer calibration, class (c).** It is triggered by a condition, not run on a schedule: "allowed to drift until the data violate some kind of critical value limit", then a base calibration taking "many hours" (W1-187, IBM+ASML). The stability module can be reset only **after** the reference-wafer calibration has been redone following any interruption (W1-212). Grid calibration needs machine-matched calibration wafers, each with a wafer error correction file (W1-213).
   - So the class-(b) loop is self-sufficient only until the next "major interruption". After that, its reset depends on the class-(c) tier. Secondary reference substrates can be characterised from a primary one (W1-211), but no source says who holds the primaries.

### Measured drift and loop-on/loop-off data (all residual after correction; none is uncorrected drift)
- **Shih (XT:1700i, ~2010), W1-182:** overlay stability went from 3.5 nm (previous PM-based control; the metric is not defined in the text) to 1.7 nm with a weekly BaseLiner loop. This is pre-NXT, and the loop was running in the improved case.
- **Wiltshire (IBM, two 1.35NA tools), W1-189:**
  - Monitor overlay residual: 6.1/5.3 → 5.1/4.8 nm (Tool A) and 8.2/5.1 → 5.3/4.1 nm (Tool B), 3σ.
  - Wafer-to-wafer mean variation: 1.5–4.3 nm.
  - "No SBC" means a serviced, calibrated tool without the extra loop, not an unserviced one.
  - On product (W1-192), the extra loop changes average overlay by less than 1 nm (7.4 → 7.0 nm X) because GridMapper/APC was already running. The added loops mostly change the spread.
- **TSMC (abstract), W1-176:** loop-on stability is under 4 nm point-to-point and focus under 5 nm. The requirement is 1–2 nm "within the product cycle time".
- **Wafer table, W1-171/172/194:** Samsung measured edge-focus and CD degradation over the life of a table: mean edge CD fell from 103 to 83.5 (normalised). The absolute time base is withheld ("months of HVM"). CXMT reports DLC corrosion as a flatness and WLG drift. In both cases the only remedy is a new table, which is an OEM part.
- **Lens, W1-174 (Cai):** Zernike drift "gradually increase[s]" after a WELLE repair, and the WELLE is a common failing part. No numbers are public; ASML holds the fleet series.
- **Fleet failure split, W1-170:** 66.1% of component-X failures are alignment-mark issues and 15.7% alignment-sensor issues. This is discrete failure data, relevant to uptime.

### Tolerance + interval pairs
- **None for an ASML NXT subsystem.**
- **The only pair found:** Nikon S650D 450 mm beta tool, single-machine overlay spec under 4 nm 3σ, "monitored for preventative maintenance on a monthly basis" (W1-193, A, low transferability). 4 nm / 30 d = 0.13 nm/day is **not** a valid drift bound. The 4 nm is an acceptance spec, not a drift allowance, and the tool is neither ASML nor HVM (rule 4 → D, not recorded as a bound).
- **Intervals with no tolerance:**
  - CTC (chuck temperature condition) wafers on an immersion scanner are swapped every 4 days, taking about 30 min, costing about 0.5% uptime and about 5,400 wafers per tool per year. This is fab-run (HLMC, W1-230) and is the only measured fab-side consumable interval for an immersion tool.
  - Edge-focus wear monitoring about twice a month (W1-172).
  - Daily Zernike measurement (W1-173).
  - Weekly proximity monitor on XT:1900i (W1-178).
  - Older platforms only: quarterly OEM PM on a PAS 5500/300 (W1-209); monthly plus quarterly PM in the PAS contract (W1-066).
  - "About every six months" for whole-tool OEM maintenance (CNAS, W1-203, D). The source is unsourced and gives no content.
- **Durations with no interval:** focal-plane PM takes 1–2 h and is "sparsely performed" (W1-185). Reticle-clamp cleaning takes "several hours" (W1-240, C, EUV-type clamp). Base calibration takes "many hours" (W1-187).
- **Implied drift bounds:** none can be derived at C or better from round-2 material. Every candidate pair either mixes quantities (acceptance spec with monitoring cadence) or lacks a time base (Samsung table wear).

### Light source
- Cymer's 2016 patent: the wavemeter/bandwidth-meter scale is set against an external spectrometer and degrades as the etalon degrades. The proposed in-source Pt reference would make recalibration automatic, but the patent does not say fielded sources contain it (W1-241). Module and optic swaps need re-alignment (W1-234).
- Gigaphoton's server-side consumable-life estimate is class (c) (W1-236).
- **A non-OEM Cymer service vendor exists in China** (JSGMT, Wuxi; W1-242/243, C self-report). It claims chamber and optics refurbishment, power-calibration software, pressure-sensor calibration, more than 100 domestic customers, and more than 70% of R&D staff formerly at Cymer. It makes no claim about absolute wavemeter or E95 calibration. RSLaser designs its own wavemeters and treats echelle spectrometers as the off-line absolute reference (W1-249).

### Projection lens
- WELLE degradation is the dominant lens-drift driver on the NXT fleet (W1-174).
- Chinese fabs monitor the image plane with their own methods "applicable to any ASML step-and-scan scanner" (W1-244, W1-245). Before such methods, image-plane checks were tied to PM because they required stopping production.
- Fab-made lens-cleaning tools and flare monitors exist, but for Nikon or dry tools (W1-246, W1-247).
- The third-party lens service in Beijing covers Nikon/Canon only (W1-248).
- Still missing: any manipulator range, compaction rate or WELLE interval.

### Wafer stage, handling, immersion hood
- HLMC diagnosed an overlay signature caused by the NXT:2050 edge vacuum (-74 kPa against -50 kPa on the NXT:1980) and fitted its own external regulating valve (W1-229).
- HLMC also runs CTC swaps (W1-230/231), cleans E-pins manually (W1-232), inspects the immersion hood with a camera rig (W1-237) and shares immersion-water filtration across tools (W1-238).
- Together these are the first fab-side handling and immersion-maintenance evidence for NXT-class tools. All of it is class (b) or discrete, and none of it needs ASML.
- ASML itself supported CXMT's wafer-table failure analysis in 2023 (W1-195).

### Whole tool, contracts, licences
- PAS-era contract: optics warranty conditional on the IRM/MRM/PMM manuals (W1-197). Post-warranty service falls under separate terms that are not filed (W1-198). Set-up and qualification reticles are sold to the customer (W1-200).
- The NIST PAS 5500 maintenance SOW excludes the projection lens and the light source from third-party PM scope (W1-210).
- ASML's 20-F: more than 2,000 service parts are kept available for PAS/XT/NXT (W1-217). ASML lists customer self-service and third-party service as a revenue risk (W1-220), which conflicts with CNAS's claim that "only the company can provide" maintenance (W1-205, D).
- No public XT/NXT licence or service contract was found anywhere on EDGAR (R5 log).

## New dependency edges (round 2)
| from | to | relation | claim_ids |
|---|---|---|---|
| reference-wafer (base) calibration, class c | stability loop (BaseLiner) reset | gates (reset only after re-calibration following any interruption) | W1-212, W1-130 |
| wafer-table wear/corrosion | wafer-table replacement (OEM part) | requires | W1-171, W1-194, W1-134 |
| wafer-table replacement | grid recalibration with machine-matched calibration wafers (+ wafer error correction files) | requires (up to +160 h) | W1-213, W1-127 |
| fab-made reference/monitor wafers + fab metrology (YieldStar) | stability loop | supplies (non-OEM inputs) | W1-191, W1-180, W1-182, W1-214 |
| ASML BaseLiner server / GridMapper software | stability loop and product matching | supplies (OEM software; licence status unknown) | W1-191, W1-192 |
| fab SPC limit violation on monitor wafers | base calibration, class c | triggers (condition-based) | W1-187 |
| skipped/postponed PM | product APC (class b) | shifts correction burden to | W1-184 |
| in-tool maintenance scheduler | recurring calibrations, class a | runs | W1-215, W1-218 |
| WELLE (last lens element) degradation | lens Zernike drift; in-tool system corrections | drives; partly corrected by | W1-173, W1-174 |
| edge vacuum (Dry edge) setting | overlay (clamping) | degrades; fab-adjustable via facilities | W1-229 |
| CTC wafers (particle build-up) | immersion hood contamination | degrades; swapped every 4 d by fab | W1-230 |
| E-pin contamination | local defocus (level/focus) | degrades; manual fab cleaning | W1-232 |
| external spectrometer (factory) | wavemeter/bandwidth-meter scale | references; etalon degrades | W1-241 |
| reticle heating (residual after active cooling) | overlay; corrected in-tool by RHC2 via TIS/PARIS | corrects | W1-177 |
| ASML CustomerNet / training | fab self-maintenance capacity | supplies (OEM-controlled) | W1-102, W1-101 |
| third-party Cymer service (JSGMT) | light source chamber/optics/energy and pressure-sensor calibration | supplies (claimed) | W1-242, W1-243 |

## Remaining gaps and saturation judgement
1. **NXT tolerance + interval pair (class c): saturated in the public literature.** This round searched EDGAR, ASML filings and pages, SPIE (abstracts), IEEE ASMC/IWAPS, TU/e and Twente theses, and Chinese fab patents, and found no NXT pair. The structural reason is that ASML's base calibration is condition-triggered (SPC-limit violation, W1-187), and its limits sit in the MRM/PMM manuals (W1-197), which are not public. **Further literature search is unlikely to yield a pair. This is now interview territory:** former ASML customer-support engineers, fab litho-module engineers (HLMC/SMIC/CXMT), and the third-party service vendor JSGMT.
2. **Uncorrected drift series for an NXT tool: saturated publicly.**
   - Every published series is residual after correction (loop on, or PM-based control). The loop-off data come from XT-era or unnamed early 1.35NA tools (W1-182, W1-189).
   - The uncorrected data exist inside ASML: Cai's fleet "Total drift" Zernike series (W1-173) and the Adaloudis swap lists (W1-170). They are published only as normalised or anonymised figures.
   - Residual leads, all low yield:
     - Full texts of SPIE 7971 79711M (TSMC), 7973 (Nikon), 10147 (RHC2) and 9778 (GlobalFoundries). The abstracts suggest loop-on data only.
     - Other ASML-supervised TU/e theses, which may show figures in normalised units.
     - Paywalled Chinese master's theses (PKU 2013, Twinscan overlay matching).
   - **Interview targets:** time from a missed BaseLiner reset to an SPC-limit violation, and the typical base-calibration interval on NXT:1980i/2050i.
3. **BaseLiner/GridMapper licence gating: open.** No public text exists. Ask in interviews whether BaseLiner server licences are time-based or perpetual, and whether CustomerNet access for Chinese fabs has changed.
4. **Lens:** manipulator range, compaction at NXT fluence and the WELLE exchange interval are all still missing. Cai shows ASML tracks WELLE health from Zernike drift; the interval is interview-only.
5. **Light source:** no XLR 6xx–9xx field recalibration interval for the wavemeter or energy monitor. Whether JSGMT can recalibrate the wavemeter absolute scale or E95 is a concrete interview question. hanasity.com and qdjiading.com are still not opened (TLS errors).
6. **Handlers:** still no ASML document. The fab-side HLMC patents are the only NXT handling evidence.
7. **Unread Chinese patents** (HLMC CN204807909U, CN106773555A, CN121463751A, CN112612178A; SMIC CN118818885A, CN108628103A; CXMT WO2022160677A1). These are worth one more pass for fab-side intervals, which they occasionally state (as CN120261365A did). This is the one literature vein not yet exhausted.
8. **Access caveat:** the four IEEE rows (W1-182–195) depend on the user's institutional licence. Cite them, but do not reproduce more than short quotes.
