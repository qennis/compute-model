# R1 notes (stock and inflow by vintage)
Chrome tab: 174387261 (own). Date: 2026-10-15.

## Search / open log
1. Epoch ai-chip-sales dataset (CSV timelines_by_chip, in-page fetch) - HIT. Huawei rows: 910B 2024 400k / 2025 200k; 910C 2024 50k, 2025 600k, 2026H1 428k (Q1 256,783; Q2 171,188); 950PR Q2 2026 138k (new vs B9b); Siyuan 590. No Q3 2026 Huawei rows; no 910B 2026 rows. Rows for 2026 910C generated 10-01-2026, 950PR 10-08-2026 (after the 27 Aug export). R1-001..008.
2. Epoch methodology page - HIT (Huawei = synthesis of analysts; Cambricon anchored on annual report). Changelog (last entry 2026-09-30) does not mention the H1 2026 Huawei update.
3. 950PR row source = Google Doc docs.google.com/document/d/1nPlAAB0H... -> Access Denied (not requested). DEAD END.
4. Cambricon 2025 annual report (cninfo 2026-03-13/1225007336.PDF) opened with pdf.js - HIT, grade A (R1-009..011).
5. Cambricon H1 2026 interim: press only (eastmoney/Securities Daily); interim PDF not located. wallstreetcn page paywalled/empty. xueqiu PDF link navigated away (blocked). LEAD.
6. Hygon 2025 annual report (cninfo 2026-04-08/1225083088.PDF) - opened, no DCU units/revenue split (R1-013).

## Resumed run (2026-10-15, second session). Own Chrome tab 174387261.
7. Biren prospectus (hkexnews 2025122200020_c.pdf, 403 pp, pdf.js) - HIT but no units: revenue RMB 62.0M/336.8M/58.9M (2023/2024/H1 2025), top-5 customers 90-98% (R1-016). Full-text load took ~4 min; poll window.__pages.
8. Nvidia FY2022 10-K (EDGAR nvda-20220130.htm) - HIT: China incl HK revenue 7,111 / 3,886 / 2,731 ($M, FY22/21/20), total revenue only, no DC split (R1-017).
9. IDC 2025 China accelerator cards via Reuters (the-decoder, guancha opened): 4.0M total; Nvidia 2.2M; domestic 1.65M; Huawei 812k; T-Head 265k; AMD ~160k; Kunlunxin 116k; Cambricon 116k (R1-018..020). IDC primary report not opened; IDC primary press release for H1 2025 is R2-021.
10. Hygon H1 2026 summary (cninfo 2026-08-14/1225472513.PDF): revenue 9.10bn, no DCU split (R1-021).
11. Enflame prospectus via 36kr (36kr.com/p/3854221447107585): units 21,173/21,789/64,890 (2023/24/25) (R1-022). Primary sse prospectus not located: LEAD.
12. Bloomberg 2025-09-29 via Gulf News (opened): 910C 600k in 2026 'roughly double' 2025; 1.6M dies 2026 vs up to 1M 2025; 200k+100k offered 2025 (R1-023..025).
13. FT Aug 2023 via DCD (opened): ~100k A800 for 2023 delivery, $1bn 2023 / $4bn 2024 (R1-026).
14. Epoch AI chip owners explorer CSVs (fetched in Chrome): cumulative Nvidia China, Huawei, Cambricon, AMD, smuggled to end-2025 (R1-027..030). Extract at work/r1/epoch_owners_extract.txt.
15. TrendForce 2025-06-05 (opened) citing Bloomberg/WSJ: Lutnick 200k 'advanced chips'; WSJ Huawei >800k 910B+910C 2025 (R1-031, 032). NOTE: B9b/leads attribute the 200,000 figure to Kessler; the page I opened attributes it to Lutnick. Kessler's 14 Jul 2026 House written statement (docs.house.gov, opened, 3 pp) has no Ascend figure.

### Dead ends / blocked
- Cambricon H1 2026 interim PDF: not located. cninfo hisAnnouncement query endpoint returned 0 results (fetched from cninfo tab); Bing in my tab returned empty result pages; sina bulletin links stripped by the tool. LEAD: eastmoney 202608083835581550 (R1-012, grade C).
- Baidu search hit a slider CAPTCHA at 2026-10-15 (query on Enflame); stopped, not solved. Used WebSearch afterwards.
- Kunlunxin: only a confidential HKEX filing (2026-01-01) per press; no public prospectus. Snippet-only lead: '2024 shipments ~69,000' (Baidu result summary, unopened). 
- Kessler 2026 testimony (docs.house.gov HHRG-119-FA00-Wstate-KesslerJ-20260714.pdf): no Huawei production figure.

### Unopened leads (URLs)
- IDC 2025 annual China cloud AI accelerator report (April 2026) via xueqiu/sina/CIO relays (Baidu results 2026-10-15): not opened.
- Moore Threads annual report cninfo 2026-04-27/1225197717.PDF opened earlier for revenue; unit check not done. wallstreetcn.com/articles/3766372 (MTT 2025 revenue +243%).
- SemiAnalysis 'The Chinese AI Infrastructure Boom' https://newsletter.semianalysis.com/p/the-chinese-ai-infrastructure-boom (open in another researcher's tab).
- WSJ 2025 Huawei 800k original (paywalled); digitaltoday TrendForce 'domestic share nears 80%' https://www.digitaltoday.co.kr/en/view/75032/ (forward-looking).
- T-Head/Alibaba: ifeng tech.ifeng.com/c/8qJNQBFvfN2, yicai 103029621 (WebSearch results, unopened).

## End-of-run summary (resumed run)
Candidates: 43 (R1-001..043). Draft: draft_vintage_stock.csv (51 rows).
FOUND: Epoch owners cumulative (Nvidia 1.805M Q3-25, Huawei 1.25M end-25, Cambricon 135k, smuggled 466k end-25); IDC 2025 ~4.0M cards (Huawei 812k, T-Head 265k, domestic 1.65M), H1-26 2.008M; Cambricon filing 117,436 sold / 857k inventory; Enflame 64,890; MetaX filing 38.6k; die bank 2.9M TSMC dies, 13M HBM stacks; MIIT 788 EFLOPS top-down check (R1-041).
CONFLICTS: IDC 2025 4.0M vs bottom-up flow ~2.1M (Nvidia 2.2M vs Epoch 0.53M); Huawei 2025 800k (Epoch/IDC/WSJ) vs ~300k (Bloomberg) vs 200k (Lutnick; B9b attributes to Kessler); MetaX 66k (IDC-implied) vs 38.6k (filing).
NOT FOUND: pre-2022 Nvidia China unit data; Huawei 2022-23 volumes; Moore Threads and Biren units; T-Head, Kunlunxin, Hygon filings; Cambricon H1-26 interim PDF; primary IDC report; 2026 smuggling estimate; annual series for rented compute.
UNOPENED LEAD: digitaltoday/TrendForce "domestic share nears 80%" page (tab body was null on load; forward-looking, low priority).
Chrome tab 174387261 closed at end of run.
