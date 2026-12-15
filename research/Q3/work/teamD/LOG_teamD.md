# Team D log (verifier), Q3

## Round 1 (2026-10-15)
- Read Q3_PROMPT, BRIEF, VERIFY, ASSIGN, r1-r3 notes, THREAD, B15, params rows. Posted a start note to shared/D_posts.md.
- Verified 66 candidates (D1-001..031, D2-001..017, D3-001..019), each re-opened in my own Chrome tab (pdf.js for SMIC releases and annual report, CXMT draft prospectus, Hua Hong prospectus; page text otherwise; TrendForce pages fetched same-origin). 44 accepted, 22 corrected, 1 rejected (D3-018 duplicate of D1-026), plus verifier claim VD-001 (SMIC 2019 AR: 14/12nm platforms). Claim ids Q3-D-001..066.
- Main corrections: revenue share read as wafer share; OEM upgrade paths read as part interchangeability (D2-001/003/015); contract deeming windows read as install times (D3-010); Tiger Brokers' translated call summary has errors ('$30 billion'); D1-028 and D3-008 cut to C; '漲至300%以上' means to over 3x.
- Blocked or unavailable: SEC EDGAR rate limit (researchers); asml.com press-release redirects; XT:1460K NA digits render as counters.
- Wrote GAPS_r1.md (R1-R3 assignments) and the round-1 checkpoint post; three questions to Team I in THREAD.

## Round 2 (2026-10-15)
- Verified 30 candidates (D1-101..117, D2-101..106, D3-101..107) in a new own tab: 21 accepted, 9 corrected, 0 rejected. Claim ids Q3-D-067..096.
- Opened: SMIC 2019-21 releases (4Q19, 3Q20, 4Q20, 2Q21, 3Q21, 4Q21); CXMT final prospectus (cninfo 1225435990, 410 pp), 1H26 report (1225529543, 192 pp), 2026-09-29 announcement (1225586345); TrendForce 20240930; TweakTown M10F; SK hynix 3Q25 release; The Register; UMC 3Q21 release (financialcontent mirror); GF 4Q21 release and GFS 20-F FY2021 (found via EDGAR full-text search; no rate limit this time); fool.com UMC 2Q21 and Micron FQ3'25 transcripts; Zhihu/钛媒体 YMTC speech; NBD and DRAMeXchange (white list); chinanews (Xin Guobin interview); BSE Zhuohai inquiry reply (pp.143, 233-236, 341); RFA; Sina research (第一创业 morning note); laoyaoba mirror of 集微 834686 (ijiwei.com would not load: navigation reverted); TI 8-K 2010-10-25, Richmond BizSense, TI Lehi blog; Reuters via WHBL; 10jqka; Renesas UPDATE 4.
- Key corrections: SMIC IS on the 2022 white list per DRAMeXchange (with ASML Shanghai and Applied Materials China); quote fixes (chinanews '复工率91%'; SMIC 'not less than 45,000'); UMC 'optimizing ... product mix' attaches to margin not output; analogue grades capped at C (GF, TI Lehi, Renesas); Rongxin reuse in place raised to B with Team I's permit.
- Team I claims used for qualification lags cited by verdict, not re-verified: Q3-I-017, 049, 052, 056, 059, 063, 065, 079, 092, 095.
- Wrote final shared/D_posts.md, THREAD flag and answer; deliverables research/Q3/reallocation.csv (script work/scripts/VD_realloc_csv.py) and reallocation.md; interview_items.md.
- Decisions: changed only rows with a sourced basis (mix lag/ramp; HBM mix lag/ramp proposal; tools.lag_q.etch high 4 -> 8; idle.etch.share high 0.25 -> 0.15 per Team I). All reach, ceiling, derate, parts yield, rest_floor and intensity kept as model values, marked unsourced. Flagged for the modeller: parts/consumables donors are drawn from (1 - s), which includes the AI fabs' own non-AI pool ('near'), while mix uses near and tools use far only.
- Chrome tabs 174387254 (r1), 174387458 and 174387484 (r2) closed.
