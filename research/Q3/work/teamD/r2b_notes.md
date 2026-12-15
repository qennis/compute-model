# D2 round 2 notes (parts/servicers/consumables ZH+RU, white list, YMTC original)
Started 2026-10-15. Other agents share the Chrome tab group: use only tab 174387287 (mine). get_page_text right after navigate fails ("navigated to a different domain"): call it as a separate step.
Log: query | engine | result
1. DDG "陈南翔 长江存储 电子信息产业网 ... 瘫痪" | DDG html | HIT: source is SEMICON China 2023 speech (2023-06-29), not an interview; 钛媒体 original via Zhihu reprint opened, 观察者 opened. cena.com.cn page not found. -> D2-101. Key: original says parts can't be obtained + buy-back call; NO 'idle/瘫痪' word. Corrects D2-012/Q3-D-047/Q3-I-043 framing.
2. DDG site:cena.com.cn 陈南翔 ... | DDG | dead end (served stale page; no cena result seen).
3. DDG 上海 复工复产 白名单 集成电路 ... | DDG | HIT. Opened dramx 2022-04-18, 芯智讯/qq 2022-04-17, NBD 2022-04-17.
4. DDG site:miit.gov.cn 王江平 ... | DDG | dead end (homepage-only results). MIIT original (工信微报 2022-04-15) NOT opened.
5. WebSearch 工信部 王江平 视频会议 白名单 ... | hit: NBD, chinanews 05-01 -> D2-102, D2-103.
6. Russia (c): mikron.ru/investors = 403 Forbidden from this network; e-disclosure.ru = bot-check page (Russian CAPTCHA, not solved: BLOCKED); moex.com emidocs = Chrome permission denied; disclosure.1prime.ru Mikron page opened: no documents; rusbonds Mikron IR page: no documents, debt 0. Wayback copy of mikron.ru/investors (2025-12-13, opened in Chrome): lists charter, code of ethics, AGM notices and vote reports only; NO annual report, quarterly report or financial statements posted (search of page text for годовой отчёт/ежеквартальный/отчётность = 0 hits). So Mikron's own periodic reports are not public on its site; primary filings only on e-disclosure (blocked). tadviser (secondary): 2023 chip output x2.6 to 7.5m units; 2024 'more than 100 production tools pledged to raise financing' (headline only, not opened at source). Habr 825808: no hits. Press on Angstrem/Mikron parts is already in Q1 (W4-059..066, 090, 091); nothing new on cannibalisation or downtime found.
7. DDG 晶圆厂 设备备件 紧缺 ... | dead end (content farms only: sohu/toutiao/xueqiu; none usable).
8. DDG 富乐德 ... 清洗 再生 | lead only: 富乐德 301297 (parts cleaning/regeneration; SMIC, Hua Hong, BOE, Intel; analyst notes say first-share at each). Not opened at source.
9. Job posts (b): DDG 招聘 光刻机 维修工程师 ...; jobui.com keyword search (fuzzy; 62k irrelevant 'after-sales engineer' hits); DDG 备件工程师 多厂区; ymtc.zhiye.com/social (blank SPA). 51job/liepin/zhaopin behind WAF/login; boss直聘 login. RESULT: DEAD END. No third-party scanner/etch servicer job text with cross-site or move-in duties obtained. Not logged as candidates.
10. WebSearch Chinese ASML 维保 / third-party | only Dutch-licence news already in Q1 (W2-074, W2-092). 
11. WebSearch 拆机 备件 老产线 调拨 | Digitimes 2026-04-01 Samsung Xi'an 123 idle tools (paywalled, headline only); asiae view (permission denied). Not logged.
12. SMIC 2025 annual report (HKEx traditional PDF 2026040801182_c.pdf, 163 pp, pdf.js): the file is the financial-statements part only (73k chars; 0 hits for 备件/備件/配件/出口管制). Dead end.
13. Zhuohai (卓海科技) BSE prospectus 2025-09-08: opened; logged D2-104 (non-OEM refurbished metrology: delivery 90-120 d, install+acceptance ~150 d, 97-190 observed, sales cycle 190-324 d) and D2-105 (scale: revenue RMB 313.6/373.0/464.2m; 58/45/47 tools/yr; parts sold RMB 8.4/13.6/15.75m; O&M service). Metrology only; not scanner/etch; not AI-line priority.
14. RFA 2023-07-18: the 'unrepairable ornaments' wording is attributed by RFA to Weibo accounts, not the speech. Logged D2-106 grade D.
15. AMEC / Naura servicing-share search: null result. No public share of third-party vs OEM servicing for Chinese fabs found.
16. pedaily/36kr leads on domestic parts makers: only investor-round PR; no cycle time or share. Not logged.
17. Fulede (富乐德) GEM prospectus (SZSE RAS_202201_00017E4A..., 478 pp, pdf.js, opened). Greps for turnaround/cycle/spares: only customer concentration (top-5 customers 92.67/81.06/71.88/69.90% of revenue; BOE and Applied Materials >30% in some years) and a risk note (p38) that acceptance timing depends on customer production plan, tool turnover plan and spares availability. No cleaning cycle time, no SMIC share. Qualitative only; NOT logged as a candidate (no usable number for the model).
18. Russia (c): mikron.ru 403; e-disclosure.ru bot-check (not solved); moex.com permission denied; no Mikron periodic report text opened. Angstrem press on spares/cannibalisation: nothing usable found. NEGATIVE, unverified rather than proven absent.

END SUMMARY (D2 r2b)
Findings by channel:
- Qualification/state priority (d): white list 666 firms, set up ~8 days (04-05 to 04-15/16), 86.8% resumed by 04-28 (~23 d), IC 91%, autos 77% (D2-102/103). Non-AI, logistics/staffing only; analogue.
- Servicers/third-party (a,b): Zhuohai non-OEM cycle times and scale (D2-104/105), metrology only. No scanner/etch third-party servicing data. Job boards walled.
- Parts/spares (e): YMTC chairman original is a 2023-06-29 SEMICON China speech; supported claim is only that tools bought legally cannot even get parts and a buy-back call (D2-101). 'Idle/paralysed' wording is Weibo paraphrase via RFA (D2-106, grade D).
- Cannibalisation, consumables prioritisation: no documented case; no evidence servicers/consumables are steered to AI lines.
- Russia: blocked; no numbers.
Conflicts: none among logged candidates; D2-101 vs earlier 'interview' framing in Q3-D-047/I3-012 corrected.
Unopened leads: Digitimes 2026-04-01 Samsung Xi'an 123 idle tools (paywall); domestic immersion DUV start via The Information; SurplusGLOBAL; Mikron/Angstrem primary reports.
