# R1 notes: search log

Tooling notes: curl to arbitrary hosts returns 403 at proxy (CONNECT tunnel failed); no PDFs could be downloaded, so sources/ is empty. WebFetch works for fractilia/squarespace, sec.gov, semiengineering, pdf.com, ispd.cc, ednasia, semantic scholar API (intermittently). SPIE Digital Library (all subdomains) = Incapsula bot block; PMC = reCAPTCHA; HAL = Anubis; researching.cn PDF = robots-disallowed. WebFetch returns model summaries and quotes only <=125 chars, so all quotes are short, and all candidates carry "WebFetch summary; exact wording unverified".

## Search log (WebSearch)
1. "Mulkens holistic approach overlay EPE SPIE ASML EPE budget pdf" -> titles only; SPIE blocked; found Mack/Fractilia PDFs. HIT (Mack 2023).
2. "imec EPE budget N7 N5 N3 ... Ronse Bekaert" -> SPIE titles only; dead end (blocked).
3. "EPE budget 7nm node total EPE nm ..." -> semiengineering Patterning Problems Pile Up (HIT, C), PDF Solutions EDTM 2019 (HIT, C).
4. "IRDS 2022 lithography ... overlay table" -> IRDS PDFs open, but table bodies do not survive text extraction (DEAD END for numbers); ITRS 2013 Litho: also tables lost.
5. "on-product overlay requirement 7nm 3 nm 5nm 2 nm ... Mulkens" -> semiengineering overlay articles (HIT, C).
6. "overlay and edge placement control strategies for 7nm node Mulkens" -> SPIE blocked.
7. "SAQP EPE budget overlay ... Bencher OR Ban OR Pan" -> patents/SPIE profiles; dead end.
8. "imec-publications.be EPE budget via hole N5 N3" -> patents, science.gov topic pages; dead end.
9. "EPE fundamentals and impact of EUV" -> SPIE (blocked); science.gov abstract snippet only (lead).
10. "Monte Carlo simulation of EPE 4.0 sigma 100 billion patterns" -> dead end.
11. "SALELE overlay requirement EPE metal pitch" -> ednasia imec/Mentor (opened; qualitative only).
12. "lithoguru Mack EPE statistics tails" -> Fractilia 2024 Intel paper (HIT), EUVL 2023 Mack deck (unopened lead).
13. "usable DOF ArF immersion 7nm" -> patents/MDPI; PMC blocked (dead end).
14. "ASML EPE holistic lithography asml.com" -> SEC ASML Investor Day 2018 EX-99.5 (HIT).
15. "ASML investor day 2014 overlay yield" -> SEC 2014 EX-99.4/99.5 (lead; R3's remit).
16. "focus control budget 7nm DOF" -> SPIE only; Chinese Optics review (no numbers).
17. "Bossung CD sensitivity defocus ..." -> patents only; dead end.
18. "semiwiki EPE overlay budget 7nm SAQP" -> semiwiki forum post (qualitative).
19. "arxiv EPE ..." -> nothing open.
20. "Fred Chen semiwiki ..." -> nothing numeric.
21. "SMIC 7nm N+2 DUV multipatterning overlay ..." -> found SPIE 'generalized edge-placement yield model for the cut-hole' abstract (blocked); heise/3dtested (R2/R3 remit).
(Semantic Scholar API via WebFetch: abstracts for DOIs; used 4 calls.)
22. "DRAM 1z 1y overlay budget storage node contact ..." -> SPIE profile pages only; dead end.
23. "semiengineering DRAM scaling overlay EPE 1b 1a ..." -> SPIE only; found semiengineering EPE knowledge center (opened; led to 3 article fetches).
24-25. Mack "Bossung/DOF/lithoguru" and "usable DOF ArF immersion 7nm" -> patents/SPIE/MDPI; MDPI Micromachines 2022 opened (HIT, B).
26. "Jiang Discussion on Overlay Control for 2X nm ... CSTIC 2015" -> dead end; IEEE Xplore page empty.
27. Chinese-language query on EPE budget/overlay -> returned only SPIE/science.gov/researching.cn; no Chinese primary source found (researching.cn PDF robots-blocked; the page m.researching.cn/articles/OJfc82d18e60ad5ea1 opened: Cao et al. 2024 EUV EPE review, no budget numbers, says OPO "is becoming the most important factor limiting yields" at 3 nm logic, and stochastic share >50%).
28. extended-mode query on 193i focus budget/DOF -> MDPI + XT:1900 paper (HIT).
29. exposure latitude / DOF measured -> semiconductor-digest 2005 imec (opened, low value) and LBL EUVL 2010 ASML/imec deck (HIT: EL, nm/% dose sensitivity, DOF, CDU, MEEF).
30. non-Gaussian tails stochastic EPE -> Naulleau 2017 eScholarship (HIT).
(Total WebSearch calls ~33; many direct WebFetch of known URLs: SEC ASML investor day 2014 (Ex 99.3, 99.7) and 2018 (Ex 99.5), IRDS 2020/2022, ITRS 2007/2013, Ghaida UCLA, Burn Lin ISPD 2012, de Klerk SPIE 2007, semiengineering articles.)

## Failures / blocked (do not retry)
- SPIE Digital Library (all subdomains, incl. PDFs): Incapsula bot wall. Affects: Mulkens 2015/2017/2018, Dillen 2023, Jeong 2020 DRAM EPE, Tabery 2019, Gabor 2018 JM3, Mack-Adel SPIE page, Zhou 2021 contour EPE.
- PMC (MDPI mirror) reCAPTCHA; HAL Anubis; researching.cn PDF robots-disallowed; ieeexplore empty; anandtech redirects to forum.
- OpenAlex search endpoint returned HTTP 429 (WebFetch proxy said not to retry that page); single-DOI OpenAlex lookup worked once; Semantic Scholar API worked 4 times then failed (CLIENT_ERROR, probably rate limit).
- curl: 403 at proxy for every external host; zero PDFs saved. Therefore no `pdftotext`; all quotes are from WebFetch output (short quotes only; the tool refuses quotes >125 chars). Verifier should treat every candidate as "WebFetch summary; exact wording unverified" and open the URL.

## Unopened leads (URL / DOI)
- Jeong et al. (SK hynix/ASML) "Understanding advanced DRAM EPE budget and opportunities for control", doi 10.1117/12.2551997: DRAM EPE budget by component (best single lead for CXMT/DRAM 1y/1z). Related: 10.1117/12.2584149 (EPE wafer mapping advanced DRAM, 2021); 10.1109/EDTM55494.2023.10102957 (SK hynix, 1x nm DRAM EPE + ML); 10.1117/12.3051176 (in-die overlay and tilt for DRAM EPE, 2025).
- Mulkens et al. SPIE 9422 94221Q (2015) "Overlay and EPE control strategies for the 7nm node using EUV and ArF"; SPIE 10145 1014505 (2017) "Patterning control strategies for minimum EPE in logic devices"; SPIE 10585 105851L (2018) "Holistic approach ... 5nm". Abstract of 2018 paper: 5nm logic = SAQP ArFi + EUV line cuts; "local CD distribution needs to be characterized beyond 6 sigma".
- Dillen et al. (ASML) SPIE AL 2023, overlay ~1/3 of EPE (reported at semiengineering 2023-05-18).
- Tabery et al. (ASML/Brion) SPIE 10959 109591U (2019) voltage-contrast EPE estimation: CTS's source for residual EPE loss; and "Analysis of EPE at the 5nm node and beyond" IITC 2021 10.1109/IITC51362.2021.9537543 ("5nm of maximum EPE is produced").
- Jiang et al. CSTIC 2015 ieeexplore 7153357 (SMIC authors, overlay 2X nm and beyond): CTS's source for 28nm/16-14nm OPO specs.
- Schmitt-Weaver et al. SPIE 9050 90501S (2014): ASML "<5 nm OPO at 16/14nm" (CTS fn 112).
- Gabor et al. JM3 17(4) 041008 (2018) full text on 7-8 sigma design-rule testing; Kobayashi 2018 "Monte Carlo simulation of EPE" (4.0 sigma, 100 billion patterns/die).
- Mack/Fractilia: https://www.fractilia.com/s/EUVL-2023-Mack-Stochastics-and-EPE.pdf (opened: measured stochastic EPE terms for line/cut: sigma_CDcut 0.59, sigma_PPEcut 0.45 nm; slide 12 2mu/sigma = 9.5 at 1 ppm, 12 at 1 ppb); Fractilia 2021 Severi-Lorusso-De Simone-Mack (opened: ~29k holes/run; stochastics-only LCDU 2.3-2.8 nm EUV contacts; no tail characterisation).
- ASML Investor Day 2018 Ex 99.5 slide 4 image (scanner share of EPE): numbers not usable from text extraction.
- Wikipedia "Multiple patterning" cites ASML 2014 "Extending immersion lithography to 1x nm nodes": overlay capability ~0.6 nm for equal-density LELE exposures vs ~2.0 nm for dense lines vs cuts/vias (SADP/SAQP) as quoted in the article (not used as a candidate: secondary and I could not open the ASML source).
- Laser Focus World (Cymer) article already in Q1 (W1-013); fetch showed extra items not in Q1 index: ~30 nm DOF shift per 100 fm E95 for the worst hot spot; typical E95 target 300 fm with 10-20% variation; simulations used bandwidth +75/-25 fm and focus +/-15 nm. Not recorded as candidates (Q1 territory).
- IRDS 2018/2021 editions (other overlay tables); ITRS 2011 Litho (maybe at semiconductors.org/wp-content/uploads/2018/08/2011Litho.pdf), ITRS 2015 (tables for 2015-2029).
- Lam/Applied/KLA/Nova blogs on DRAM overlay (not searched in depth).

## End summary

Candidates: 42 (Q2R1-001 to Q2R1-042), none from a downloaded PDF (network blocked), all via WebFetch.

### EPE budget and statistics (priority 1 and 3)
- No open document gives a total EPE nm budget with a component split for DUV-multipatterned 7nm/5nm/14nm/28nm. Closest: rule of thumb EPE budget ~ 1/4 pitch, <=5 nm per layer at <=20 nm features (Q2R1-006, news, C); Mack-Adel worked example with sigma terms (Q2R1-004, simulation defaults, not measured); PDF Solutions 7nm study EPE 9 nm (2 block masks) to 13 nm (4 block masks) with 3 nm CDU and 6 nm mix-and-match overlay (Q2R1-007, C); ASML (Dillen 2023) overlay ~1/3 of EPE (Q2R1-018, news); stochastic share of EPE ~5% at 22nm, ~40% at 5nm, 50% at 3nm (Q2R1-020, EUV era).
- Components defined (SK hynix DRAM, Q2R1-015): global CD, local CD, local placement, overlay, etch bias, OPC. Budget combination (Mack): sigma_CD1^2 = 1/4 sum(CDU^2) + sigma_res^2 + sigma_LPPE^2; overlay enters at 1x against margin, CDU at 1/2x per edge (Q2R1-004). ITRS 2013 cut-mask overlay = 0.25 pitch - 0.5 gap-space MTT+3 sigma - 0.05 pitch (Q2R1-040).
- Sigma requirement: Mack k = 4.75 (1 ppm), 6 (1 ppb), 3-7 range (Q2R1-001); 0.1 ppb threshold (Q2R1-011); industry 7-8 sigma (Gabor, Q2R1-016; Sturtevant 7 sigma, Q2R1-019); ">6 sigma" local CD (Q2R1-017).
- Yield cliff: OPW falls 3.5 -> 2 -> 0.5 nm as sigma_OVL goes 0.8 -> 1.0 -> 1.2 nm (Q2R1-005); ASML 2018 slide: OPO 5.35/3.26/2.1 nm -> 61%/90%/98% good die in spec (Q2R1-013).
- Tails: non-Gaussian, heavier on small-CD side for EUV contacts (Naulleau, Q2R1-037); overlay itself skewed/kurtotic (Q2R1-002). No DUV-specific tail source.

### Overlay by node (priority 2)
- IRDS 2020 (3 sigma): 7nm 3.6, 5nm 3.0, 3nm 2.4 nm; DRAM 3.6/3.5/3.4 nm (2018/2020/2022) (Q2R1-033, -034). ITRS 2007 3 sigma of wafer overlay: 9.0 / 6.4 / 4.5 nm at DRAM hp 45/32/22 nm (Q2R1-038); rule overlay = 0.2 x half pitch.
- ASML roadmap 2014 (tool OPO): 20/16/14 <5 nm; 10nm <3.5; 7nm 2.5 (Q2R1-021); DRAM D2xM 6, D1xH 4 nm (Q2R1-024). 20nm logic 5 vs 6 nm: ~<1% vs ~4% die loss (Q2R1-025).
- Vs CTS (28nm 6.0, 16/14 4.0, 7nm 3.0): CTS is consistent with ASML roadmaps but 0.6 nm tighter than IRDS at 7nm, equal to IRDS at 5nm (Q2R1-041).

### Sensitivities (priority 4)
- ArFi DP at 22nm node: EL 10-12%, dose sensitivity 0.70-0.94 nm CD/% dose, DOF ~100-130 nm, MEEF 4.4-6.4, total CDU 3-6 nm 3 sigma (Q2R1-030..032). Total DOF scale ~53-100 nm at 1.35 NA (Q2R1-029); experimental <50 nm at 38 nm CD (Q2R1-028). XT:1900i focus 23 nm 3 sigma, CDU 1.1 nm (Q2R1-026, -027).

### Conflicts
1. 7nm overlay: IRDS 3.6 vs CTS 3.0 vs ASML roadmap 2.5 vs Mulkens "2-2.5 leading customers" (statistics and definitions differ: roadmap requirement 3 sigma vs OPO achieved).
2. 20nm yield slide: CTS reads <1% at 5 nm and ~4% at 6 nm; the ASML slide also shows a "3% die yield loss" label I could not reconcile.
3. DOF: Rayleigh with k2=0.745 gives ~79 nm but measured <50 nm at 38 nm CD.
4. Gaussian k=4.75-6 vs 7-8 sigma design margin.

### Biggest gaps
- No sourced CD vs focus coefficient (nm CD per nm defocus squared / Bossung curvature) and no focus-induced-CD term for N+2/N+3.
- No total EPE budget split for any DUV node; no 28nm EPE data; no overlay-to-EPE coefficient for LELE/SAQP/SALELE beyond ITRS cut formula and Mack's model.
- DRAM 1y/1z overlay: only IRDS 3.4-3.6 nm and ASML 1x 4 nm; SK hynix full paper blocked.
- Nothing SMIC- or CXMT-specific; no features-at-risk counts beyond 1e8 vias (20nm, PDF Solutions).
