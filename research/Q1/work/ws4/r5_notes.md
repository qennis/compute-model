# R5 interview targets: notes (2026-10-14)

Output: `r5_interview_targets.jsonl` (40 targets; priority 1 = 11, priority 2 = 17, priority 3 = 12). Builder: `r5_build.py`. Extra fields beyond the brief: `evidence` (what I actually opened) and `notes`. Every `claim_ids` entry was checked against `claims_ws1..4.jsonl`.

## Method
- Read the brief, the four verifier notes, the "Interview leads" sections of WS4 R1-R3, and the B5 question bank.
- Authors, affiliations and inventors came from three sources: the OpenAlex API (called from my own Chrome tab), Google Patents inventor fields (same-origin fetch, opened), and the verified claims files.
- Public contact routes came from pages I opened (eotechnical.com/contact, asml.com refurbished-systems page, MDPI paper page, neweastech.com, CNAS staff pages return 200) or, where marked "search result", from a DuckDuckGo result list only. No emails were guessed. No one was contacted. Only my own tab was used and it is closed.
- Question codes (S1-S8, B1-B16, C1-C6, D1-D11, E1-E8, F, G) refer to `B5_interview_questions.md`.

## What the search found

**There are no publicly named ex-ASML or ex-Cymer field service engineers.** Anyone who has serviced an NXT scanner and talks publicly is either a current employee or untraceable. I therefore wrote targets 01-06 as roles, with the recruitment route being second-degree networks. The best named proxies are:
- the Lin Nan profile (R5-07),
- the former EOTS engineers (R5-21), now inside ASML,
- the fab-side SPIE and journal authors (R5-08 to R5-14).

**New leads not in the WS1-WS4 notes**
- **R5-10: Joo, Lee, Jeon, Sensors 26(12):3650 (2026).**
  - Subject: condition-based maintenance for wafer-table edge roll-off in DUV immersion lithography, with a Samsung Institute of Technology co-author.
  - Why it matters: it is a fab-run focus-metrology method (class b) that detects wear before CD defects appear.
  - Limit: the page never names ASML or NXT.
  - It speaks to the wafer-table row, where no OEM recalibration fixes wear.
- **R5-07: Lin Nan (Beihang).**
  - Bio text seen in search snippets: ex-ASML R&D scientist and head of light-source technology R&D. The homepage itself is campus-network-only, so I could not open it. This is a lead, not a verified record.
- **R5-29: Cornell CNF PAS 5500/300C manager Garry Bordonaro.** A further university nanofab; the PDF was not machine-readable.
- **R5-24: Used-tool brokers.** SDI (fabsurplus.com) lists an NXT:1980Di "as is where is", with crating, refurbishment and delivery quoted on request. Moov and others list NXT:1950i and NXT:1980Di.
- **R5-22: Xinyidong's own product page** lists Nikon and Canon scanners and no ASML (zero mentions of "ASML" or "阿斯麦" on that page). This is consistent with WS3's "brand never named" and weakens any reading that Xinyidong services NXT. Its excimer-laser FAE posting (Cymer/Gigaphoton experience, 10 openings) remains the only job evidence of installed-source repair. I confirmed neweastech.com/service/info.html exists ("光刻机专业翻新服务"); I did not read it through.
- **R5-31 (CNAS).** I confirmed on the page that the six-month and one-year statements rest on "one semiconductor manufacturing expert" and that the piece names no one else. Autumn Dorsey is now listed at the Heritage Foundation. CNAS also published "MATCHing Policy to Strategy" (21 Apr 2026, Egan and Nie). I did not find expert attributions in it (the page text was mostly navigation).
- **R5-30, WS4 gap 6.** EOTS's own site states it was "acquired by ASML in July 2023". This is the same single source as before (EOTS), so it is still one source. ASML's 20-F subsidiary list remains unchecked.

**Negative results** (so no one repeats them)
- Intel and imec: title and affiliation searches on OpenAlex found no paper on scanner drift, stability or service for NXT. The one Intel hit was an unrelated planarization paper.
- Micron: only a 2013 scanner-matching paper (He, Serebriakov) and a 2025 LER paper (Watson, Temchenko with ASML). Dropped for low relevance.
- No Chinese third-party servicer of NXT immersion tools is identifiable beyond hiring postings. No named individual at Xinyidong, Dongwei or Tanyue was found.
- The B13 lead "Richard Gordon" (analyst quoted by The Register) and "Lucy Chen" (Isaiah Research) were not chased. Gordon was dropped, Chen folded into R5-39 without a route.

## Dropped from the WS4 lead list
- **Theo Kok (Neways).** Supplier-side electronics refurbishment; low value for drift questions.
- **Sergey Ranchin and Ivan Pokrovsky (Mikron, APRE).** Russia sanctions risk, and dry PAS-era tools are a poor proxy.
- **Monique Mols and Chris Miller (Tufts).** Low value, as WS4 R3 said.
- **Igor Lapko.** An engineer quoted by Trouw on Russian missile chips; no scanner relevance.

## Suggested order of approach

1. **Fix the claim that currently drives the "within a year" story.** Ask CNAS (R5-31) who the expert is, and ask CTS (R5-33) for the basis of the 97% to 90% availability assumption. These are cheap, public-institution contacts and they test the only two numeric "service fade" statements in the literature.
2. **Get a serviced baseline.** UCSB (R5-27) holds long-run SPC data under quarterly ASML PM. Moneck (R5-26) has an off-OEM comparison. These are dry i-line or KrF tools, so use them for method, not NXT rates.
3. **Find an NXT-experienced ex-ASML or ex-Cymer person** through roles 01-03, fab-side authors (R5-08 to R5-10) and the journalists (R5-34 Olcott, R5-35 Potkin) who may know them. Ask the D11 question first ("any immersion scanner that ran more than six months with no OEM support?"), then B7, B14, B1/B2 and C1-C4.
4. **Read before asking** the papers behind R5-08 (TSMC/ASML SPIE 7971), R5-09 (Samsung RHC2, SPIE 10147) and R5-20 (Nikon SPIE 7973). They are on the WS1 gap list for tolerance and interval pairs and may remove the need for some questions.

## Which question blocks fit whom
- **Light-source questions (B1, B2, D6, D7):** R5-02, R5-04, R5-07, R5-15 to R5-18, R5-22.
- **Stage, grid, lens, heating (B4 to B9, B14, B15):** R5-03, R5-08 to R5-11, R5-19, R5-20.
- **Hood and water (B12):** R5-08 (TSMC hood-cleaning patent inventors Jui-Chun Peng, Heng-Jen Lee) and the Zhejiang University immersion-contamination review authors (see below).
- **Licence, lockout, software (C1 to C6):** R5-25 (ASML refurb contacts), R5-26, R5-27.
- **Chinese service supply (Part E):** R5-01, R5-06, R5-12, R5-13, R5-22, R5-23.
- **Past cases and numbers (D11, D2, D3):** R5-31, R5-33, R5-34, R5-39.

Chinese-academic authors in verified claims that I did not give separate targets (priority 3, group them if wanted): Song Peiyu, Wang Weibo, Wu Biwei, Zou Limin (Harbin Institute of Technology, alignment error correction, W1-140); Fu Jingyuan, Su Rui, Ruan Xiaodong, Fu Xin (Zhejiang University, immersion contamination review, W1-106/107); Jiang Rui et al. (IME-CAS and Beijing RSLaser, excimer laser review, W1-014/015); inventors Yu Yang, Zhang Xinlei, Yuan Wei, Shi Chao, Chen Peng (Shanghai IC Equipment Material Industry Innovation Center, grid calibration, CN119805868B, W1-150). Routes are the corresponding-author lines on the papers; I did not extract any email.

## Cautions
- **Chinese fabs, firms and academics (R5-06, R5-07, R5-12, R5-13, R5-14, R5-22, R5-23).** Contact may raise compliance questions and personal-risk questions for the interviewee. Use intermediaries, and consider legal review before any approach to a firm that services or modifies controlled tools.
- **Serving ASML, Cymer, Zeiss staff (R5-15 to R5-19, R5-25).** They are under NDAs and export-control duties. B5's opening preamble applies in full: no documents, constants or software.
- **Affiliations are as of publication.** Authors may have moved. Only the CNAS, FT, Reuters, TechInsights, DGA, CTS and AEI entries have current affiliations from pages I opened or saw in results. For SPIE authors I did not open the papers; authorship comes from OpenAlex.
- **Evidence flags.** Records marked `search result` or `snippet only` in `evidence` rest on a search results list, not an opened page (Lin Nan, AEI, Reuters, Bits&Chips, TechInsights, DGA, Cornell). Treat those as leads to confirm.
- **Proxy quality.** The nanofab and Russia cases run dry i-line or KrF steppers. They inform method, serviced-versus-unserviced contrast and parts supply, not NXT drift rates.
