# PAP: licensed papers (2026-10-27 night)

Block PAP did two things: it ingested the 40 papers Quinn supplied into the corpus, and it re-derived from them. Claims are in
`docs/hillclimb/rederive/PAP/claims.csv` (RPAP-001..031; dry-run: 31 valid, 0 errors). Proposals are in
`docs/hillclimb/rederive/PAP/proposals.csv` (13 rows).

## Ingest
- **Where the papers went.** 40 PDFs from `MATCH_papers/` were copied, not moved, to `raw/filings/papers/` (gitignored).
  - `MATCH_papers/` is now in `.gitignore`.
  - The manifest is `raw/manifests/papers.csv`. It records the sha256 of the copy (identical to the original), DOI, title, authors, venue and year from Crossref, affiliations read by hand from each first page, the companies, and firm_id.
  - Text is in `build/corpus_text/papers/<sha>.txt.gz`. It was extracted with pypdf, the extractor the quote check uses.
- **Code.**
  - The ingest code is `pipeline/corpus/papers.py`.
  - `pipeline/corpus/lookup.py` reads `papers.csv`: doc_type "paper", kind "paper", URL `https://doi.org/<doi>`.
  - `corpus_sha256` claims validate against it.
- **Missing DOIs.** Three requested DOIs were not supplied: 10.1117/12.2515653, 10.1117/12.2516613 and 10.1117/12.2583729.
- **The extra file.** `PDFSolutions_EDTM2022_BEOL_OVL_Metrology_HICC.pdf` was not on the request list. Its DOI is 10.1109/edtm53872.2022.9798109, found by a Crossref title query and checked against the printed authors and venue.
- **Scrambled text.** 10.1117/12.2087112 (ASML, NXT:1970Ci/XT extensions) extracts as scrambled two-column fragments. Its numbers cannot be quoted until it is re-extracted with another tool.

## Changes proposed
- **svc.scanner_q1.coupling.U: widen low, 0.3|0.5|1 to 0.007|0.5|1.** TSMC (SPIE 7971, 2011, A) measured one scanner's overlay state over 113 days. With Baseliner correction it stayed at about 4 nm, within a 2 nm range. Without correction it drifted to about 5 nm (RPAP-013/014/015).
  - On the model's reference curve this is 0.26 a quarter if read as an RSS addition, or 0.007 if read as a linear shift. Both are below the old low.
  - Flag: the evidence puts the central at 0.01-0.26, not 0.5. Moving it needs a second measurement.
- **svc.scanner_q1.setup.yield_loss: widen high, 0|0.2|0.33 to 0|0.2|0.8.** After a stage exchange, monitor overlay jumps to about 10 nm and is restored to 2.1-2.8 nm only by Baseliner (Samsung, RPAP-019/020). At TSMC an intervention adds more than 6 nm (RPAP-018).
  - Residuals of 3-5 nm left after the fab's own alignment (W1-129) give a critical-layer loss of 0.28-0.83 on the reference curve.
- **litho.light_src.mean_yr: re-base, values unchanged (0.5|0.9|2.7).** Cymer measured fab laser utilisation of 17, 32 and 41 Bp/yr, and says memory fabs often reach 40. With the 30-40 Bp module interval (B5-009, C), that gives 0.73-2.35 years, which the current range covers.
- **Kept with better reasons and evidence ids:** litho.light_src.k (wear-out direction); and the svc.scanner_q1 rows light_source, bandwidth, level, grid, lens_heating, lens_ageing, setup.hours and coupling.r; and curve.* (nothing in these papers).
- **Evidence leans low on two rows:**
  - svc.scanner_q1.bandwidth.drift_q: the laser's whole simulated CDU contribution, 0.91 nm, is D = 0.002 on the N+2 CD curve.
  - svc.scanner_q1.level.drift_q: TSMC's loop-off focus excess is about 0.004 a quarter, below the central.
  - Neither row is narrowed: one is a simulation at another node, the other one tool pair on a serviced tool.

## What these papers do not state
- **No unserviced tool.** Every measurement is on a tool under OEM service: PM continuing, OEM software and reference wafers in place. A loop-off experiment (Baseliner or SBC off) is the closest thing to "fab loops lost". Nothing measures a tool whose OEM has left.
- **No drift rate over quarters.** The longest loop-off series is TSMC's 113 days, on one scanner, read from a figure-level trend (a mean of about 4 nm going to about 5 nm). Samsung's SBC-off series is 4 weeks and is dominated by a stage-exchange step. Nikon's is 5-8 days; NXT:1950i's is 6 days.
- **No yield-versus-overlay, focus or CD curve.** The papers give EPE budgets, simulated tails (ASML 5 nm SRAM: 0.72% open-via points at a 2.5 nm 3σ overlay budget) and defect shares (SK hynix). The curve.* rows rest on Q2 as before.
- **No light-source part life.** Chamber and module life in pulses is still B5-009 (C). The 60 to 80 Bp RAIKIRI and 50% life-extension papers are the missing DOIs. Failure rates, MTBI, and the share of light-source faults solvable without Cymer are also missing: FDC auto-classifies 60%, but who fixes them is not stated.
- **Chinese fabs.**
  - SMIC (CSTIC 2023): APC overlay under 15 nm for conventional litho; stitching residue 3.5 vs 9.8 nm.
  - CXMT (IWAPS 2022): NXT:1980Di alignment residuals of 0.75-4.8 nm by mark count.
  - YMTC (SPIE 2022): feed-forward halves on-product overlay; rework rate from more than 60% to under 10%.
  - HICC (EDTM 2022): V0-M1 out of spec before an APC fix.
  - None gives tool-to-tool matching, drift rates or service practice. All predate or ignore the 2022-24 service withdrawals.
- **Never stated:** recalibration time for a Baseliner run in hours, reference-wafer wear, the Zernike-to-overlay conversion for an NXT lens, or which silica the lens uses.
- **What would settle these:** overlay, focus and CD monitor logs from Entity-List fabs after OEM service ended; Cymer/Gigaphoton module-life distributions; the three missing DOIs.

## Mechanism findings
- **Coupling growth.** coupling.U × r × t makes the loop-off loss grow quadratically. The measured loop-off behaviour is a step (Samsung: constant offset over 4 weeks after a stage swap) plus a slow trend (TSMC: about 1 nm over 113 days). Neither shows acceleration. Worth a check against the U central.
- **Lens heating channel.** lens_heating is on the focus channel only. imec measured lost lens-heating control as CD through pitch, about 10 nm at isolated pitches with correction off (RPAP-025).
- **Lens ageing time basis.** Lens ageing (compaction) is dose-driven (RPAP-028), so its rate follows pulses per year (17-41 Bp/yr measured), not calendar time.

## Not done
- **Unproposed rows.** The svc.scanner.*.recal and node_x rows, svc.scanner_q1 dose, welle, matching, alignment and reticle, and etch.esc.*: no paper bears on them. There is no etch paper in the set.
- **Q3 papers.** The Q3-related papers (multipatterning pass counts: ASML 2015 SADP + 2 ArF cuts at 10 nm and SAQP + 4 at 7 nm; Samsung 20 nm DRAM 3 vs 1 ArF-i layers for the honeycomb) have no row; litho.kappa0 is normalised to 1.

## Verifier (Fable 5.1, 2026-10-27)

Outputs: `docs/hillclimb/rederive/PAP/verdicts.csv` (13 rows: 10 accept, 3 amend, 0 reject), `claim_verdicts.csv` (31 rows: 28 accept, 3 amend), `claims_verified.csv` (31 rows, dry-run 31 valid / 0 errors).

**Claims.** All 31 quotes match the stored pypdf text exactly (checked by script against `build/corpus_text/papers/<sha>.txt.gz`). Arithmetic in the derivations is right (RPAP-006: 9-16 h = 0.10-0.18% of 8,760 h; Mp/day x 365 reproduces 32, 41, 17 Bp/yr). The Samsung figure text the block cites in RPAP-019's notes is in the stored text (SBC off: X 7.69/7.82/7.89/6.91, Y 9.32/10.23/10.35/10.23 nm). Three corrections: RPAP-031 grade A -> B ("typically one or two times a week" is ASML describing typical practice, not a measurement); RPAP-022 unit "nm (99.7%)" -> "nm (matched machine overlay)" (the paper states no confidence level); RPAP-013 notes gain the loop-off counterpart in the next sentence ("the variation of exposure state within 4 nm was reached"). Grades otherwise follow the scheme (A for TSMC/Samsung/Nikon/ASML/imec/Cymer measurements, B for OEM typical figures, simulations and the IOE review).

**svc.scanner_q1.coupling.U: amended, 0.3|0.5|1 -> 0.13|0.5|1 (not 0.007).**
- Definition fit holds: Baseliner is the stability loop, so TSMC's loop-off drift of the scanner state is U's quantity (the drift the loop removes), measured on a serviced tool (PM continuing), which makes it a lower reading for an unserviced tool and so fit for a low end.
- The block's 0.007 is a mixed conversion: a linear-mode addition (1 nm) placed on the RSS-mode curve (D50 3.77 nm, beta 3.284). The model's linear mode (`overlay_linear`) reads overlay on its own curve, `curve.n2.overlay_lin_defect.d50` 2.085 nm, `curve.n2.overlay_lin.beta` 1.931, on which 1 nm is D = 0.168 = 0.135 a quarter. The consistent pairs are 0.26/q (RSS on RSS) and 0.135/q (linear on linear); the low end is set at 0.13.
- The block's flag that "the evidence puts the central at 0.01-0.26" is withdrawn. A drift linear in nm is convex in yield units (beta 1.9-3.3), so a per-quarter U read from TSMC's series depends on the horizon: 0.8 nm/q is 0.40/q over a year and 0.77/q over two years on the linear curve (0.10 and 0.51 on the RSS curve). Over the one to two years at which U x r x t matters, the same measurement is consistent with the 0.5 central. This horizon dependence is itself a mechanism point for the lead: U is a constant rate in a model whose yield units are a power of nm, so any loop-off series in nm maps to U only at a chosen horizon.

**svc.scanner_q1.setup.yield_loss: amended (values 0|0.2|0.8 accepted; reason rewritten).**
- The block undersold its own evidence. Monitor-wafer overlay is measured after the scanner's wafer alignment, so Samsung's 6.9-10.4 nm with SBC off over four weekly monitors is the post-alignment residual of a stage exchange on that tool, not the pre-alignment jump. The "2-5 nm residual after alignment" the block assumed is therefore below the record, not above it; the unmeasured absorber is the fab's per-lot APC on product (fab software, retained after a cut), which the amended reason names as the reason the central stays at 0.2.
- The 5 nm that sets the high is Q1's own physical bound for the residual (W1-129, A: "in the region of 5 nm, which wafer alignment can only partly correct for") converted on the Phase-6 curve; the old high 0.33 corresponds to a 3.0 nm residual and was inconsistent with Q1's own bound. Arithmetic checked: 2/3/5 nm -> loss 0.08/0.28/0.83; 9.7 nm -> 1.0. Under `overlay_linear` the same residuals lose 0.47/0.75/0.98, so 0.8 is the edge there too.
- Mechanism finding: `model/china.py` line 606 applies v as a per-quarter exponent (kept share e^-(lambda v p)); `realloc_derate` (line 192) and the row's definition treat v as a share (1 - v p). At the old high 0.33 the two differ by 0.33 vs -ln(1 - 0.33) = 0.40; at 0.8 by 0.8 vs 1.61. With the high now at 0.8 the drift path understates the loss by about half at the top of the range. Not changed (no code edits); for the lead.

**litho.light_src.mean_yr: amended (values unchanged; reason corrected).** The block's reason says the life in pulses "is still grade C", but P2A-032-q2 (A, Cymer's page, already cited) gives the 40 Bp service interval directly and q1/q3 a further 20-25% ("a single touch per year", about 48-50 Bp). Also added: the 2007-08 pulse rates are for 4 kHz XLA lasers and bound today's usage from below; Cymer's one touch a year at ~50 Bp implies ~50 Bp/yr at a typical 2024 site, matching B5-009-g1's 45-51. The range 0.5|0.9|2.7 covers 0.73-2.67 years over the measured and typical usages; not narrowed because usage at the Chinese AI fabs is not measured.

**Ten keeps accepted.** Each conversion recomputed (bandwidth 0.91 nm -> D 0.0021, central 0.01/q for two years = 2.74 nm CD; level sqrt(12^2-4^2) = 11.3 nm -> D 0.0014 a month). Two reasons quote passages that have no claim row: setup.hours ("can take many hours", IBM/ASML ASMC 2011, in d03bc71259a0...; "for lengthy intervals", GlobalFoundries, in ce132dd3884d...) and the curve row (500,000 Monte Carlo points, 0.72% open-via, in 1285353818b1...). All three verified present in the stored text; if the lead wants the setup.hours clauses in derivations.csv they should become claims, otherwise drop them.

**Systemic.** (1) Mixed-mode curve conversions: any nm-to-yield-unit step must name which overlay curve it uses and match it to how the nm was read (quadrature on the RSS curve, linear on the linear curve); the block's one error of this kind produced a 20x understatement. (2) Per-quarter rates read from short series in nm are horizon-dependent on these curves; every such reading should state its horizon. (3) The exponent-vs-share inconsistency on setup.yield_loss is a code finding that matters more now that the row's high is 0.8.
