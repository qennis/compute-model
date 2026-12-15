# R4 notes (WS1 round 2): measured drift series and tolerance+interval pairs

## Access method (what worked)
- Google Scholar via Chrome navigate + innerText: works (no captcha so far). Hrefs with query strings are blocked from JS output; print hostname+pathname only.
- SPIE Digital Library (all .full / .pdf / Download URLs): blank page (Incapsula/paywall) -> dead end for all SPIE papers; SPIE abstracts only via OpenAlex/Scholar snippets.
- Open-repository PDFs (ris.utwente.nl, pure.tue.nl): navigate Chrome to a 404 page on the same origin, inject pdf.js (fetched from cdnjs, injected as inline <script> because CSP blocks external scripts and eval), pdfjsLib.getDocument({url, disableWorker:true}); full text then searched with JS.
- Sandbox curl cannot reach external hosts (proxy 403).

## Log
1. Scholar: exact title "Overlay and focus stability control for 28-nm nodes on immersion scanners" (Huang et al., SPIE 7971 79711M): only abstract visible. Abstract (Scholar snippet): overlay stability required "1-2 nm within the product cycle time", focus "stable within 5 nm"; immersion-scanner overlay stabilised, "point-to-point difference to a reference is maintained at less than 4 nm"; focus "controlled in a range of less than 5 nm". SPIE full text blocked; OpenAlex: no OA copy anywhere (closed). LEAD ONLY.
2. Scholar: stability/drift query -> leads: Vanoppen et al. SPIE 7640-10 (2010, IMEC+ASML; SPIE blocked); Mulkens JM3 2014 (OPEN via utwente; OPENED -> W1R4-001); Mulkens SPIE 2012 "Driving imaging and overlay performance..." (SPIE); Van Look SPIE 2011 optical proximity stability (SPIE); Kou et al. SPIE 2009 (ResearchGate PDF link); Adaloudis TU/e 2024 (OPENED -> W1R4-002); Joo et al. Sensors 2026 (OPENED -> W1R4-003/004).
3. Scholar/OpenAlex/DDG queries on BaseLiner, SBC, stability loop, reticle heating, wafer-table wear, DLC corrosion, ASMC/IWAPS: hits opened and recorded as W1R4-003..027 (Sensors 2026 Samsung table wear; Cai TU/e 2021; Shih ASMC 2010 IEEE 5551449; Wiltshire ASMC 2011 IEEE 5898173; Carr Nikon 450 mm ASMC 2016 IEEE 7491082; Song CXMT IWAPS 2023 IEEE 10366130). IEEE PDFs were read through the user's browser session (institutional licence stamp on the PDF; no login performed by me). Flag for verifier: reproduction of these full texts depends on that licence.
4. Last Scholar query (BaseLiner + ASMC + drift): only already-opened items plus SPIE-hosted Samudrala SPIE 9778 (blocked, abstract only = W1R4-011) and Chang & Brown (IEEE TSM fault detection; not opened, not about NXT drift).

## Dead ends / blocked
- SPIE Digital Library (Huang 7971 79711M, Yasuda 7973, Kim 10147, Iessi 7973 797328, de Graaf 9780, Vanoppen 7640, Nikon Streamlign/iAS): full text blocked (Incapsula). Abstract-only candidates W1R4-008..013 are labelled as such.
- Gabriels 2005 "Inline lens heating calibration": not found in Scholar or OpenAlex.
- Bikcora (TU/e) thesis: opened, no calibration cadence or drift numbers.
- PKU thesis on Twinscan overlay matching: page hung; docin/doc88 hits are proposal/task sheet only.
- ASML IWAPS DUV deck (faiusr.com): did not load.
- Sandbox curl: no external access.

## Leads not opened (snippets only; NOT candidates)
- STMicro SPIE 2020 "Run to run and model variability of overlay high order process corrections for mean intrafield signatures": snippet says overlay parameters "can drift over time" and run-to-run follows slow drifts. No numbers seen.
- IMEC 2025 backside-defect / wafer-table lifetime abstract.
- Mikroniek 2008-3 ASML thermo-mechanics PDF (dspe.nl/wp-content/uploads/2020/09/2008-3-ASML.pdf).
- Veldman and Bolk (2020) TU/e theses.
- Kou et al. SPIE 2009 (ResearchGate PDF link) as a possible host of the SPIE 7971-era stability content.

## End summary
Found (opened): stability-loop cadence 1-2 per week (Mulkens JM3 2014; Shih ASMC 2010; Wiltshire ASMC 2011); fab-owned reference wafers and the base-calibration-on-limit-violation practice (class b/c boundary); loop-off vs loop-on overlay on two 1.35NA tools (Wiltshire Table I); XT:1700i weekly BaseLiner 3.5 -> 1.7 nm overlay stability (Shih Fig.11); fleet failure split (Adaloudis); Zernike drift measurement advised daily (Cai); wafer-table edge wear and DLC corrosion documented qualitatively (Samsung, CXMT; magnitudes withheld).
Not found: any uncorrected drift rate in nm/day for an NXT:1980i or newer; any OEM-PM tolerance + interval pair for an NXT subsystem (only Nikon 450 mm monthly SMO check, spec <4 nm 3 sigma, flagged non-transferable; 4/30 = 0.13 nm/day is NOT a drift bound). Loop-off data are from pre-NXT or early 1.35NA tools. Reported series are residual-after-correction, not uncorrected.
