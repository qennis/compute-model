# R2 notes (WS1: projection lens, immersion hood/water, software/calibration)

NOTE on IDs: r2_candidates.jsonl already held W1R2-001..006 (Akoustis/PAS 5500 licence-key, warranty, remote-data claims on software/calibration) written by another process before I appended. I kept them untouched and number my own claims from W1R2-101 upward to avoid collisions. Those six are NOT mine; they are PAS 5500 (old i-line/KrF stepper) evidence, not NXT.

Tools: WebFetch returns summaries only; Chrome (claude-in-chrome) shared with other researchers; I use tab 174386628. patents.google.com blocked from curl, but same-origin fetch() in Chrome gives full patent text (verbatim). SPIE digital library pages are Incapsula-blocked for WebFetch.

## Log
- [patents, Chrome fetch] Opened full text: US11573496B2, US11036144B2 (WebFetch), US12078938B2, US8736807B2, US9632426B2, US8587762B2, US11086239B2, US9715181B2, US8793099B2, US7652749B2, US8605253B2, US7808615B2, US11550234B2, US10317804B2, US8760616B2 -> candidates W1R2-101..128. 
- [ASML product pages NXT:2050i, NXT:2100i] opened in Chrome -> 109-112.
- SPIE 9780 (NXT:1980Di, de Graaf 2016) abstract opened (astronomicaltelescopes.spiedigitallibrary.org subdomain works in Chrome; other SPIE subdomains return Incapsula challenge): abstract only; says "reticle temperature conditioning will reduce reticle heating overlay", productivity 250->275 wph; no lens numbers. Not logged as claim (no new info on my subsystems).
- SPIE 6154 (immersion defect mechanisms) and SPIE 7273: Incapsula-blocked in Chrome (dead end).
- TU/e student thesis "Inline lens heating calibration" (Gabriels 2005): record page only, no abstract/PDF -> lead only (https://research.tue.nl/en/studentTheses/inline-lens-heating-calibration/).

## Search / fetch log (R2; subsystems 2, 5, 8)
WebSearch (about 20 used before the shared search budget ran out; after that only direct fetches in Chrome/WebFetch):
- "ASML lens heating feed-forward FlexWave..." -> hit (patent list: US11036144, US8570485, US9746784, US8736807, US12078938, US11573496); SPIE 7973 and 10147 pages blocked (Incapsula).
- "immersion hood cleaning patent ASML" -> hit (US9632426 TSMC, US8648997, US9599908, US11086239, US8125610).
- "ASML last lens element contamination..." -> hit (US8654305, US8817226, US7522259 Nikon-era cleanup).
- "Zeiss immersion last element exchangeable" -> hit (US8605253 / US10042265 Zeiss repair-by-exchange).
- "Zeiss compaction rarefaction manipulator" -> hit (US7808615, US7203007, US10976667).
- "PARIS sensor ... ILIAS" -> dead end for patents naming PARIS; product page gave the definition (NXT:2050i page).
- "ASML patent software option license key" -> US7652749 (software upgrades) opened; no licence-key patent for scanners found.
- "ASML machine constants calibration" -> US9715181, US8793099, US10642161 (404 on Google Patents).
- "BaseLiner GridMapper LithoInsight product pages" -> search budget exhausted; ASML /holistic-lithography URL 404; /computational-lithography opened (nothing on BaseLiner).
- Chinese query (浸没式光刻机 投影物镜 像差 老化 ... ) -> mostly patents; hit = Zhejiang University review (激光与光电子学进展 2022) opened via pdf.js.
- Hosts blocked from Bash/curl (403 CONNECT): patents.google.com, researching.cn, repository.tudelft.nl, research.tue.nl, arxiv, web.archive.org. All worked inside Chrome. Method: same-origin fetch() of patents.google.com/patent/<no>/en then DOMParser -> regex; PDFs via pdf.js loaded from cdnjs.
- SPIE digital library: only astronomicaltelescopes.spiedigitallibrary.org subdomain rendered (abstract only); remotesensing., journals., nanophotonics. subdomains returned Incapsula challenge (empty body). So no SPIE full text.
- TU Delft repository search URL ignores query parameter in Chrome (returned generic results) -> no thesis found. TU/e record "Inline lens heating calibration" (Gabriels 2005) is a lead (no abstract/PDF online).

## Leads not opened (snippet only; NOT candidates)
- SPIE 7973 (2011) "Characterization and control of dynamic lens heating effects under high volume manufacturing conditions" (ASML; Incapsula block).
- SPIE 10147 (2017) "Reticle heating feed-forward control (RHC2) on NXT:1980Di" (blocked).
- SPIE 8683 / 6924 / 7273 ASML immersion-scanner papers (Streefkerk, Bouchoms et al.) (blocked).
- JM3 6(1) 010501 "Defect reduction with special routing for immersion lithography" (blocked); SPIE 6154 "Immersion-specific defect mechanisms" (blocked).
- Fu-Jye Liang (TSMC) SPIE paper "water-leakage mechanism of the immersion hood" (profile snippet only).
- US8817226 / US8269946 (in-situ lens cleaning with ozone; Nikon/ASML Holding), US9658536 (TSMC in-line inspection and clean), US8648997 (member with cleaning surface) - not read.
- US10042265 (Zeiss continuation of US8605253) - not read.
- ASML recruiting page tabs (China) opened by others; Neways page on refurbishing ASML control units (seen in shared Chrome; other researcher).

## Dependency map found (lens/hood/software)
- Lens-heating correction needs: on-table aberration sensor (PARIS = Parallel ILIAS; US11573496 sensor S; NXT:2050i page), illumination settings (sigma, polarization, dose; FlexRay mirror array from Zeiss), reticle transmission, immersion-water temperature (US9482967, US8736807), manipulators in the Zeiss lens. Model: 5 fitted parameters (US12078938); can self-update from production lots (US10948832); fall-back = more frequent feedback measurements when the feed-forward model is inaccurate (US9482967) -> uptime (throughput) loss, not an immediate yield cliff.
- Slow ageing (compaction/rarefaction): irreversible and dose-proportional (US7808615), fluence depends on layer type, illumination, element (Cymer/Nikon 2005); manipulators trim it until range is exhausted (US11036144: "limited range"); end state = element exchange by Zeiss (US8605253) with spare pool and machining; field-repair possible per patent but needs Zeiss spares.
- Last element contamination/degradation: resist leaching deposits (US8654305), coating/bulk attack by immersion liquid (US8605253); older practice = manual solvent cleaning with lens removal; later = in-situ UV/O2 or ozonated-water cleaning (US8654305, US9599908).
- Hood: contamination -> contact angle falls (US8587762) -> liquid loss/defects; porous-member clogging needs off-line megasonic cleaning (US8760616) or in-line ozone/peroxide cleaning with at most about 1 h downtime (US9599908); NXT:2050i hood is a new design (ASML page).
- Wafer-table coatings: Lipocer degrades under DUV + water -> hydrophilic, droplets, focus misreads, sensor drift (US11550234); cover ring redesigned as superlyophilic to avoid coating wear (US10317804). Ends in table/module swap.
- Water temperature: whole-scanner module conditioning needs differences < 10 mK (US10114298); 1 mK in a hydrocarbon immersion fluid = 5.5 nm path over 10 mm (US8089609). Fab-supplied LCW pressure stability matters (US8068208, TSMC): 3-4 nm overlay.
- Software: daily stability module needs monitor wafer + special scatterometry reticle + metrology tool + baseline from reference-substrate set-up (US9715181, US9310698, US8793099); routine calibration interruptions "several hours" (US9715181); upgrades change calibration state, fabs reluctant to upgrade (US7652749); ASML sells time-based software licences (AR 2025) but no statement tying them to scanner firmware; ASML customer portal distributes ASML-specific software tools; training of customer engineers (ASML customer support page).

## Implied drift bounds (tolerance / interval) - what could and could not be derived
- No NXT tolerance + OEM interval pair was found in any opened document for lens, hood or software. I did NOT derive a lens drift bound.
- Only usable pair: stability module is reset "each day" (US9715181/US9310698), and the same ASML patent family frames fab budgets of a few nm overlay; B13b cites SPIE 7971 (snippet, unopened) for "1-2 nm within the product cycle time". Tolerance 1-2 nm / 1 day gives an implied fastest uncorrected drift of order 1-2 nm per day, but the 1-2 nm figure is unopened and the daily interval is a fab convention, so this is only an order-of-magnitude, grade C, and sits in the stage grid row (R3), not the lens.
- Manipulator mechanical life: design floor 1e9 cycles (Zeiss US10976667) -> 0.76 to 11.4 years of continuous use (derivation in W1R2-138). Discrete fracture, not drift.
- Other agent's PAS 5500 claim (W1R2-003): machine focus +/-0.1 um per month on a 1990s stepper; not transferable to NXT.

## What happens past an interval (graceful vs cliff), from the sources
- Lens heating: graceful in uptime (more feedback measurements, US9482967); yield cliff only if sensor or software absent.
- Hood: graceful (condition indicators, throttling stage speed implied by ASML 2050i page 'fewer slowdowns'); cliff = leaks/defects when contact angle loss crosses containment limit; no numbers.
- Calibration: US8793099 states the trade-off explicitly: more frequent calibration gives a larger process window but more scheduled downtime; too much drift and the system 'will likely not meet specification' (threshold, not gradual).

## End summary
Found: 52 entries in r2_candidates.jsonl, of which W1R2-101 to 152 are mine (W1R2-001 to 006 were written by another process, about PAS 5500 licence/warranty; left untouched). All are opened documents (mostly ASML/Zeiss/TSMC patents read in full text via Chrome; ASML product pages; ASML Annual Report 2025; Zhejiang University review PDF; Laser Focus World by Cymer/Nikon).
Biggest gaps: (1) no spec tolerance paired with an OEM calibration interval for lens, hood or software; (2) whether on-tool loops (stability module, lens heating calibration) need ASML-only software, special reticles or licence keys; (3) hood and last-element replacement intervals (no number anywhere); (4) PARIS coverage/range and manipulator range in nm; (5) SPIE full texts and theses (blocked/not found); (6) Chinese-language sources on NXT lens/hood service (only a general review found).
