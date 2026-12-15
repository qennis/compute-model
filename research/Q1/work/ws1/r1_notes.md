# R1 notes (Workstream 1: light source, illumination/dose, wafer/reticle handling)

General caveat: WebFetch returns a model summary of the page with short verbatim quotes (<=125 chars), not full text. Every candidate quote is therefore a short fragment and `researcher_notes` flags this. curl to patents.google.com is blocked by the egress proxy (CONNECT 403); only WebFetch works. SPIE digital library pages (spiedigitallibrary.org, all subdomains) return an Incapsula bot-challenge, so no SPIE abstract/full text could be opened. SEC (sec.gov) is blocked from the shell; api.crossref.org/semantic scholar rejected (429 / error) - not retried.

## Search / fetch log
1. Search: Cymer wavemeter calibration absolute reference hollow cathode -> hit: US7006541 (Lambda Physik, not Cymer), US6160831, US5978394, US5978391, US6539046 (Cymer). Opened 7006541, 6160831, 5978394, 5978391, 6539046.
2. Search: Cymer SPIE chamber lifetime/availability -> SPIE 6924/8326 titles found; pages blocked (Incapsula). Dead end (leads below).
3. Search: Gigaphoton GT64A/GT65A -> SPIE 10961 109610L & 9780 pages blocked; GT65A product page + Semiconductor Digest + electronics360 opened (hit, W1R1-011).
4. Search: Cymer gas life/halogen -> opened US9240664B2 (hit, W1R1-004), US8411720B2 (hit, W1R1-005). Not yet opened: US7835414 (laser gas injection), US6028880, US5978406 (fluorine control), US8767791, US8681832, US8873600.
5. Search: Cymer LNM -> opened US7653112B2 (hit, W1R1-007). SPIE 11327 (2020, XLR spectral stability) blocked.
6. Search: Cymer metrology module/E95 -> opened US7899095 (bandwidth control), US7317536 (spectral metrology): hit, partial.
7. Search: OnPulse/SmartPulse/CymerOnline -> opened Laser Focus World 2008 OnPulse (hit, W1R1-008), EE Journal 2012 SmartPulse (partial: data upload to FDC; no remote-monitoring statement).
8. Search: Gigaphoton consumable management patents -> opened US11822324B2 (hit, W1R1-010), US7984539B2 (chamber replacing method; Komatsu/Gigaphoton; no shot count - weak).
9. Search + opened ASML dose/energy sensor patents: US7092072B2, US7671319B2, US10146133B2, US6455862B1.
10. IBM/ASML FlexRay qualification paper (SPIE 7973, 2011): research.ibm.com abstract page opened.
11. Search wafer handling patents: only generic (non-ASML) robot-teach patents returned; ASML Holding US11422478B2 (reticle placement/defectivity) opened.
12. ASML NXT:2050i / 2100i product pages opened (little on subsystems); bits-chips article paywalled after intro.

13. Fetched Cymer patents (Google Patents via WebFetch): US7835414B2 (gas injection), US8767791B2, US8681832B2, US8873600B2 (gas inject/refill), US6466602B1 (long-life electrodes), US11777271B2 (electrode life, 2023), US6952267B2 and US7317536B2 (bandwidth metrology), US6928093B2 and US20040105479A1 (pulse stretcher/beam delivery), US20040179560A1 (BDU), US6873418B1 and US20050046856A1 (spectral analysis module; the best single find, W1R1-055/056/057), US7653112/7366219/8126027 (LNM; same family, one candidate), US10627724B2 (ASML+Cymer dose/dropouts). Hits unless noted.
14. SPIE pages (spiedigitallibrary.org, spie.org) are blocked by an Incapsula challenge. Workaround that worked: the OpenAlex work record by DOI (api.openalex.org/works/doi:...) returns the abstract as an inverted index; WebFetch summarised it. Used for SPIE 6924 (GLX), 8326 (iGLX), 9052 (660xi), 7640 (fault detection), 6924-69244K, 9780, 10961, 11327, 11613. OpenAlex then rate-limited me (HTTP 429) after ~12 calls; stopped.
15. Laser Focus World 2015 (Cacouris et al.), Photonics Online 2015 (700ix), Silicon Semiconductor 2014 (700ix), Semiconductor Digest p=31395/31082/29983/31914/76907, icnweb/electronics360 (960ix), BusinessWire (GT66A), Gigaphoton product pages 7536/7546/7557 and Service & Support page: opened.
16. Chinese: the review in Laser & Optoelectronics Progress 59(9) 0922020 (2022), authors from IME-CAS and Beijing RSLaser (Keyi Hongyuan), opened via researching.cn figure/table page (Tables 5 and 7) (W1R1-014/-015). jgjs.net.cn/cn/article/id/9597 (PI energy-control algorithm for ArF lasers; no numbers). rslaser.com: robots.txt disallowed. The main Chinese-language searches returned patents and SPIE profile pages only; no Chinese-language service or chamber-lifetime source found.
17. Local: CTS_DUV_2026.txt searched for Cymer/light source/dose/illuminat/handler: Appendix B footnotes 93-94 and the Keyi Hongyuan sentence recorded (W1R1-059/-060). It says nothing on wafer or reticle handler drift.
18. SEC 20-F FY2022 (asml-20221231.htm) opened for the first 100,000 characters: Cymer appears only as an EUV-source acquisition; one useful sentence on remote-control capability and local-FSE self-sufficiency (W1R1-038). Later chunks do not exist in the fetch (110k chars total).
19. Dead ends: ASML product pages (NXT:2050i/2100i, DUV list) have no subsystem service data; bits-chips article paywalled; asml.com/en/services failed; Gigaphoton home gave only the Service & Support page; US12298671B2 turned out to be a Samsung EUV illuminator patent ('uniformity correction operation may be performed on a daily basis, for example') - not DUV, not recorded; EP1256843A1 (ASML 2001 focus/dose calibration) withdrawn, no interval; US6075334/US6323616 (generic wafer-robot teaching) used only as analogue (W1R1-035).

## Search budget
WebSearch ran out of its shared turn budget after about 28 queries (the tool said so); the last three planned queries (field-replaceable LNM/chamber patents; ASML spectral-feature calibration patents; ASML UNICOM uniformity patents) were NOT run. Everything after that came from direct fetches of known URLs, Google Patents 'cited by' lists, and OpenAlex DOI records.

## Leads not opened (snippets only; do not treat as evidence)
- SPIE 11327 1132717 (Gigaphoton 2020, spectral stability): abstract via OpenAlex only (no numbers).
- SPIE 6924 69244K (Hsueh et al. 2008, effects of laser bandwidth on tool-to-tool CD matching, 65 nm immersion ArF, FWHM and E95 varied beyond normal range): abstract only; no numbers.
- Iessi et al., SPIE 2010, doi 10.1117/12.846552 'Laser bandwidth effect on overlay budget and imaging for the 45 nm and 32 nm nodes with immersion lithography'; De Bisschop, Lalovic, Trintchouk, JM3 2008 doi 10.1117/1.2964297 (finite laser bandwidth and CD; ASML XT:1700i): abstracts have no numbers; full text would carry the CD-vs-bandwidth data.
- Review references (Laser & Optoelectronics Progress 2022, ref list) worth chasing: [40] 'GLX control system and availability improvement' (2008); [56] 'Neon reduction program on Cymer ArF light sources' (2016); [15] 'Improved spectral performance stability and controllability' (2020); [60],[61] 'Impact of lower light-source bandwidth on patterning' (2016, 2017).
- Cymer patents seen in the 'cited by' list of US5978394 but not opened: US6853653 and US6671294 (Laser spectral engineering), US6807205 (Lambda Physik etalon calibration, opened), US20050094698A1 (fluorine injection control), US20050286598A1 (wavefront), US6873418 (opened).
- Gigaphoton patents US12579217 and US12166329 / US12244117 (pulse power) surfaced in search; not opened.
- US7233384, US10082424 (diamond-based monitoring), EP1452851A1 (contamination measurement) surfaced; not opened.

## Synthesis (for the model; all numbers trace to candidates)

### 1. Light source, who does what
Automatic in the laser (class a), documented in Cymer patents: gas injects every ~0.5-1 M pulses and full refills every 1 to 4 Bp, executed by the laser controller with fab-supplied gas bottles (W1R1-004, -023, -029, -044, -045); post-refill gas optimisation automated, < 25 min total vs 'an hour or more' by an engineer with test-fire tooling (W1R1-005); chamber conditioning and gas optimisation in 700ix software (W1R1-040); wavelength tuning loop (mirror dither > 500 Hz, piezo) and E95 control (dtMOPA pulse-to-pulse; prism stepper) closed on the laser's own metrology (W1R1-003, -022); wavemeter absolute calibration against an atomic reference (Pt hollow-cathode absorption at 193,436.9 pm) 'on the command from the laser system control processor' in the 1998 Cymer design (W1R1-001, -002; not shown for current XLR); beam-pointing mirrors closed loop (W1R1-058); the scanner re-fits the laser's voltage-energy relationship between wafers and compensates dropouts (W1R1-028).
Needs field service (class c / discrete): scheduled maintenance (7-8 months at 30 Bp, 40 Bp with new chamber, ~1 year on 960ix) (W1R1-009, -016); chamber swap (hours: Gigaphoton 3-10 h for primary consumables, W1R1-010; chambers are exchanged and overhauled at vendor centres, W1R1-050); LNM grating translation/replacement (W1R1-007); BDU/OPuS mirror replacement with sealed-purge alignment (several hours of purge, W1R1-032, -058); annual energy-monitor calibration, 2 h, +/-3%, against NIST-traceable commercial power meters (W1R1-055) - the one explicit periodic calibration with a stated interval, and its reference is commercial, not proprietary; SAM bandwidth scale calibrated against an external LTB spectrometer (W1R1-025, -026, -056) - OEM/factory reference, field recalibration not documented.
Remote/monitoring: Cymer OnPulse (certified FSEs plus 24/7 remote monitoring, 900 of 3,300 sources in 2008), SmartPulse/OnPulse Plus (fab FDC feed) (W1R1-008, -031, -041, -043); Gigaphoton monitors all sources worldwide to predict replacement (W1R1-034). Without the vendor link the fab still sees the data (class b) but loses the fleet fault library and parts logistics (W1R1-048, -038).

### 2. Consumables and lifetimes (Bp = billion pulses)
- Chamber: Cymer 'maximum' chamber life 90 (XLR700ix, 2015), 120 (800ix, 2018), 180 expected (900ix, 2020); Gigaphoton 40 (GT64A 2015), 60 (2018), 80 to 110 (GT65A electrodes, SPIE 2019), 100 (GT66A-1, 2020), target 120 (W1R1-015, -046; review is a single secondary source). Service interval is shorter than chamber life: 30 -> 40 Bp (Cymer). Historic: 5-10 Bp (2000) (W1R1-024).
- At 6 kHz and ~25% duty (derived, W1R1-009) 30 Bp = 7-8 months, 80 Bp = ~1.6 yr, 120 Bp = ~2.5 yr, 180 Bp = ~3.8 yr. Higher load shortens life (Gigaphoton W1R1-010).
- Gas refill 100 M pulses (older) -> 1 Bp (GLX 2008) -> 4 Bp (iGLX 2012; 4.1 Bp tested); US7835414 reports >1 Bs without refill and a run of >1 Bs after 13 Bs on a chamber.
- LNM/grating: ArF grating failures documented; life by pulse count + wavelength stability + linewidth (W1R1-007, -042). Gigaphoton LNM target 180 Bp (review).
- BDU optics: requirement > 12 Bp optic life with < 1% transmission loss (design requirement, W1R1-058). SAM MTBF target ~12 Bp (W1R1-057).

### 3. Discrete vs drift, uptime vs yield
- Chamber: continuous drift (voltage margin, arcing, dropouts, dose-error rate) ending in a discrete swap when the dose-error rate crosses a threshold (W1R1-006). Both channels: dose errors are yield, the swap is uptime.
- Gas: uptime only (hours/year: 9-16 h/yr baseline, W1R1-045); no-refill runs reported to hold voltage (W1R1-023).
- LNM/bandwidth: yield (CD ~3 nm per 100 fm E95; +/-10 fm starts to matter at 10-nm logic; 2.5 nm per 10 fm for line-end shortening) (W1R1-013).
- Wavelength: yield via focus/chromatic effects; tolerance table <= 0.030 pm (45-28 nm) to <= 0.012 pm (7 nm multi-exposure) (W1R1-014). The -0.23 um/pm focus slope in US7382815 is for KrF 0.6 NA and must not be reused for NXT.
- Dose: yield; loop spans laser and scanner (W1R1-019, -020, -028, -060).

### 4. Past the interval: graceful or cliff?
Evidence is thin and design-level. Gas: graceful (patent reports > 1 Bs without refill with ~zero net voltage change, W1R1-023); but the extension relied on controller-executed inject schedule, not on omitting service altogether. Chamber: condition-triggered end of life ('must be replaced' once dose-error rate passes a threshold, W1R1-006; 'beam no longer meets quality specifications', W1R1-024): a gradual rise in dose errors, then a forced stop = cliff for uptime, ramp for yield. LNM grating: damage spots can be shifted twice (W1R1-007), after that bandwidth/wavelength degrade. Nothing found that quantifies the dose-error rate versus chamber age or what a fab would tolerate before pulling the source.

### 5. Implied drift bounds (derived; show steps in the candidates)
| Quantity | Tolerance | Interval | Bound | Candidate |
|---|---|---|---|---|
| E95 chain (LNM + meter), if only service resets it | +/-10 fm (CD 0.3 nm) / +/-5 fm / +/-1.5 fm | 213-365 d | 0.83-1.43 / 0.41-0.71 / 0.12-0.21 fm per month | W1R1-051 |
| Laser energy monitor (PDM) calibration | +/-3% | 365 d (stated annual) | 0.25% per month (0.0082% per day) | W1R1-055 |
| Scheduled source events uptime cost | 3-10 h/event | 213-365 d | 0.03-0.2% of calendar time | W1R1-052 |
| Gas handling uptime cost | 9-16 h/yr | n/a | 0.10-0.18% of year | W1R1-045 |
These are requirements-over-interval figures, not observed drift. The only stated tolerance + interval pair that is a true class (c) calibration is the annual PDM calibration. No published drift rate for wavemeter, bandwidth meter, LNM or illuminator.

### 6. Dependencies
Light source -> dose: scanner dose loop commands the laser and needs per-pulse energy; laser dropouts (chamber end of life) become dose errors unless the scanner compensates (W1R1-028, -006). Light source bandwidth -> CD (W1R1-013). Wavemeter/bandwidth meter calibration -> everything downstream; E95 is also a deliberate recipe knob (0.35 vs 1.3 pm focus drilling, W1R1-039). Laser pulse stretcher (OPuS 960ix: speckle -30%) -> scanner optics damage rate (W1R1-032, -016). Illuminator uniformity/pupil: measured by in-tool sensors (TIS/ILIAS, W1R1-054); FlexRay pupils monitored by fab CD (W1R1-021).

### 7. Disagreements and oddities
- Review Table 7 'maximum chamber life' 120 Bp (800ix) vs Cymer 'service interval' 40 Bp: different quantities; not a conflict, but a model that uses one for the other will be wrong by 3x (W1R1-015 vs -009).
- GLX 2008 abstract 'up to 2% productive time per year' vs iGLX 2012 'gas + maintenance 9-16 h/yr' (0.1-0.2%): scales differ by 10x; unresolved (W1R1-044/-045).
- Bandwidth: 2003 SAM absolute accuracy +/-40 fm (W1R1-056) vs 2015 CD-relevant +/-10 fm and DynaPulse +/-5 fm and Gigaphoton +/-1.5 fm wafer average (W1R1-013, -030, -033): the meter's absolute accuracy requirement was looser than later stability specs; they measure different things.

## What I found / could not find (end summary)
Found: first-hand (patent, SPIE-abstract) evidence of what is automated in a Cymer laser (gas, wavelength, bandwidth, pointing, energy control), what needs a field engineer (scheduled maintenance, chamber and module swaps, BDU/OPuS alignment, annual energy-monitor calibration), pulse-count lifetimes by generation, and CD sensitivity to bandwidth.
Not found: any measured drift rate of wavemeter, bandwidth meter, LNM or illuminator without service; any current (post-2015) statement of who recalibrates the wavemeter/bandwidth meter or against what; any evidence about whether the laser-to-scanner interface needs OEM-side licences; any wafer-handler (robot, pre-aligner) data for NXT, or reticle-handler data for DUV (only generic robot-teach and EUV-clamp patents); transmission degradation of DUV illuminator optics with numbers; uniformity (UNICOM) correction intervals; any Chinese-language source on chamber life, LNM or service by a domestic firm beyond the RSLaser-authored review; Cymer's own installed-base service model in China. SPIE full texts (blocked) would carry most of the missing numbers.
