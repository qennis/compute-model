# Q2 shared brief (all researchers read this first)

## The question
ChinaTalk is analysing the MATCH Act (S. 4281), which would cut off allied servicing of chipmaking tools in China. A Monte Carlo model estimates how far China's AI compute falls behind. Brief Q1 measured how each ASML DUV immersion scanner subsystem drifts without ASML service. **Q2 asks: how much die yield does that drift cost, and how much worse is it at advanced nodes than mature ones?** The verifier is building a small model: per critical layer, edge-placement error (EPE) = root-sum-square of overlay, CDU, LER/LWR, OPC/mask residual and focus-induced CD terms; layer yield = probability EPE stays inside the design-rule margin over the features at risk per die; die yield = product over layers × non-patterning yield. Every input needs a sourced low/central/high. **You are sourcing those inputs.**

If SMIC N+2/N+3 and CXMT's HBM DRAM node run close to their overlay/focus limits, modest drift collapses yield; if they have margin, drift barely matters. **No prior: find out which, and record disagreement.**

Full prompt: `/mnt/user-data/uploads/MATCH/research/Q2_PROMPT.md`.

## Nodes (use these strings in `node`)
`28nm`, `16/14nm`, `SMIC N+2` (7nm-class, Ascend 910B/C, Kirin 9000s), `SMIC N+3` (5nm-class, Kirin 9030 / Ascend 950-series reports), `CXMT 1y/1z` (CXMT's advanced DRAM for HBM; also record CXMT's actual node names, e.g. G3/G4, 18nm/16nm-class). Use `generic 7nm` / `generic 5nm` / `generic DRAM 1y` for industry (TSMC/Samsung/Micron/SK hynix) numbers that are not China-specific: the model will use them as anchors.

## Prior work (read only; reuse, do NOT re-pull)
All under `/mnt/user-data/uploads/MATCH/`:
- **Q1 verified claims**: index at `/mnt/user-data/outputs/Q2/work/q1_index.csv` (claim_id, grade, status, quantity, values, url, first 300 chars of quote); full records in `research/Q1/work/ws*/claims_ws*.jsonl`. **If a number is already there, cite its claim_id in `depends_on`/`derivation`; do not create a duplicate candidate.** Already in Q1 (examples): NXT:1980Di overlay ≤1.6 nm SMO / ≤2.5 nm MMO (W1-144); NXT:2000i 2.5 nm cross-matching (W1-145); NXT:2100i SMO 0.9 nm / MMO 1.3 nm (W1-147); NXT overlay history (W1-148); Nikon S631E (W1-156); derived matching term (W1-167); alignment accuracy needs 1 nm at 10nm / 0.67 nm at 7nm (W1-140); CD sensitivity ~3 nm per 100 fm E95 bandwidth (W1-013); wavelength stability by node (W1-014); level-sensor focus errors 7–15 nm with wrong offsets (W1-132); PAS 5500 machine focus 0.1 µm/month (W1-063); burl wear 5–80 nm/yr (W1-134); grid jump ~5 nm (W1-129); cooling-water pressure → 3–4 nm overlay (W1-110); encoder grid 8 nm → 2 nm residual (W1-142); stability-module control 2–3 nm (W1-121); SMIC 5nm-class yield "as low as 20%" (W4-036, D); Ascend 910C yield 20% (W4-044, C).
- **CTS report** (Brown & Khan 2026): `sourcing/CTS_DUV_2026.pdf`, plain text `sourcing/CTS_DUV_2026.txt` (pages split by form feed; index i = page i+1). Appendix C pp. 69–79 is CTS's yield model: Y = Yline × Ynonpatterning × Yrandom × Yoverlay × Yresidual; Yoverlay = [1 − exp(−κ(S/O)²)]^M, M = √(A/A0)·(L/L0), κ = 4.6 fitted to ASML 2014 investor day (20nm, 100 mm², 14 passes: <1% loss at 5 nm OPO, ~4% at 6 nm); OPO 1.5/1.75/2.0 (2100i), 3.0/3.25/3.5 (1980i); node OPO specs 6.0 (28nm), 4.0 (16/14), 3.0 (7nm); overlay-critical exposures 10/18/38; Appendix D pp. 80–86 has SMIC N+2 (30/40/50%) and CXMT yields. **CTS's numbers are a secondary synthesis: chase their footnoted primary sources (the reference list is at the end of the .txt) rather than citing CTS where the primary is openable.** CTS-as-source is fine (grade C) when the primary is not openable.
- `sourcing/B13b.md` / `B13b_subsystems.csv` (subsystem drift table and current "node factor": overlay 2/4/10, focus 1.5/2.5/4); `sourcing/B14.md` / `B14_fabs.csv` (AI-relevant fabs, SMIC/CXMT lines and tools); `sourcing/B15.md`.

## Grades and provenance (same as Q1)
- **A** primary or measured (OEM/fab/imec paper, datasheet, patent, filing, roadmap table with the number stated). **B** two or more independent secondaries agree. **C** a single secondary, or a derivation from A/B inputs. **D** forum, rumour, unclear.
- Provenance: `official` | `independent` | `third-party commercial` | `unclear or leaked`.

## Hard rules
1. **A search snippet is not a source.** Only record a candidate if you opened the document (WebFetch, PDF download, archive.org). Snippet-only finds go in your notes as leads with URL.
2. **Quotes are verbatim** with page/figure/table/section. If WebFetch only returned a model summary, say so in `researcher_notes` ("WebFetch summary; exact wording unverified"). Prefer fetching the PDF and extracting text (`pdftotext`) so the quote is exact; save PDFs to `/mnt/user-data/outputs/Q2/work/sources/` (new folder per file is not needed; just don't run anything from there).
3. **No prior.** Record conflicting numbers as separate candidates; do not average.
4. **Ranges over points.** Derived numbers show every step in `derivation`.
5. **Distinguish definitions.** Overlay numbers come as 3σ vs mean+3σ vs |max|; single-machine (dedicated chuck) vs matched-machine vs on-product (OPO). CD numbers as 3σ CDU vs range. EPE as total vs "EPE budget" per component. Focus as DOF vs usable DOF vs focus budget. **Always record which, in `quantity`.** These distinctions decide the answer.
6. Do NOT open, print or copy any `*apikey.txt` file. Write only inside your own files listed below.
7. Budget: about 35 web searches each. Prefer fetching documents you know exist: SPIE proceedings pages and open PDFs (many ASML/imec papers are on researchgate, imec-publications.be, asml.com, semiwiki, scholar mirrors), IRDS/ITRS roadmap PDFs (irds.ieee.org; ITRS 2013/2015 lithography tables are on archive.org and semiconductors.org mirrors), ASML product pages and investor-day PDFs, TechInsights/SemiAnalysis/TrendForce/Digitimes/Nikkei articles, theses on university repositories, patents. Chris Mack's papers and lithoguru.com are good for EPE statistics. If blocked, log it and move on.
8. Chinese-language sources welcome (Quinn reads Chinese); quote original + English in `researcher_notes`.
9. Checkpoint: **append each candidate as you find it** (python `json.dumps`, one object per line), so partial work survives interruption.

## What you write (in `/mnt/user-data/outputs/Q2/work/`)
- `rK_candidates.jsonl` — one candidate claim per line. Fields:
  `cand_id` ("Q2R1-001"), `workstream` (1, 2 or 3 = your researcher number), `node` (from the list above, or `all`/`tool`), `component` (one of: `overlay`, `CDU`, `LER/LWR`, `OPC/mask`, `focus`, `dose`, `EPE total`, `EPE statistics`, `design-rule margin`, `critical layers`, `multipatterning`, `features at risk`, `tool spec`, `drift mapping`, `reported yield`, `non-patterning yield`, `process sensitivity`, `other`), `subsystem` (Q1 subsystem string if it is about a scanner subsystem, else blank), `quantity` (what exactly, with its statistical definition), `value`, `low`, `high`, `unit`, `uncertainty_type` ("stated range" | "derived bound" | "point" | "qualitative"), `source_title`, `url`, `date`, `page_or_figure`, `quote` (verbatim), `source_type` (SPIE paper | journal paper | roadmap | textbook | thesis | OEM web page | OEM presentation | annual report | patent | teardown report | analyst report | news | forum | other), `provenance`, `proposed_grade`, `opened` ("yes"), `depends_on` (Q1 claim_ids or other cand_ids used), `derivation`, `researcher_notes`.
- `rK_notes.md` — running log: each search and its result (hit / dead end / blocked / paywalled), unopened leads with URL, and an end summary: what you found per node, what you could not, conflicts between sources.

## Assignments

### R1 — EPE and overlay budgets by node; process sensitivities
For each node (28, 16/14, generic 7nm & SMIC N+2, generic 5nm & SMIC N+3, DRAM 1y/1z):
- **Total allowed EPE** and its split: overlay, CDU, LER/LWR, OPC/mask residual, focus-induced CD. Targets: ASML holistic-EPE papers (Mulkens et al., SPIE 2017/2018 "Holistic approach for overlay and edge placement error"; "Patterning control strategies for minimum EPE"), imec EPE budget papers (N7/N5/N3, e.g. Ronse, Bekaert, Mc Namara), TSMC/Samsung/GlobalFoundries authors, Chris Mack on EPE and stochastics, Ban/Pan/Bencher on SAQP EPE budgets, IRDS 2020–2023 Lithography chapter and ITRS 2013/2015 lithography tables (overlay 3σ, CDU, LWR by year/node).
- **Overlay requirement** by node (on-product, 3σ or mean+3σ — say which); compare with CTS's 6.0/4.0/3.0 nm.
- **EPE statistics:** how a failure probability is computed from EPE σ and margin; the number of features (vias, contacts, cut/line ends) at risk per die or per cm²; the sigma requirement (e.g. "7σ/8σ" for billions of vias); whether EPE tails are Gaussian or fatter (stochastic tails). This sets how sharp the yield cliff is.
- **Process sensitivities**: CD vs focus (Bossung curvature, nm CD per nm defocus², usable DOF by node), CD vs dose (nm/% exposure latitude), overlay-to-EPE (for SAQP/SALELE, LELE: EPE includes 1× or ½× overlay?). DRAM: storage-node-contact/landing-pad overlay budgets.

### R2 — Process structure by node; SMIC and CXMT specifics
- Number of **critical layers**, and how many are multipatterned (LELE, LELELE, SADP, SAQP, SALELE), with pitches: fin, gate (CPP), M0/M1/M2 (MMP), contact, via. Per node: 28, 16/14, generic 7nm DUV (TSMC N7), SMIC N+1/N+2/N+3, CXMT DRAM.
- **Which layers set the yield** (fin cut, gate cut, contacts, M0–M2, V0/V1; DRAM: active, word line, bit line, storage node contact, landing pad, capacitor).
- **Design-rule margins**: via/contact enclosure, line-end/tip-to-tip, cut placement tolerance — the "M" in the model (nm of allowable EPE).
- **Features at risk per die**: via/contact counts per mm² or per die (e.g. ~10^9–10^10 vias for large dies), DRAM cells per die.
- Sources: TechInsights (Kirin 9000s/9010/9020/9030 and Ascend 910B/910C teardowns; SMIC N+2/N+3 pitches), SemiAnalysis, Angstronomics, WikiChip, imec, IEDM papers (TSMC N7 IEDM 2016; Intel 10nm/7nm), TechInsights CXMT DDR4/DDR5/LPDDR5 (18.5nm / 16nm "G4") reports, CTS App. C footnotes 104–109 (layer assumptions; chase their sources).
- Give **ranges**.

### R3 — Tool performance, drift-to-error mapping, reported yields
- **Specs** (reuse W1-144/145/147/148/156/167; add what's missing): NXT:1980Di/Ei/Fi, 2000i, 2050i, 2100i — single-machine overlay, matched-machine overlay, on-product overlay where reported, focus uniformity / focus control, CDU (intrafield/full wafer), dose control/uniformity. ASML product pages (also archive.org copies of retired pages), ASML investor days (2014 overlay-yield slide that CTS uses, 2018, 2021, 2024), SPIE papers on NXT performance.
- **Matched-machine reality**: mix-and-match overlay between generations; OPO achieved in production at 7nm on DUV (TSMC/Samsung/SMIC if any).
- **Drift-to-error mapping** for scanner subsystems whose drift hits yield (use Q1 subsystem names): how a unit of drift becomes overlay, focus or CD error — e.g. stage grid / encoder drift → overlay nm; level-sensor offset → focus nm; lens aberration Zernike drift → overlay (Z2/Z3) and best focus (Z4) and CD; lens heating → focus/overlay; bandwidth/wavelength → focus and CD (W1-013/014 exist); dose drift → CD (nm/%); reticle heating → magnification overlay; immersion water temperature → focus/overlay. Also **what fraction a fab's own feedback loops (APC on its own metrology) remove**, since that is what remains after ASML leaves.
- **Reported yields and operating point**: SMIC N+2/N+3, Ascend 910B/910C, Kirin 9000s, CXMT DDR5/LPDDR5/HBM3, with dates and sources (Reuters, FT, Nikkei, TrendForce, Digitimes, Morgan Stanley via press, SemiAnalysis, Korean press, Chinese press); and any reported cause (litho vs other). Which scanners SMIC's advanced lines use (1980i vs 2050i/2100i; see B14).

## What the verifier does
Opens each source, checks quote and number, assigns grade/provenance, sets accepted/corrected/rejected. Candidates whose quote cannot be found in the opened source are rejected. Make the verifier's job easy: exact URL (PDF link if possible), exact page/table, verbatim quote.
