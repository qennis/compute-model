# B9b. China's non-fab AI compute, by component

Research date 2026-10-13. Follows `sourcing/B9.md` (growth of total compute) and the non-fab rows of `SOURCING_LEADS.md` (lines 114-165, 544-588); those are cited as "leads" and not repeated in full.

Conventions. Compute in H100-equivalents (H100e, Epoch's 8-bit metric: H20 = 0.15, H200 = 1.0, B200/B300 = 2.53, Ascend 910C = 0.76, MI308X = 0.33; from Epoch's `chip_types.csv`, downloaded today). "My arithmetic" marks steps that are mine. "Opened" = fetched and read today (filings as raw text; web pages through the fetch tool's extraction). "Snippet" = search summary only. "Recall" = from my own memory of 2025 reporting, not opened today. The session's web-search budget ran out part-way through; what that left unchecked is listed in section 8.

Denominator. Component sizes are given as a multiple of domestic fab-made output per quarter at 2027Q1, the same unit as `conv.import_share`. I take domestic output as 0.30M H100e a quarter (0.26-0.35): 1.05M in 2026 (B9) is 0.26 a quarter, and the model's 2027Q1 run rate in the leads is 0.35. So 1.2M H100e a year. A multiple of 1.0 is therefore about 1.2M H100e a year, and a component's share of China's total additions is multiple / (1 + sum of multiples).

## 1. Licensed imports

### 1.1 Nvidia revenue from China (primary, grade A)

Source: Nvidia 10-Q and 10-K filings on EDGAR, all 15 filings from the quarter ended April 2023 to July 2026, downloaded and read today (index: https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK=1045810&type=10-Q; documents `nvda-YYYYMMDD.htm` under https://www.sec.gov/Archives/edgar/data/1045810/). Fourth quarters are my arithmetic (year minus nine months).

"China (including Hong Kong)" revenue, $ million, by fiscal quarter end:

| quarter ended | billing-location basis | headquarters basis (recast) | event |
|---|---|---|---|
| Apr 2023 | 1,590 | | A800/H800 on sale (after the Oct 2022 rule) |
| Jul 2023 | 2,740 | | |
| Oct 2023 | 4,030 | | Oct 2023 rule bans A800/H800 |
| Jan 2024 | 1,946 | | H20 launched |
| Apr 2024 | 2,491 | | |
| Jul 2024 | 3,667 | | |
| Oct 2024 | 5,416 | 8,142 | |
| Jan 2025 | 5,534 | 7,818 | |
| Apr 2025 | 5,522 | 9,659 | H20 licence requirement, 9 April 2025 |
| Jul 2025 | 2,769 | 3,985 | no H20 sales to China |
| Oct 2025 | | 2,973 | about $50M H20 under the August licences |
| Jan 2026 | | 3,060 | about $60M H20 in total for the year |
| Apr 2026 | | 4,550 | H200 licences from Feb 2026; no H200 revenue |
| Jul 2026 | | 7,880 | H200 under 1% of Data Center revenue |

Fiscal years: 5,785 (FY2023), 10,306 (FY2024), 17,108 (FY2025) on the billing basis; 12,330 (FY2024), 25,048 (FY2025), 19,677 (FY2026) on the headquarters basis.

Two warnings on this series:
- **The basis changed in the October 2025 quarter** from customer billing location to location of the direct customer's headquarters ("The end customer and shipping location may be different"). The two columns are not one series. The headquarters basis is about 40-75% higher for the same quarters.
- **The headquarters series is not compute delivered to China.** It rose from $3.06bn to $7.88bn between January and July 2026 while the same 10-Q says "Shipments of Data Center Hopper products to China during the second quarter of fiscal year 2027 were less than 1% of Data Center revenue" (under $0.89bn on Data Center revenue of $89.0bn, leads). The filing does not say what the other $7bn is (gaming, workstation and networking products, and sales to China-headquartered system builders that ship elsewhere, are all possible). I could not decompose it. It is the main reason the high end for licensed imports stays wide.

Other primary statements (same filings, quoted from the text):
- October 2023 10-Q: sales to China and other affected destinations "have consistently contributed approximately 20-25% of Data Center revenue over the past few quarters".
- April 2025 10-Q (leads): H20 sales of $4.6bn in the quarter before the licence requirement; $4.5bn charge "associated with H20 for excess inventory and purchase obligations".
- July 2025 10-Q: "we have not generated any revenue or shipped any H20 products under those licenses"; about $650M of H20 sold "to an unrestricted customer outside of China"; "USG officials have expressed an expectation that the USG will receive 15% of the revenue generated from licensed H20 sales, but to date, the USG has not published a regulation".
- October 2025 10-Q: "approximately $50 million in H20 revenue under those licenses"; China's antitrust regulator's preliminary finding against Nvidia dated 15 September 2025.
- FY2026 10-K: "approximately $60 million in H20 revenue under those licenses"; "As of the end of fiscal year 2026, we were effectively foreclosed from competing in China's data center computing/compute market".
- April 2026 10-Q: "Beginning in February 2026, the U.S. government ... granted licenses that allow us to ship small amounts of H200 products to specific China-based customers. To date, we have not generated any revenue under the H200 licensing program, and do not yet know whether any imports will be allowed into China." H200s must be inspected in the United States first and so bear a 25% tariff.
- July 2026 10-Q: "such sales were restricted by the PRC government, and we have been unable to sell all the products for which we have licenses"; "$0.4 billion charge associated with H200"; "we have made a fraction of the allowed shipments"; "We have been unable to pass along any of the tariff to our customers".

### 1.2 AMD (primary, grade A)

AMD 10-K and 10-Q filings, FY2024 to the quarter ended 27 June 2026, downloaded and read today (https://www.sec.gov/Archives/edgar/data/2488/):
- China (including Hong Kong) revenue, all products: $5,207M (2022), $3,417M (2023), $6,231M (2024), $7,751M (2025). Mostly CPUs and client products; not an AI-compute series.
- MI308: about $800M of inventory charges in Q2 2025 after the April 2025 licence requirement; licences granted; "We did not record MI308 China-based customer revenue during the three months ended September 27, 2025"; "we began shipping products at the end of fiscal 2025"; net charge for 2025 about $440M (so about $360M was released when sales resumed, my arithmetic).
- "In February 2026, the U.S. government granted us some export licenses authorizing us to ship our AMD Instinct MI325 products to certain China-based customers. We do not yet know whether any imports of MI325 products will be allowed into China." (March 2026 10-Q.)
- 15% share on MI308: "expressed an expectation", no regulation published.
- No MI308 or MI325 China revenue figure is disclosed. ChinaTalk (opened) counts 32,500 MI308X "to date" at April 2026 = 21,500 H100e. Grade C.

### 1.3 Units and compute (grade B)

Epoch AI chip-sales dataset, https://epoch.ai/data/ai-chip-sales (zip downloaded today; estimates generated 27 Aug 2026), China-market Nvidia chips by calendar quarter, summed by me:

| | A800 + H800 | H20 units | H20 H100e |
|---|---|---|---|
| 2022Q4 | 28k units | | |
| 2023 (four quarters) | 209k units, 145k H100e | | |
| 2024Q1-Q4 | | 139k, 223k, 272k, 324k | 21k, 33k, 41k, 49k |
| 2025Q1-Q4 | | 362k, 153k, 17k, 0 | 54k, 23k, 3k, 0 |

- H20 total 1.49M units, 223k H100e, about $18bn at Epoch's $12k (ChinaTalk, opened: 1,495,352 units = 223,658 H100e; Epoch smuggling paper, opened: "almost $18 billion of H20 chips, around 220,000 H100e". These three are one underlying estimate, not three).
- Licensed imports in H100e a year: 0.145M (2023), 0.143M (2024), 0.080M (2025, all before July), then about 0.02-0.10M (2026: section 1.5).
- Against domestic output (Epoch's Huawei plus Cambricon rows, summed by me: 0.19M in 2024, 0.56M in 2025; all vendors about 1.05M in 2026, B9): licensed was about 0.77x domestic in 2024, 0.14x in 2025 and 0.02-0.10x in 2026. My arithmetic.
- H100e understates the H20: it has 15% of an H100's arithmetic but high memory bandwidth (ChinaTalk). In dollars, 2024 H20 sales (about $11.6bn at $12k) exceeded Huawei's Ascend sales (about $7bn at Epoch's prices).

### 1.4 Licensing decisions and China's responses, dated

| date | decision | source and grade |
|---|---|---|
| 7 Oct 2022 | First advanced-chip rule: A100, H100 need a licence. Nvidia sells A800/H800 instead | Nvidia 10-K (A); day from recall |
| 17 Oct 2023 | Rule tightened: A800, H800, L40S covered; licence also needed for firms headquartered in D:5 countries, wherever located | Nvidia 10-K FY2024-26 (A); day from recall |
| Early 2024 | H20 on sale | Epoch dataset (B) |
| 15 Jan 2025 | "AI Diffusion" interim final rule published; would have capped chips by country and licensed H200, GB200, GB300 worldwide | Nvidia 10-Q (A) |
| 9 Apr 2025 | Licence required for H20 (and MI308) to China, D:5 and firms headquartered there | Nvidia 10-K: "On April 9, 2025" (A); AMD 10-Q (A) |
| May 2025 | Rescission of the diffusion rule announced; replacement "remain[s] uncertain" | Nvidia 10-Q (A) |
| 12 May / 9-10 Jun 2025 | Geneva tariff truce; London framework (rare-earth magnets for easing of some US export controls) | SCMP, Bloomberg (snippets) (C) |
| 14-15 Jul 2025 | Administration says H20 licences will be granted. Lutnick, 15 Jul: "We put that in the trade deal with the magnets". Bessent had told lawmakers in June there was "no quid pro quo" | SCMP, Reuters via TheFly (snippets, two outlets agree) (B) |
| Late Jul 2025 | Nvidia orders 300,000 more H20 from TSMC, on top of 600,000-700,000 in stock | Reuters via Evertiq, Khaleej Times (snippets) (B) |
| 31 Jul 2025 | Cyberspace Administration of China (CAC) summons Nvidia over alleged H20 "backdoor" risks | recall (C) |
| 8 Aug 2025 | Commerce starts issuing H20 licences; 15% revenue share for the US government agreed (H20, MI308) | FT via DCD (snippet); Nvidia and AMD filings confirm licences and the "expectation" (A for those) |
| Aug 2025 | Beijing guidance against buying H20; a directive for state-owned data centres to source over 50% of chips domestically. Nvidia tells Amkor, Samsung, Foxconn to stop H20 work | DCD, The Information via Outlook Business (snippets) (C) |
| 15 Sep 2025 | China's antitrust regulator: preliminary finding that Nvidia broke the anti-monopoly law | Nvidia 10-Q (A) |
| 17 Sep 2025 | CAC tells ByteDance, Alibaba and others to end testing and orders of the RTX Pro 6000D; "stronger than the earlier guidance ... focused on the H20" | FT via Reuters, DCD, The Standard (snippets, several outlets) (B) |
| Oct 2025 | Chinese customs steps up checks on Nvidia chips at ports | FT; recall, not opened (C) |
| 30 Oct 2025 | Trump-Xi meeting, Busan: Trump says Blackwell sales were not discussed | Bloomberg Government headline (snippet) (C) |
| 8 Dec 2025 | Trump permits H200 sales to "approved customers" with 25% to the US government | CNAS, 16 Jan 2026 (opened); Nvidia 10-K (A for the fact) |
| 13-15 Jan 2026 | BIS rule: H200 and MI325X to case-by-case review; total shipments capped at 50% of US purchases of each chip (CNAS: up to about 850,000 H200, nearly 900,000 with MI325X). 14 Jan: 25% import tariff | CNAS (opened) (B) |
| Jan 2026 | "Chinese customs authorities reportedly told agents H200s are not permitted to enter China"; firms told not to buy "unless necessary". About two weeks later Beijing conditionally clears ByteDance, Alibaba, Tencent for over 400,000 | CNAS (opened); TNW 19 Aug 2026 (opened); Reuters (leads) (B) |
| Jan 2026 | Chinese orders reported at about 2 million H200 against Nvidia stock of about 700,000 | Reuters via Malay Mail (snippet) (C) |
| Feb 2026 | US licences for "small amounts" of H200 (Nvidia) and MI325 (AMD) | filings (A) |
| Mar 2026 | Per-customer cap of 75,000 reported (Bloomberg); Reuters: Beijing approval obtained | TNW (opened); Yahoo (snippet) (C) |
| 14-15 May 2026 | Trump-Xi summit, Beijing. USTR Greer: chips "not a central focus". About ten Chinese firms licensed for H200; none shipped | Il Sole, heygotrade, Reuters (snippets); TNW (opened) (B) |
| 31 May 2026 | BIS guidance: licence needed for firms headquartered in D:5 "even if ... located outside"; installed systems may keep running "until further notice" | leads (A there) |
| 14 Jul 2026 | Under Secretary Kessler to House Foreign Affairs: "very few" H200 had reached China or Hong Kong | TNW (opened) (B) |
| Aug 2026 | ByteDance and Tencent each receive about 10,000 H200; Beijing tells firms to keep most outside the mainland (Hong Kong); a few more firms expected to get similar volumes, under the state planner (NDRC) | FT via TNW (opened), Engadget, TaiwanPlus (snippets) (B) |

### 1.5 Size at start of 2027

- Delivered in 2026 to mid-August: about 20,000 H200 (FT via TNW) = 0.02M H100e; consistent with the 10-Q ceiling of under $0.89bn, about 36,000 chips at $25k (my arithmetic). MI308 adds about 0.02M (ChinaTalk).
- If "a few other" firms get 10,000 each by year-end, 2026 is about 40,000-100,000 H200. Annualised rate entering 2027: 0.08M H100e a year (0.01-0.9). The high end is the January 2026 cap (850,000 H200 at 1.0 H100e, or 890,000 H100e in The Substrate's count) filled within a year.
- As a multiple of domestic output: **0.01 | 0.07 | 0.75**. Grade B for the low and central (filings plus FT), C for the high (a ceiling, not a flow).
- Chips kept in Hong Kong are counted here: Chinese firms own and run them.

### 1.6 Growth 2027-2030

No source gives a path. A growth rate is the wrong form: every move since 2022 has been a step (section 6). Proposed `nonfab.licensed.growth_q` −0.10 | 0 | +0.15, grade C, my judgement: low is Beijing's domestic-sourcing policy squeezing out the remainder (Goldman's domestic shipments of 4.8M units in 2027, B9); high is the cap filling over about two years (0.08M to 0.9M a year in eight quarters is 0.30 a quarter; over sixteen it is 0.15).

## 2. Smuggled chips

Estimates (all secondary):

| year | estimate, H100e | source |
|---|---|---|
| 2024 | 159k (64k-419k); 169k chips (66k-440k) | Epoch AI (Juniewicz), "Diversion and resale", 29 Apr 2026, https://epoch.ai/blog/chip-smuggling (opened) |
| 2024 | about 140k chips, range 10k to several hundred thousand; 1-40% of China's training compute | CNAS (Grunewald, Fist), 11 Jun 2025 (leads; opened then) |
| 2025 | 480k (189k-1,289k); 280k chips (110k-751k) | Epoch (opened) |
| 2025 | 312k (176k-565k) | ChinaTalk (Zakaria), 7 Apr 2026 (opened); uses CNAS for 2024, own simulation for 2025 |
| to end-2025 | 660k (290k-1.6M), "roughly a third of China's total compute" | Epoch (opened) |
| 2026 | none published | |

Epoch's method: two estimates averaged. Documented diversion cases scaled up for undetected cases (median detection 25%, 10-80%) give 530k; a count of grey-market vendors gives 700k. Documented allegations alone are almost 300k H100e.

Cases and actions (from the leads unless marked):
- Supermicro co-founder and two others charged, SDNY, unsealed 19 Mar 2026: about $2.5bn of servers over 2024-25, about $0.5bn in three weeks of April-May 2025; pushed toward B200 from late 2024 (UPI, Al Jazeera, Business Standard; snippets today). Epoch converts to about 141k H100e.
- Hao Global ("Operation Gatekeeper"), DOJ, Dec 2025: at least $160M of H100/H200, Oct 2024 to May 2025; over $50M seized.
- Lui indictment, 29 Sep-1 Oct 2026: over $300M of servers via Malaysia and Singapore, Oct 2023 to Aug 2026.
- Singapore (Aperia, $390M alleged); Taiwan (nine charged over 74-100 B300 servers, Aug 2026); 72 servers detained at Kuala Lumpur airport (Jun 2026).
- Nvidia's approved Asian buyer list "more than halved" (FT via Reuters, Jul 2026).
- Bloomberg, 3 Oct 2026: a state-linked Chinese lessor financed over 700 servers, 32 of them B300 systems, in the past year. Blackwell was still arriving.
- Cases brought total about $3.35bn, about 20% of Epoch's cumulative $16.5bn (leads).

Effect of enforcement, the one measured case: Epoch (Juniewicz), "Trade data consistent with $3B of chips smuggled to China via Malaysia", 17 Sep 2026, https://epoch.ai/data-insights/malaysia-china-chip-smuggling (opened today). China's recorded imports of Malaysian-origin servers averaged $42M a month (Jan 2022-Mar 2024), $250M (Apr 2024-Jun 2025), $126M (Jul-Aug 2025), $50M (Sep 2025-Jun 2026). Malaysia's Directive No. 1/2025 (July 2025) required "a 30-day advance notice and a permit" for export, transshipment and transit of US-origin AI chips; the flow "collapsed within weeks". The window is about 150k H100e (50k-180k), "roughly a quarter of the median" total. A Singapore-origin surge had already collapsed after Singapore's own enforcement. The page does not say where the flow went next.

Size at start of 2027: no 2026 estimate exists. For: Blackwell is 2.5 H100e a chip, so a constant chip count is more compute; the H20 ban of April 2025 raised demand; schemes ran into August 2026. Against: the Malaysia route (a quarter of the total) fell 80%; the largest known pipeline (Supermicro) was broken in March 2026; Nvidia cut its buyer list; Beijing's own customs checks and domestic-sourcing rules. I take 0.40M H100e a year (0.15-1.0): the 2025 median of the two estimates (0.31M, 0.48M) carried forward, the low end being Epoch's 2024 level, the high end below Epoch's 2025 upper bound. As a multiple of domestic output: **0.12 | 0.33 | 0.85**. Grade C (grade B for 2025; the 2026 level is my assumption).

Growth 2027-2030: `nonfab.smuggled.growth_q` −0.08 | 0 | +0.08, grade C, my reasoning. High: a constant number of chips gains 0.04-0.085 a quarter in compute per chip (B9's per-watt rows). Low: the Malaysian pattern repeated on other routes, plus chip-location verification, halves the flow in about two years. Evidence from 2024 to 2025 is ×3.0 in a year (0.27 a quarter) on Epoch's medians, in a year when the legal channel closed; that is a response to a control, not a trend.

## 3. Stockpile of TSMC-made Ascend dies and foreign HBM

- **Dies.** "an estimated 2.9 million advanced TSMC-made dies, worth roughly $500 million", obtained through intermediaries (Sophgo) "before that channel was shut down in October 2024"; "This stockpile has powered most of the Ascend 910C shipments through 2024 and 2025" (The Substrate, Blablova and Grunewald, 2 Jun 2026, https://www.the-substrate.net/p/where-chinas-ai-chip-supply-chain, opened; the figure is SemiAnalysis's, Sep 2025, leads). SemiAnalysis in September 2025 expected the die bank to run out "within the next 9 months", about mid-2026 (snippet; leads). Epoch (Somala), "Will Huawei catch up to Nvidia by 2030?", 4 Sep 2026 (opened): the stockpile of logic wafers and HBM was mostly spent on 2025 production and "we model it being fully spent in 2026".
- **Check, my arithmetic.** Epoch's dataset has 400k 910B and 50k 910C in 2024, 200k and 600k in 2025, and 428k 910C in the first half of 2026. A 910C uses two 910B-class dies. If every one of those dies were TSMC's: 500k (2024) + 1,400k (2025) + 856k (2026 H1) = 2.76M of 2.9M by mid-2026. That is an upper bound on use (SMIC made some of them, and not every die yields a chip), and it lands on SemiAnalysis's date. A blog relay (snippet) says "as of early 2026, the TSMC die bank is effectively exhausted"; TechInsights teardowns to date found TSMC dies in essentially every 910C examined (snippet).
- **HBM.** "approximately 13 million HBM stacks" procured before the December 2024 control, "enough for roughly 1.6 million Huawei Ascend 910Cs"; "China most likely ran out of stockpiled HBM in late 2025" per SemiAnalysis (The Substrate, opened). Epoch (opened): "more than 10 million foreign HBM stacks", largely Samsung 8-high HBM2E; what remained entering 2026 supports about 280,000 910Cs, or "roughly 430,000 additional Ascend 910Cs" with HBM smuggled in 2025; "expected to run out in 2026". A further flow of smuggled HBM supports about 80,000 950DTs in 2026 (Epoch calls it "highly speculative").
- **Size.** 2026: 280k-430k 910C from stock = 0.21-0.33M H100e, about 20-30% of 2026 domestic output (my arithmetic). Start of 2027: both stocks at or near zero. Remaining stock 0 | 0.03M | 0.15M H100e in total, not per year; as a multiple of one quarter's domestic output 0 | 0.1 | 0.5, drawn down once. Run-out: **2025.9 | 2026.5 | 2027.5**. Grade B for the central (SemiAnalysis and Epoch agree on 2026, and my die count fits); C for the tails.
- **Double counting.** Epoch, ChinaTalk and Goldman count these chips as domestic output. If the model's domestic base at 2027Q1 is calibrated on 2025-26 Ascend shipments, the stockpile is already inside it, and the right change is to lower the base to SMIC-made chips (about 0.6-0.7M H100e in 2026, leads line 881), not to add a fourth non-fab component.

## 4. Overseas rented compute

Stock:
- ChinaTalk (opened): about 1,026,000 H100e (600k-1.8M) at about 2026Q1, 37% of its 2.8M total. Built from named clusters (the ByteDance-Oracle Johor cluster is the largest input) and a multiplier for undiscovered access.
- The Substrate (King), 22 May 2026, https://www.the-substrate.net/p/how-much-us-compute-is-china-renting (opened): "at least" 670,000 H100e, of which 520,000 rests on ByteDance's reported budget of up to $7bn for 2025. Named: ByteDance via Aolani, Malaysia, 36,000 B200 = 91k; Tencent via Datasection, Osaka, about 5,000 B200 = 13k; Tencent via an Australian site, 10,000 B300 = 38k. Sites: DayOne Johor 390 MW (ByteDance largest customer) = up to 390k; Bridge Johor 110 MW = 110k; Oracle's Malaysia region, about 130,000 B200 = 330k, due end-2026, "majority assumed for Chinese customers". Malaysia: about 1 GW of AI power operating, 4.5 GW announced.
- These two are independent in method and agree within a factor of 1.5. Grade B for a stock of about 1M at early 2026.

Flow:
- SemiAnalysis via TNW, DCD, SCMP (snippets today; TNW opened in the leads): "Overseas leasing by Chinese hyperscalers is set to double from 2026 to 2029 and approach ~4GW"; this "excludes the hundreds of thousands of GPUs they rent from Western clouds". ByteDance: Malaysia, Singapore, Norway, Finland; exploring Thailand, Brazil, Australia.
- My arithmetic: 2 GW added over three years is 0.67 GW a year; with half of it AI and 1.06 H100e per kW (the leads' conversion) that is 0.35M H100e a year at 2026 efficiency, about 0.45M in 2027.
- Tencent-Oracle, about 100,000 chips over five years, about $7bn, announced Oct 2026 (leads): 0.25M H100e if B200-class.
- Others (TechTimes relaying Bloomberg, 7 Aug 2026, leads): Moonshot about 20,000 Hopper-class through Alibaba's cloud; INF Tech about 2,300 Blackwell through an Indonesian telecom; Megaspeed's Malaysian arm nearly $2bn of Nvidia chips (about 80k H100e).
- Start of 2027: 0.5M H100e a year (0.2-1.2). As a multiple of domestic output: **0.17 | 0.42 | 1.0**. Grade C (one paywalled model seen through relays, plus my conversion).
- Use: ChinaTalk argues latency limits large-scale training on this pool; a reader disputes it and points to data-export rules. No measurement. If the model counts training compute only, discount this component.

Growth 2027-2030: `nonfab.rented.growth_q` −0.05 | 0.05 | 0.12, grade C. Central: constant GW additions (SemiAnalysis's doubling is linear: 2 GW over three years) with compute per watt gaining 0.04-0.085 a quarter (B9). High: B9's row. Low: a remote-access rule in force.

Rules:
- Diffusion rule: published January 2025, rescission announced May 2025, never in force (Nvidia 10-Q, A). It would have set country caps and licensed large offshore clusters.
- Malaysia: Directive No. 1/2025, July 2025, permit and 30 days' notice for export, transshipment and transit of US AI chips (Epoch, opened). It bears on re-export, not on use in Malaysia.
- BIS guidance, 31 May 2026 (leads, A): Chinese-headquartered firms need a licence to buy controlled chips anywhere; installed systems grandfathered. So Chinese-owned offshore sites are already reachable for new chips; leasing from non-Chinese operators is not.
- Remote Access Security Act (H.R. 2683): passed the House 369-22 on 12 Jan 2026; in Senate Banking (snippets, several). "remote access is not currently illegal" (Bloomberg via TNW, leads).
- Commerce draft rule on Chinese access to chips in third countries: could go to trade groups "as early as September" 2026 (The Information via aiweekly, ai2.work, mitrade 29 Aug 2026; snippets). A separate relay says BIS had shelved earlier draft cloud rules and its enforcement arm is listing countries (leads). Nothing published as of the last reports I could reach (end of August 2026). Trigger cited: the White House's allegation that Moonshot trained Kimi K3 on GB300 servers in Thailand (snippet).

## 5. Sizes together

Flows in million H100e a year; domestic for comparison. 2024-25 from the sources above; 2026 and start of 2027 are my assembly.

| | 2024 | 2025 | 2026 | start of 2027, annual rate (low / central / high) |
|---|---|---|---|---|
| licensed | 0.14 | 0.08 | 0.04-0.10 | 0.01 / 0.08 / 0.9 |
| smuggled | 0.16 (0.06-0.42) | 0.31-0.48 (0.18-1.29) | not estimated | 0.15 / 0.40 / 1.0 |
| stockpile dies and HBM (inside "domestic") | most of 0.18 | most of 0.53 | 0.21-0.33 | 0 / 0.03 / 0.15 (a remaining stock, not a rate) |
| rented abroad | not known | about 0.5-0.6 (ByteDance budget) | about 0.5 | 0.2 / 0.5 / 1.2 |
| domestic, all vendors | 0.19 | 0.56 | 1.05 | 1.05-1.4 |

- Sum without the stockpile, as a multiple of domestic output at 2027Q1: 0.30 | 0.82 | 2.6. With the stockpile counted as non-fab: 0.30 | 0.85 | 2.7 (the highs would not all occur together).
- **Consistent with `conv.import_share` 0 | 1.0 | 4.** The central of 1.0 is slightly above my 0.82-0.85. The top of the range (4) is not reached by adding the component highs (2.7); it would need licensed sales at the January 2026 cap and smuggling at Epoch's upper bound and rental at ChinaTalk's upper bound. The bottom (0) is below any component sum (0.30). On Quinn's rule a narrowing needs a primary or two independent secondaries per component; that holds for licensed (filings) and for the rented and smuggled stocks at 2025, not for their 2026-27 flows. I would keep 0 to 4 for the lump and let the component rows carry the detail.
- Shares of China's total additions at the central (my arithmetic, total 2.2M a year): domestic 55%, rented 23%, smuggled 18%, licensed 4%, stockpile 1%.
- 2025 for comparison: licensed 0.08 + smuggled 0.31-0.48 + rented 0.5-0.6 = 0.9-1.2M against domestic 0.56M: a multiple of 1.6-2.1 (the leads had 1.8). So the multiple has roughly halved in two years, because domestic output grew ×1.9-2.5 while the non-fab flow was flat.

## 6. How licensed imports moved after controls and concessions

Seven episodes. Levels are Nvidia's own figures unless marked.

| # | event | before | after | time | reading |
|---|---|---|---|---|---|
| 1 | Oct 2022 control; A800/H800 offered within weeks | FY2023 China revenue $5.8bn | $1.59bn, $2.74bn, $4.03bn in the next three quarters | 2-3 quarters | A compliant chip that Beijing did not oppose restored and then exceeded the old level: ×2.5 in two quarters |
| 2 | Oct 2023 control; H20 offered | $4.03bn a quarter | $1.95bn, $2.49bn, $3.67bn, $5.42bn. H20 units 139k to 362k a quarter in four quarters (Epoch) | 4 quarters | Halved at once, back above the old level in four quarters: ×2.8; H20 units +0.24 log a quarter |
| 3 | 9 Apr 2025: H20 licence requirement | $4.6bn of H20 a quarter | zero within one quarter; $4.5bn charge | 1 quarter | A US rule reaches licensed imports fully and at once |
| 4 | **Concession: H20 licences**, announced 14-15 Jul 2025 (linked by Lutnick to the London magnets deal), issued from 8 Aug | zero | $50M by October, $60M for the fiscal year: about 5,000 chips (my arithmetic at $12k), about 1% of the earlier quarterly rate | 2 quarters | **No effect.** Beijing: CAC summons, guidance against the H20, antitrust finding, RTX Pro 6000D order stopped, customs checks. Nvidia stopped H20 production |
| 5 | Busan meeting, 30 Oct 2025 | about $3.0bn (headquarters basis) | $3.06bn | 1 quarter | No chip concession made; no change |
| 6 | **Concession: H200**, 8 Dec 2025; rule 13 Jan 2026; licences Feb 2026; cap about 850,000 | zero | zero to 26 Apr 2026; under $0.89bn in the July quarter; about 20,000 chips by mid-August, sent to Hong Kong; $0.4bn charge | 3 quarters | **2-4% of the permitted ceiling in three quarters** (20-36k of 850k; my arithmetic), 1% of reported orders of 2 million. Beijing: customs block, then approvals in batches of about 10,000 through the state planner |
| 7 | Beijing summit, 14-15 May 2026 | as above | first deliveries about ten weeks later, about 20,000 | 1 quarter | Chips "not a central focus"; a small release followed. Cause not established |

What this supports:
- **Both real concessions (4 and 6) moved licensed compute by about zero.** After the H20 concession the flow was about 0.001M H100e in two quarters. After the H200 concession it was about 0.02-0.04M H100e in three quarters, against 0.26-0.35M of domestic output per quarter: an addition of roughly 0.02-0.05 to the non-fab multiple for one to two quarters.
- **The binding party since mid-2025 is Beijing, not Washington.** Nvidia's 10-Q says so in terms ("restricted by the PRC government"). Two for two, across two different chips and two different deal settings.
- **When Beijing did not object (episodes 1 and 2), the flow recovered ×2.5-2.8 within two to four quarters** of a permitted product existing, and Chinese buyers placed orders for about 2 million H200 in January 2026. Demand at the firm level is there; the state rations it.
- **A US tightening works at once and fully (episode 3).**
- The headquarters-basis revenue series did rise ×2.6 in the two quarters after the H200 licences ($3.06bn to $7.88bn). Nvidia states that Hopper shipments to China were under 1% of Data Center revenue in the latest of those quarters, so I do not read this as a concession effect on compute in China. It is unexplained (section 1.1) and is why the high case is kept.

Proposed parameter. Two forms; I recommend the first, because the base is near zero and a multiplier on near zero says little.
- `concession.licensed_boost_add`: addition to the licensed component's level, in multiples of domestic output per quarter, reached within four quarters of the concession and lasting while the licence does. **0 | 0.05 | 0.7.** Low: episode 4. Central: episode 6 annualised (about 60,000 H200 a year = 0.06M H100e a year = 0.05 of 1.2M). High: the cap of about 850,000 H200 filled in a year (0.85M / 1.2M). Grade B for low and central (two episodes, primary figures for both), C for the high (a ceiling that has not been approached).
- `concession.licensed_boost` as a multiplier on the licensed level within four quarters: **1 | 2 | 10**, grade C. With the central level at 0.07, ×10 is the cap.
- As an addition to quarterly growth, if the model needs that form: 0 | 0.15 | 0.6 a quarter for four quarters (ln 2 / 4 and ln 10 / 4), grade C.
- A two-state form fits the record better than any single number: with probability about 0.7-0.85 Beijing rations and the effect is 0-0.05; otherwise the cap fills. Two observations out of two give no more than that; the probability is my judgement.
- The concession changes the ceiling, not the flow. A model in which a US executive concession raises China's compute needs a second switch for Beijing's import policy.

## 7. Reach of the chip lever, by component

| component | reach of a US rule on chip exports and cloud access | basis |
|---|---|---|
| licensed imports | 1.0 (0.9-1.0), within one quarter | Episode 3: $4.6bn a quarter to zero (A) |
| smuggled | 0.3 (0.1-0.6), by enforcement only, and by other governments' rules | Malaysia route −80% after the permit rule (Epoch, B) but it was a quarter of the total and replacement routes are not measured; documented cases are about 20% of the estimated flow; schemes ran through three years of enforcement (leads). Central is the leads' judgement |
| stockpile dies and HBM | 0 | Already in China. The closing of the channel (Oct 2024 for dies, Dec 2024 for HBM) was the control; it worked with a delay of about 18 months |
| rented, Chinese-owned sites abroad | 0.7 (0.5-0.9) for new chips; installed stock grandfathered | BIS guidance 31 May 2026 (A) |
| rented, leased from non-Chinese clouds | 0 (0-0.2) today; 0.6 (0.3-0.85) with a remote-access rule | No authority today (leads; snippets); rule in draft, Act in the Senate. Reach coefficients are judgement (leads) |

Weighted by the central flows in section 5 (licensed 0.08, smuggled 0.40, rented 0.50 of which 30% Chinese-owned as the leads assume): 0.31 without a cloud rule, 0.52 with one (my arithmetic). This matches `scenario.import_reach` 0 | 0.4 | 0.85. Since licensed imports are near zero already, a chip lever has little left to remove there: nearly all of its bite is on rental.

## 8. What I could not find

- Any estimate of smuggling in 2026, or of where the Malaysian flow went.
- What makes up Nvidia's China-headquartered revenue of $7.88bn in the July 2026 quarter, given that Hopper shipments to China were under 1% of Data Center revenue.
- H200 deliveries after mid-August 2026; whether the further batches of 10,000 arrived; anything from September-October 2026 (search budget exhausted before this could be checked).
- Nvidia's H20 and H200 unit counts from Nvidia itself (never disclosed); AMD's MI308 and MI325 China revenue.
- A count of TSMC dies or foreign HBM stacks remaining; a teardown of an SMIC-made 910C or 950.
- An annual series for rented compute; the split between Chinese-owned and leased sites (the 30/70 in the leads is an assumption); how much of it is used for training.
- The text or status of Commerce's remote-access draft after August 2026; a Senate date for H.R. 2683.
- Opened originals for: the FT, Reuters, Bloomberg and The Information reports (read through relays or snippets); Lutnick's 15 July 2025 interview; the CAC summons of 31 July 2025 and the October 2025 customs campaign (recall only); the exact days of the October 2022 and October 2023 rules (recall); Kessler's July 2026 testimony; Business Standard on the H200 (HTTP 403).
- Any source for growth rates of any component in 2027-2030. All four growth rows are my reasoning (grade C).
