# Search checklist (every sourcing pass, every block, every campaign)

Written 2026-10-28 by block MISS after Dan Kim's reply, in which an outside expert answered from public sources questions we had
put to him. The audit behind it is `docs/hillclimb/readings/MISS.md`. The short version of what went wrong:

1. **We had the answers and asked anyway.** IDC's Ascend unit counts (812k in 2025; 572k in 2026H1) were evidence rows Q4-1-019
   and Q4-1-035 before the questionnaire went out; Huawei's own keynote ("the same Ascend 950 Die") was source S-9fe19ccf75. The
   questions to Dan (OQ-074, IT-018) were never checked against the evidence table.
2. **The searchable corpus is filings only.** `build/corpus_index.sqlite` holds 10,223 documents, all filings, IR records, call
   transcripts, 40 papers and 6 theses. The 1,580 legacy web sources and 1,500 evkit captures are not in it, so a later block
   searching "the corpus" cannot find what an earlier block captured, and 86 derivations closed with "no record in the corpus
   changes it" after searching filings only.
3. **The re-derivation night was corpus-first by brief** ("the web: only for a primary source the corpus lacks"), which excluded
   teardowns, analyst estimates, think tanks and the press by construction. Only 2 of 108 hill-climb readings mention a web search.
4. **Languages:** of 675 logged campaign queries, 370 English, 295 Chinese, 5 Korean, 5 Japanese, 0 Dutch. Of 2,456 sources,
   12 have Korean titles and 8 Japanese. The model's top variance rows sit on Japanese items (resist, tracks), Dutch servicing and
   Korean bonders. In the MISS test passes every new HBM number came from a Korean query (4 of 18 useful; 0 of 9 in Chinese and English),
   and the new track and allied-timing rows from Chinese broker PDFs and Japanese government pages.
5. **Source classes thin or absent:** TechInsights opened directly twice (14 mentions, mostly relays); RAND, IFP, USCC 0; CSET 3;
   Select Committee 4 sources (though its Forges report is quoted in about 30 rows); congressional hearing transcripts about 3; Huawei's own pages 4; Dutch press 5; bank research only through
   relays.
6. **Query style:** campaign queries were written in the model's vocabulary (a parameter's definition: "chamber lifetime Weibull",
   "headroom") rather than the world's (a product, a firm, an event: "Ascend 950 teardown", "Hanmi CXMT order"). Events found by
   one block were not re-searched by the next. "Not found" lists were never re-run.

## A. Before the first query (gates)

- [ ] **Search what we already hold, all of it.** `grep -i` the distinctive terms (product names, firm names in every language,
      the number you expect) in `evidence/tables/evidence.csv`, `sources.csv`, `docs/history/SOURCING_LEADS.md`,
      `docs/hillclimb/readings/*.md`, `research/*/claims.csv`, `evidence/evkit/campaigns/*/notes*` and the evkit store index
      (`evidence/evkit/store/index.jsonl` URLs). The corpus index alone is NOT the record.
- [ ] **(A2) Before any question goes to an expert or into a questionnaire,** run the step above for that question and write, next to
      the question, what the record already says (with evidence ids). Ask the expert to confirm or correct the record's figure,
      not to supply it. A question the record already answers is either dropped or rewritten as "IDC says 572k for 2026H1; is
      that right, and what share used TSMC dies?".
- [ ] **Who would know?** For the parameter, name at least three organisations that would measure or report the quantity
      (the firm itself, its suppliers and customers, a teardown or analyst house, a government, a think tank, the trade press of
      the country where it happens). Each named organisation gets at least one query in the language of its country.
- [ ] **Re-run the old absences.** Every "Not found:" line in SOURCING_LEADS.md and the readings for this parameter is a query
      to run again, with today's date range. Absences decay.

## B. Source classes x languages (run every cell that applies; log the cell even when it is empty)

| Source class | Where | Languages to query | Query patterns |
|---|---|---|---|
| Firm filings, IR, calls | corpus index; cninfo; SSE/SZSE Q&A (e互动, 互动易); EDINET (yuho); DART; HKEX; EDGAR | zh, ja, ko, en | firm + metric + period; 投资者关系活动记录表 + topic; 決算説明会 + topic; 사업보고서 + topic |
| Government and legislature | congress.gov (actions, text, committee reports), govinfo (CREC, CHRG hearing transcripts), docs.house.gov committee repository, selectcommitteeontheccp.house.gov, CRS (congress.gov/crs-products, everycrsreport), USCC hearings and annual report, BIS/Federal Register, GAO; MOFCOM, MIIT, GACC; METI, e-Gov; Dutch rijksoverheid, officielebekendmakingen, Tweede Kamer (Kamerbrieven, Kamervragen); Korean MOTIE | en, zh, ja, nl, ko | bill number + "hearing" / "testimony" / "markup"; witness names; "Kamerbrief exportcontrole ASML"; 輸出貿易管理令 改正 半導体 |
| Teardown and reverse engineering | TechInsights blog, newsroom and Chip Observer (free), library.techinsights.com public assets (browser tier); SemiAnalysis free sections; Chipwise; iFixit; Bloomberg/Reuters/Nikkei reports of teardowns | en, ko (TechInsights Korea staff speak at Korean forums), ja | "<product> teardown"; "<product> die size mm2"; "<product> TSMC" ; "<node> confirmed"; 拆解 + product; 분해 + product |
| Industry analysts | TrendForce (en and 集邦 zh), DigiTimes (en, zh-TW), IDC (via Reuters and Chinese relays), Counterpoint, Omdia, Yole, Gartner, SEMI, Knometa, TechInsights market notes | en, zh, zh-TW | firm + "capacity" / "wafers per month" / "shipments"; 万片/月; 出货量 万颗; 产能 测算 |
| Sell-side research | Chinese broker PDFs (pdf.dfcfw.com, hibor relays, 慧博), Korean brokers (Hana, Kiwoom, KB, Samsung Securities, Mirae, NH, Daishin, Shinhan) via press, Japanese brokers via Nikkei/Kabutan, US/EU banks via press relays (Morgan Stanley, Goldman, Bernstein, Jefferies, Mizuho, UBS, Nomura, Citi) | zh, ko, ja, en | broker name + firm + metric; 研报 + topic; 리포트 + topic; 레포트 전망 |
| Think tanks and research groups | CSIS, CNAS, CSET (and ETO Chip Explorer data), RAND, IFP, IAPS, Epoch, CTS (techstatecraft), AEI, Brookings, Carnegie, MERICS, Jamestown, Silverado, SemiAnalysis-adjacent Substacks (ChinaTalk, The Substrate, Fabricated Knowledge), GovAI | en | topic + "estimate"; report titles; author names (Allen, Fist, Grunewald, Heim, Khan, Brown) |
| Trade and tech press | en: Tom's Hardware, SemiEngineering, SemiWiki, EE Times, The Register, DCD, TechPowerUp, Notebookcheck, Wccftech; zh: 36kr, 集微网 (ijiwei), 芯智讯, 半导体行业观察, EET-China, 财联社 (cls.cn), 第一财经, 21世纪经济报道, IT之家, 快科技, 虎嗅, 观察者; zh-TW: TechNews 科技新報, 經濟日報, 工商時報, 鉅亨; ko: TheElec, ETNews, ZDNet Korea, 디일렉, 전자신문, 한국경제, 매일경제, 서울경제, 아시아경제, 조선비즈, 디지털데일리, KIPOST, BusinessKorea, KED Global; ja: 日経, 日経クロステック, EE Times Japan, 電子デバイス産業新聞, 化学工業日報, MONOist; nl: NRC, Het Financieele Dagblad, Bits&Chips, Tweakers, NOS | each press in its own language | product/event name in that language (昇腾950, 어센드, アセンド; 하이브리드 본더, TC본더 중국 수출; 光刻胶 断供; フォトレジスト 中国 輸出) |
| Wires and major press | Reuters, Bloomberg (Bloomberg Law and Gulf News copies), FT (relays: TechNews, Notebookcheck), WSJ, Nikkei Asia, SCMP, Caixin, The Information (relays: TrendForce, AI Weekly, JoongAng) | en, zh | event + date; "people familiar" + firm; relay chains: search the original headline in quotes |
| The firm's own events | Huawei Connect keynotes (huawei.com/en/news and /cn/news), HDC, MWC; hiascend.com product pages; SMIC/Hua Hong results briefings; CXMT prospectus; Cambricon/Hygon annual reports | zh, en | keynote titles; product page URLs by tag |
| Academic and theses | OpenAlex, IEEE/SPIE (abstracts), arXiv; CNKI/Wanfang (manual only); KCI (Korea); CiNii/J-STAGE (Japan) | en, zh, ko, ja | technical terms in each language |
| Procurement, environmental and labour records | 中国政府采购网, 中国国际招标网, bidcenter; 环评 公示 (EIA filings listing equipment); job postings (liepin, 51job, LinkedIn) | zh | fab name + 环境影响报告 + 设备; firm + 招标 + tool name |
| Trade data | GACC portal, Comtrade, Census, e-Stat, Comext, KITA (Korea), Taiwan customs | n/a | HS code by partner, mirror pairs |
| Prediction markets and forecasts | Metaculus, Manifold, Polymarket (for bill status and dates) | en | bill name / number |

## C. Query patterns (each parameter, at least one of each)

1. **World vocabulary, not model vocabulary.** Translate the parameter into the products, firms, events and units a reporter would
   write: not "litho.stage_optics.delta_q" but "domestic wafer stage delivered to SMEE", "华卓精科 双工件台 交付".
2. **Entity x metric x period** in every relevant language ("CXMT HBM 웨이퍼 월 2027", "长鑫 HBM 产能 万片/月 2027").
3. **Event-first:** the dated events that bear on the parameter (a teardown, a product launch, a control, a court case, a hearing)
   and what was said around them.
4. **Relay chains to the original:** when a figure is relayed (Notebookcheck <- Bloomberg <- TechInsights), search the original
   headline and the originator's own site; quote the closest copy you can open, name the original in `relays`.
5. **Numbers as search terms:** the figure you expect, and the one an expert just gave ("572,000", "57.2万", "0.7 million").
6. **Contradiction search:** "<claim> denied", "<claim> wrong", "<firm> says", the firm's rebuttal (TSMC's statement on the 910C).
7. **Recency sweep:** every topic searched again with the last 90 days' date range before a block closes; the record is stale the
   day after it is written.
8. **Snowball:** each useful source's own citations and "related articles" (Notebookcheck's related list led to the October 2026
   items), and the author's other pieces.

## D. Recording (so found never becomes lost)

- [ ] Every page read for a number is captured (`evkit capture --no-unblock`) and either becomes a claim or a SOURCING_LEADS line
      with what it says, even when the number is outside the model's definition. Found-but-unrecorded is the costliest failure:
      Mizuho's 700k (2025) sat in a leads table only, never as an evidence row.
- [ ] Captured web text should be indexed with the filings (`pipeline.corpus.index build` over the evkit store and raw/sources),
      so "search the corpus" means search everything we hold. Until that is done, a block's "no record in the corpus" means "no
      filing", and the reason must say so.
- [ ] Log the query matrix: for each parameter, which cells of section B were run, in which languages, with hit or no hit.
      An empty cell is a recorded absence; an unrun cell is a gap and must be named in the reading.
- [ ] A "keep" because "the record does not state this" needs the matrix row: which classes and languages were searched.

## E. Stop rule

Stop a parameter only when (a) every applicable cell in section B has been run in the right language, (b) the last 10 queries
added nothing new, and (c) the old absences have been re-run. A campaign that stops on (b) alone has not finished.

Triage gate (the verifier of block MISS: the full grid is infeasible across ~400 rows). Run the full grid of section B for the rows in
the top tier of headline relevance: the top 40 by variance share or value of information in the latest canonical run
(evidence/parquet/variance_share.parquet, voi_*.parquet), and any row a headline sentence names. For the rest, run at least the
blind-spot cells (web index, trade press, the parameter's home language) and record the cells skipped as skipped, not as empty.
