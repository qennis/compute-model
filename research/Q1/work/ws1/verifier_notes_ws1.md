# WS1 verifier notes (technical literature) — 2026-10-14

Scope: all 168 candidates (R1 60, R2 58, R3 50) checked against the opened source. Output: `claims_ws1.jsonl` (W1-001…W1-168, same order as the candidate files: W1-001–060 = R1, W1-061–118 = R2, W1-119–168 = R3). Helper files: `v1_verdicts_[a-d].py` (per-row verdicts, notes, field corrections) and `v1_build.py` (rebuilds the claims file).

## How sources were opened
- **Patents (71 documents):** full text fetched from Google Patents in Chrome (same-origin fetch, description + claims), every quote string-matched; context and assignee/priority date read for each. Justia URLs were checked against the same patent on Google Patents.
- **Web pages / releases:** opened in Chrome and full page text read (asml.com ×8, sec.gov ×3, Laser Focus World ×3, EE Journal ×2, Semiconductor Digest ×4, Photonics Online, Silicon Semiconductor, electronics360, icnweb, Gigaphoton ×2, IBM Research, MDPI, Nikon ×2, ZEISS, Bits&Chips lead).
- **PDFs:** Zhejiang Univ. review (researching.cn), ASML internship PDF (TU/e), DSPE Mikroniek 2011 — text extracted in Chrome with pdf.js.
- **SPIE abstracts (W1-044…049):** SPIE pages are Incapsula-blocked; the abstract was rebuilt verbatim from the OpenAlex record. Treated as opened abstract text (not full paper).
- **Not openable:** businesswire GT66A release (bot-protection screen; not bypassed). W1-017 re-sourced to Gigaphoton's own GT66A page; the "certified for NXT:2050i" statement dropped.
- `CTS_DUV_2026.txt` read locally.

## Team decisions (rules applied)
1. **Patent mechanism vs. patent numbers.** An OEM patent describing a mechanism or procedure = A. Numbers that the patent gives as "e.g.", "for example", "in one development/embodiment", or as a worked illustration = **C** (illustrative order of magnitude, not a tool spec). Background statements of practice ("typically", "prior art") = A. Where the mechanism is the point of a row and the number is an illustration, the number was moved to notes and the row kept A/qualitative (W1-018, 026, 028).
2. **Generation flag.** Every row from a pre-NXT design (KrF, XLA/MOPA 2000–2005, PAS 5500, XT:1950, 2006 level sensor, EUV embodiments) says so in `verifier_notes`; EUV-embodiment rows used for NXT were downgraded to C (W1-079, 080).
3. **Press releases.** A verbatim OEM release reprint, or an OEM-authored article = `official`, A for what the OEM states. Several relays of one release = one source. A journalist's write-up of an OEM talk = C. No row was upgraded to B: no pair of *independent* opened sources stating the same number was found (several researcher "B" proposals were relays of one OEM origin, or single academic reviews → C).
4. **Derived bounds.** tolerance ÷ interval = at most C, and only when both inputs are verified AND refer to the same calibration. An assumed tolerance, or an interval that belongs to a different maintenance task, = D → rejected (W1-051, W1-168).
5. **Provenance.** User-fab filings/papers (TSMC, CXMT, IBM) = `third-party commercial` (primary for fab practice, grade A where the fact is stated). Chinese academic reviews, MDPI paper, CTS report, Bits&Chips = `independent`.
6. **Duplicates.** No exact duplicate (same source + same fact) found. One near-duplicate (W1-163, same ASML sentence as W1-103) was refocused on the page's other facts (≈10,000 support staff; >99% parts in 24 h). Several rows state the same fact from *different* patents of one ASML 2010-02-19 family (W1-085/W1-153; W1-082/W1-130; W1-126/W1-142) — kept, flagged as not independent.

## Counts
| status \ grade | A | C | D | total |
|---|---|---|---|---|
| accepted | 103 | 7 | 0 | 110 |
| corrected | 33 | 23 | 0 | 56 |
| rejected | 0 | 0 | 2 | 2 |
| **total** | 136 | 30 | 2 | 168 |

No B (see rule 3). Provenance: official 152, independent 10, third-party commercial 6. Most A rows are **qualitative** mechanism/procedure statements; A rows with a number that is a stated OEM fact (not an illustration) are few — mainly W1-005, 011, 016, 023, 024, 033, 044–047, 063, 119, 121, 127, 129, 134, 144–147.

Main correction types: quote replaced with exact or fuller wording (≈25); "e.g." number downgraded to C (≈12); wrong attribution/value fixed (W1-046 LNM vs chamber; W1-137 "8th-degree polynomial" not in text; W1-152 "rapid wear" → "broken burls"; W1-161 dual-TIS not in text; W1-157 iAS overstated); provenance fixes (TSMC/CXMT/IBM; Cymer+Nikon authors); class fix (W1-013 c→n/a).

## Main verified findings by subsystem

### Light source (Cymer XLR / Gigaphoton GT)
- **Function/loops (class a):** gas inject/refill executed by the laser controller on pulse counters set by the operator (W1-004 "M and N ... depend on ... choices made by a laser operator or engineer"; W1-027); automated refill+optimisation <25 min vs "an hour or more" manual (W1-005); E95 controlled pulse-to-pulse by dtMOPA with a prism coarse actuator (W1-022); 1998 design self-calibrates the wavemeter against an atomic (Pt) line on command of the laser controller (W1-001); scanner re-fits the laser voltage–energy relation between wafers and compensates dropouts (W1-028, W1-019).
- **Consumables/lifetimes:** service interval 30 Bp (= 7–8 months in HVM) → 40 Bp with a new chamber (W1-009, Cymer 2017); XLR 960ix ~1 year between scheduled maintenance tied to a 5th-gen chamber, plus "fewer automated calibration and gas refresh events" (W1-016); Gigaphoton chamber 60→80 Bp and LNM 60→110 Bp (W1-046, SPIE 2019), GT66A modules +50% expected (W1-047), +30% maintenance cycle (W1-017), GT65A chamber +30%, service downtime −50% (W1-011). Review table: "maximum" chamber life 90–180 Bp (W1-015, C). Gas: 1 Bp refill interval on XLA (W1-044) → 4 Bp on XLA/XLR with iGLX (W1-045); test run on XLR-500 refilled after ~4.1 Bp with voltage and E95 drifting up (W1-023). Replacement of primary consumables 3–10 h "in some cases" (W1-010, Gigaphoton, KrF example). LNM grating can be shifted to fresh area twice (W1-007).
- **Failure modes:** electrode erosion → wider discharge → arcing → dropouts → dose errors; chamber replaced when dose-error rate passes a threshold (W1-006) — condition-based end of life, gradual for yield, a hard stop for uptime. Prior art (2000): beam out of spec at 5–10 Bp (W1-024). Gigaphoton predicts module life from wavelength stability, linewidth, energy stability and running load (W1-042).
- **Class (c)/field service:** scheduled PM consolidating part replacements ("Synchronized Preventative Maintenance", W1-009); manual gas maintenance existed until iGLX automated it (W1-045); BDU/OPuS optic service needs sealed purge (W1-032, W1-058); bandwidth-meter coefficients factory-calibrated against an external spectrometer (W1-025, W1-026, W1-056).
- **Only tolerance+interval pair found (class c, C grade):** energy monitor (PDM) calibrated "once per year, also taking 2 hours", accuracy ≤±3%, drift ≤±2% p-p per 100 M pulses, against NIST-traceable *commercial* power meters (W1-055; 2003 Cymer design requirement, "according to an embodiment"). Note the reference is commercial, so this calibration may be fab-executable.
- **Uptime vs yield:** gas = uptime only (9–16 h/yr baseline, W1-045); bandwidth = yield (~3 nm CD per 100 fm simulated; DOF 30 nm/100 fm worst hot spot; ±10 fm threshold at 10 nm logic, W1-013); chamber = both.
- **Remote/fleet data:** OnPulse 24/7 remote monitoring (W1-008); fault prediction rests on Cymer OnLine data transmission and a Cymer-classified fault library (W1-048); Gigaphoton monitors all sources worldwide to plan replacements (W1-034). DynaPulse (tight E95) and the 40 Bp chamber upgrade were sold only to OnPulse (service-contract) customers (W1-030, W1-009).

### Illumination and dose
In-tool energy sensor drifts with contamination and is re-referenced to the wafer-level spot sensor "at regular intervals" (W1-018); transmission drops 5–7% within minutes under irradiation, feed-forward cuts dose error from ~4.5% to ~0.5% (W1-020, 1998 tool); TIS/ILIAS for pupil and aberration "monitoring and recalibration on-demand" (W1-054); FlexRay pupils monitored by a fab CD-based qualification (W1-021, IBM). No interval or tolerance for illuminator uniformity calibration found.

### Projection lens
- Lens heating: on-stage sensor (PARIS) + feed-forward model per reticle/illumination/lens, self-updating from production lots (W1-067–069, 075, 111); poor model → more feedback measurements (throughput), not an immediate yield cliff (W1-095). Water temperature handled in the same loop (W1-096).
- Ageing: compaction/rarefaction irreversible, dose-proportional (W1-089, 090 materials data); manipulators have limited range (W1-070); new NXT:2100i distortion manipulator (W1-078); Zeiss real-time manipulator designed for ≥1e9 cycles (W1-104, C).
- Contamination: last element degraded by immersion liquid until "the projection objective has to be repaired" (W1-087); field exchange of single elements possible but spares/rework from Zeiss (W1-088); Zeiss SMT is ASML's sole optics source, made only in Oberkochen/Wetzlar (W1-114). Early immersion practice: manual solvent clean with lens removal (W1-097).
- No lens tolerance + interval pair, no manipulator range in nm, no lens-ageing rate.

### Immersion hood and water
Contamination lowers contact angle → water loss/defects; detected in-tool by extraction-filter pressure rise, filter needs periodic replacement (W1-073, 116, condition-based); in-line ozonated-water clean ≤1 h downtime (W1-098); porous member may need off-line megasonic cleaning with downtime (W1-117); TSMC in-situ hood clean (W1-071/072); wafer-table/sensor coatings (Lipocer) turn hydrophilic under DUV → droplets, focus misreads, particles (W1-091, 094); superlyophilic redesign (W1-092); module temperature differences must be <10 mK (W1-109). No replacement intervals.

### Wafer stage, stage metrology, reticle stage
- **Measured rate (A):** burl wear 5–80 nm/yr, unpredictable and non-uniform (W1-134); remedy = replace/refurbish holder; monitoring suggested daily–yearly (W1-135, C).
- Grid: complete grid calibration "several hours or even days" (W1-126); up to +160 h of control-loop recalibration after an average wafer-table swap (W1-127); grid jumps ~5 nm at table recovery, "wafer alignment can only partly correct" (W1-129); calibration needs "expensive machine matched calibration wafers" (W1-128); reference wafers age, etched grid good for 20–30 reworks (W1-122); fast 4-rotation in-tool grid check ~30 min (W1-142, C). Encoder system "may remain stable for several days or even weeks" (W1-158, C). NXT:2150i diamond table removes "regular wafer-table maintenance actions or metrology control updates" (W1-162).
- Clamps: glass burls crack; field-returned clamps reworked (W1-152). Reticle heating τ = 300 s in-tool model (W1-133); reticle slip corrected via the stability loop (W1-137).

### Alignment and level sensors
Alignment/RA reproducibility is the noise floor of the stability loop (W1-160; 2–3 nm loop accuracy on 2010 tools, W1-121); mark asymmetry dominates alignment error (W1-140, C); level-sensor offsets process-dependent, 7–15 nm (up to 45 nm) edge-die focus errors if wrong (W1-132), air gauge as in-tool reference (W1-139).

### Software and calibration
- Two tiers: (1) daily/every-few-days stability (BaseLiner) loop on monitor wafers read by a scatterometer — 4–12 monitor wafers/week/scanner (W1-119, 120, 084, 113); reset can be time- or counter-based (W1-151); (2) full set-up calibration with "specially manufactured reference substrates" at installation and "after any major interruption", taking hours (W1-082, 130), "not a process that should be repeated regularly".
- Graceful vs cliff: "Calibrating the system more frequently gives a bigger process window, but at the cost of more scheduled downtime" (W1-153, 085); "too much drift means that the system will likely not meet specification" (W1-123, 151).
- Software/licences: ASML sells time-based licences with integral support (W1-099, scope unstated); PAS 5500 needs an "Operating License" and per-tool "Software Configuration Keys" (W1-061/062, old platform); refurb contract permits ASML remote data collection while customer owns the tool (W1-065); software upgrades change calibration state (W1-086); ASML application software is "off-machine" software for "system calibration, diagnostics" (W1-164).
- Only per-month OEM drift spec found: PAS 5500 IQC option "Machine Focus: ± 0.1 µm per month" (W1-063, i-line/KrF stepper, not transferable).

### Whole tool / service model
ASML 20-yr lifetime assumption conditional on service contracts (W1-100); ~10,000 support staff, >99% parts in 24 h (W1-163); refurbishment to "an agreed performance baseline" in ASML factories (W1-165); remote control used to raise local FSE self-sufficiency (W1-038); NXT:1980Di "maintenance scheduler" performs "required routine maintenance" in idle time; uptime >97% (in W1-144 notes).

## Dependency edges supported by verified sources
| from | to | relation | claim_ids |
|---|---|---|---|
| fab metrology tool (scatterometer/YieldStar) | software and calibration (stability loop) | supplies (measurements) | W1-113, W1-149 |
| special reticle with scatterometry marks + monitor wafers | software and calibration | supplies (reference) | W1-113, W1-119 |
| reference/golden wafers (OEM-made, ageing) | software and calibration; stage metrology | references | W1-082, W1-122, W1-128, W1-130 |
| software and calibration (stability loop) | wafer stage / stage metrology / projection lens / reticle stage | corrects (overlay, focus, SUSD, reticle slip) | W1-123, W1-137, W1-154 |
| alignment sensor | software and calibration | supplies (noise floor of loop) | W1-160, W1-121 |
| alignment sensor | stage metrology (grid) | corrects (grid calibration from alignment marks) | W1-128, W1-150 |
| stage metrology (encoders/grid) | alignment sensor | references (positions measured via encoders) | W1-138, W1-158 |
| PARIS/ILIAS sensor on wafer stage | projection lens: lens heating | supplies (aberration data) | W1-069, W1-075, W1-144 |
| projection lens manipulators | projection lens: aberration/ageing, lens heating | corrects | W1-070, W1-076, W1-089, W1-105 |
| immersion water temperature | projection lens | references/corrected by lens-heating loop | W1-096, W1-109 |
| immersion hood contamination | level sensor / wafer table sensors | degrades (droplets, focus misread) | W1-091, W1-116 |
| wafer table swap | stage metrology (grid) | requires recalibration (+160 h) | W1-127, W1-129 |
| light source (energy, dropouts) | illumination and dose | supplies; scanner corrects laser V–E model | W1-028, W1-019, W1-006 |
| light source bandwidth (E95) | CD/DOF (yield) | supplies | W1-013, W1-012 |
| spot sensor at wafer level | illumination and dose (energy sensor) | references | W1-018 |
| external spectrometer (factory) | light source bandwidth meter | references | W1-025, W1-026, W1-056 |
| NIST-traceable commercial power meter | light source energy monitor | references | W1-055 |
| Cymer OnLine / OnPulse data link | light source fault prediction & service planning | supplies | W1-048, W1-008, W1-034 |
| Zeiss (sole optics source) | projection lens repair/element exchange | supplies | W1-114, W1-088 |

## Disagreements and tensions
1. Chamber "maximum life" 90–180 Bp (review table, W1-015) vs Cymer service interval 30–40 Bp tied to a new chamber design and consolidated part replacements (W1-009) and 960ix one-year PM tied to the chamber module (W1-016). Different quantities; which one sets a chamber swap in practice is unresolved.
2. GLX "up to 2% productive time" (2008, W1-044) vs 9–16 h/yr (0.1–0.2%) gas downtime (2012, W1-045): reconciled — the 2% is versus the pre-GLX baseline with ~10× more frequent refills.
3. Gas "up to two months between refills" (journalist, W1-039, C) vs 4 Bp (W1-045): consistent only at low utilisation.
4. Bandwidth: meter absolute accuracy requirement ±40 fm vs LTB (2000-priority design, W1-056) vs fab-relevant ±10 fm (W1-013), ±5 fm (W1-030), ±1.5 fm wafer average (W1-033): different quantities (absolute scale vs stability).
5. Stability-loop reset "approximately each day" vs "typically every few days" in the same patent (W1-120).
6. W1-150 (Chinese grid calibration, 10–20 h tool time) — researcher read it as a domestic tool; the text may equally describe imported dual-stage encoder tools.

## Verifier-found facts outside the candidate rows (opened, for round 2 to formalise)
- **BaseLiner is a separately sold product:** "It will be offered by itself or bundled with ASML's YieldStar tool, BaseLiner server, and BaseLiner reference reticle" (Semiconductor Digest, 14 July 2009, sst.semiconductor-digest.com/?p=29983; release 4.5 on XT:1700i/1900i/1950i). Same article: "when tools stray out of spec the tool needs to be taken out of operation and recalibrated." Relevant to gap (ii).
- "Light sources also require intermittent gas maintenance that must be performed manually" (iGLX abstract, W1-045).
- DynaPulse and the 40 Bp chamber package available only to OnPulse customers (W1-030, W1-009).
- NXT:1980Di page: "novel gas lifetime extensions reduce machine downtime" and a "maintenance scheduler ... to perform required routine maintenance" (W1-144 notes).
- ASML internship PDF: intern to "interpret real machine population data" on drift — ASML holds fleet drift data (W1-141).

## Gap list for round 2 (priority order)
1. **Class (c) tolerance + interval pair for an NXT subsystem.** None found. Best targets: SPIE 7971 79711M (Huang/TSMC + ASML, "Overlay and focus stability control for 28-nm nodes on immersion scanners", 2011) and SPIE 7973 (Yasuda/Nikon, "Stability and calibration of overlay and focus control for a double patterning immersion scanner", 2011) — both likely contain baseline-drift time series and recalibration intervals; ASML NXT customer documentation/maintenance-scheduler descriptions; Cymer XLR PM checklists (energy monitor/wavemeter recalibration intervals for XLR 6xx–9xx, to replace the 2003 PDM figure).
2. **Do on-tool loops need ASML-only software, licences or reference wafers?** Leads: BaseLiner product structure (server + reference reticle + YieldStar bundle, 2009); ASML time-based licence scope (20-F note: which products); refurb quotes/contracts for NXT (analogous to the Akoustis PAS 5500 exhibit — search SEC exhibits for NXT/XT quotations with "Software Configuration Key"/"Operating License"); who manufactures machine-matched calibration wafers and golden reference wafers, and whether a fab can re-make them (US11774861, US9177219 family; SPIE 10147 "Computational scanner wafer mark alignment").
3. **Measured drift time series for an uncorrected tool.** Leads: the same SPIE 7971/7973 papers; SPIE 10147 RHC2 (Samsung/ASML, reticle heating on 1980Di); Iessi et al. SPIE 7973 797328 (bandwidth vs overlay); Mikroniek Fig. 8 weekly CDU on XT:1900 (only fab-corrected data); TU/e thesis "Inline lens heating calibration" (Gabriels 2005).
4. Lens: manipulator range (nm/Zernike) and compaction rate at NXT fluence; last-element/hood replacement intervals.
5. Light source: current (post-2015) wavemeter/bandwidth-meter field-recalibration practice and whether it needs Cymer tooling; whether any non-Cymer service is possible on XLR in China.
6. Handlers: no NXT wafer/reticle-handler source at all (only generic robot patents).
7. Chinese-language: CN counterpart of US11774861 (CN114641729A); SMEE/Huazhuo grid-calibration patents; Chinese fab APC patents beyond CXMT.
