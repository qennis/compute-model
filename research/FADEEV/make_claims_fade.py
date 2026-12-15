"""Lane FADEEV (D-RS-FADE-01): writes research/FADEEV/claims_fade.csv, the evidence rows of main's notes 203, 204, 205, 207, 208 and
209 (grades as main gave them), read from evkit captures (capture_id) or from the private papers corpus (corpus_sha256, the PDFs
Quinn supplied; never committed). Rows whose page could not be captured on 6 Dec 2026 carry the quote as Quinn read it and say
"capture pending". Derived rows are computed here from the read values (no number typed twice). Run from the repository root.

Scope (note 210): evidence rows only. Every row names the parameters it bears on as CONTEXT ONLY: it is not on any row's basis and
cannot narrow a range or move a central under CONVENTIONS section 2(a). No derivation, value, range or grade of a value row changes."""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
COLS = ["claim_id", "quantity", "item", "value", "low", "high", "unit", "uncertainty_type", "as_of", "source_title", "url", "date",
        "page_or_figure", "quote", "quote_en", "source_type", "provenance", "grade", "derivation", "depends_on", "verifier_status",
        "verifier_notes", "supersedes", "notes", "capture_id", "corpus_sha256"]
PAPERS = {Path(r["path"]).name: r for r in csv.DictReader(open(ROOT / "raw/manifests/papers.csv", encoding="utf-8"))
          if "FADEEV" in r["note"]}
NOTE = "Lane FADEEV, D-RS-FADE-01 ({n})."
CTX = " Context only for {p}: not on the row's basis; cannot narrow a range or move a central under CONVENTIONS section 2(a)."
PENDING = " Capture pending: {why} (6 Dec 2026); quote as read on the page by Quinn ({f})."
SVC_SCOPE = (" Scope (note 205): 'uncontrolled' = the BaseLiner-type feedback loop OFF with ASML service, PMs and calibrations "
             "continuing; drift between routine calibrations with service intact, NOT drift without OEM service.")
DRIFT_ROWS = "svc.scanner_q1.*.drift_q (overlay / focus rows), svc.scanner.*.drift_q, svc.scanner_q1.coupling.U"

rows = []


def add(**k):
    r = {c: "" for c in COLS}
    r.update(verifier_status="unverified", provenance="independent")
    r.update({a: str(b) for a, b in k.items()})
    rows.append(r)


def paper(name):
    p = PAPERS[name]
    return dict(corpus_sha256=p["sha256"], url=p["url"], source_title=f"{p['authors'].split(';')[0]} et al., {p['title']} "
                f"({p['venue']}, {p['year']}; private copy, licensed full text)", date=p["year"], source_type="journal article")


# ---------------------------------------------------------------- note 203
TSMC = dict(source_title="US 2025/0321508 A1, Lens rebuilding system and method of rebuilding damaged lens in lithography tool (TSMC; "
            "TSMC China, Shanghai inventors), published 16 Oct 2025", url="https://patents.google.com/patent/US20250321508A1/en",
            date="2025-10-16", source_type="patent", grade="A", capture_id="C-eea8de3ecf90e2f0")
LENS = "svc.scanner_q1.lens_ageing.drift_q, svc.scanner_q1.welle*.drift_q, svc.scanner.lens.drift_q / .recal, the EOTS / lens event"
add(claim_id="FADE-203-01", quantity="Life of air-exposed projection-lens end elements before crystallisation / contamination undermines "
    "performance (TSMC China patent example)", item="lens end-element life", low=3, high=5, unit="year", uncertainty_type="range (example)",
    as_of="2025", page_or_figure="Description (background)", quote="will suffer crystallization and contamination after long using time (e.g., 3-5 years)",
    notes=NOTE.format(n="note 203") + " A discrete lens event every few years, not a steady drift (a section 4 question, D-RS-FADE-03)." +
    CTX.format(p=LENS), **TSMC)
add(claim_id="FADE-203-02", quantity="Downtime of an OEM-style lens-set replacement after the new lens set arrives at the fab "
    "(hardware installation and machine calibration)", item="lens-set swap downtime", value=50, unit="day", uncertainty_type="upper ('as long as')",
    as_of="2025", page_or_figure="Description (background)", quote="which takes as long as 50 days to finish hardware installation and machine calibration",
    notes=NOTE.format(n="note 203") + " After the parts arrive; part lead time is extra and not stated. The rule2 seed (EOTS turnaround) "
    "is the lead's, not this lane's." + CTX.format(p=LENS), **TSMC)
add(claim_id="FADE-203-03", quantity="Cost of TSMC China's single-element lens rebuild against the old lens-set replacement", item="lens "
    "rebuild cost ratio", value=0.05, unit="share", uncertainty_type="point (1/20)", as_of="2025", page_or_figure="Description (summary)",
    quote="Embodiments of the present disclosure provide a method that costs only 1/20 of the old practice",
    derivation="1/20 = 0.05", notes=NOTE.format(n="note 203") + " Engineers resident in Shanghai (TSMC China) patented rebuilding single "
    "damaged elements: element-level lens work exists in China (bears on lens recal; a foreign-owned fab, not proof that Chinese-owned "
    "fabs can do it)." + CTX.format(p="svc.scanner.lens.recal, service.local_cover"), **TSMC)
ZEISS = dict(source_title="EP 2 035 897 B1, Method for revising or repairing a lithographic projection objective (Carl Zeiss SMT), "
             "granted 2015", url="https://data.epo.org/publication-server/rest/v1.2/patents/EP2035897NWB1/document.html", date="2015",
             source_type="patent", grade="A", capture_id="C-9a39026a145d77a4")
add(claim_id="FADE-203-04", quantity="Repair by returning the projection objective to the maker: time and downtime (qualitative)",
    item="objective repair route (mechanism)", unit="", uncertainty_type="qualitative", as_of="2015", page_or_figure="[0007]",
    quote="Such a repairing method is very time consuming and leads to large downtimes at the customer",
    notes=NOTE.format(n="note 203") + " Mechanism only, no number of days. Field repair of single elements is Zeiss's own route and needs "
    "Zeiss spare elements." + CTX.format(p=LENS), **ZEISS)
add(claim_id="FADE-203-05", quantity="Immersion last lens element degraded by the immersion water (a wear item; qualitative)",
    item="immersion last element wear (mechanism)", unit="", uncertainty_type="qualitative", as_of="2015", page_or_figure="[0004]",
    quote="pure water is very aggressive with respect to calcium fluoride",
    notes=NOTE.format(n="note 203") + " Mechanism only." + CTX.format(p=LENS), **ZEISS)
FQ = dict(source_title="Christophe Fouquet (ASML CEO) at Semafor 'Silicon Valley & The World', 16 Nov 2026 (transcript, ceointerviews.ai)",
          url="https://ceointerviews.ai/interview/3397537/", date="2026-11-16", source_type="interview transcript", grade="B")
for cid, q in (("FADE-203-06", "We have many data that show if you stop service, the fab keeps going."),
               ("FADE-203-07", "The only thing that happens is you lose control of your equipment.")):
    add(claim_id=cid, quantity="ASML CEO on what happens to a fab when ASML stops servicing (qualitative)", item="unserviced fab: uptime "
        "(interested party)", unit="", uncertainty_type="qualitative", as_of="2026-11-16", page_or_figure="about 11:23 of the session",
        quote=q, notes=NOTE.format(n="note 203") + " B, interested party (ASML lobbying against the servicing ban): widen-only, like "
        "FQ1130; not eligible for section 2(c). 'Fab keeps going' is uptime, not yield at multipatterning nodes. Do NOT attribute "
        "'Japanese firms and Chinese domestic companies' to Fouquet: that wording is in secondary write-ups, not the transcript." +
        PENDING.format(why="ceointerviews.ai answered HTTP 403 (C-429c4ede7b756ad3)", f="evidence_hunt_2026-12-06.md 1.1") +
        CTX.format(p="litho.service_loss, service.scanner.cover"), **FQ)
LW = dict(source_title="Lithos Graphein, 'The Lithography War' (lithowar.com, 23 Nov 2026)", url="https://lithowar.com/lithography-war/",
          date="2026-11-23", source_type="blog / expert essay", grade="C", capture_id="C-2624df70e341ca6f")
LWN = (" C: pseudonymous. SAME SOURCE KEY as the Lithos interview (T-b6af7911ac, XLG-*): the same person, so not independent of "
       "it under section 2(b) / (c); never counted as a second source beside XLG-*. No PM interval and no time-to-degradation number.")
for cid, q, what in (
        ("FADE-203-08", "nothing happens immediately once ASML exits", "what happens at first after ASML exits (qualitative)"),
        ("FADE-203-09", "The fab can either pay ASML to do this work, or they can opt to do it with their own fab crews",
         "who performs routine preventive maintenance (qualitative)"),
        ("FADE-203-10", "Overlay is a common failure.", "overlay as the first symptom, before uptime (qualitative)")):
    add(claim_id=cid, quantity="LithoWar on " + what, item="unserviced fab (qualitative)", unit="", uncertainty_type="qualitative",
        as_of="2026-11-23", page_or_figure="article text", quote=q, notes=NOTE.format(n="note 203") + LWN +
        CTX.format(p="service fade form; svc.scanner.*.recal; service.local_cover"), **LW)
add(claim_id="FADE-203-11", quantity="YMTC after US toolmakers' engineers left (Oct 2022): cannot maintain equipment; parts missing (Mainichi "
    "Shimbun 2 Feb 2023, relayed)", item="analogue: US-tool service withdrawal at YMTC", unit="", uncertainty_type="qualitative",
    as_of="2023-02-02", source_title="Tokio X'press relay of Mainichi Shimbun, 2 Feb 2023: China YMTC: 100 US engineers disappear",
    url="http://tokiox.com/wp/china-ymtc-100-us-engineers-disappear/?lang=en", date="2023-02-02", page_or_figure="article text",
    quote="YMTC cannot maintain semiconductor manufacturing equipment.", source_type="news relay", grade="C", capture_id="C-5390c701df333efa",
    notes=NOTE.format(n="note 203") + " C: a relay of a Japanese report quoting an unnamed trading partner. Side 'faster': parts and know-how "
    "lost. The section 4 question's analogue evidence, D-RS-FADE-03 (with RT15-025 Tom's Hardware buy-back request and P1c-S04 AMAT halt)." +
    CTX.format(p="the section 4 question (events-plus-parts vs drift)"))
add(claim_id="FADE-203-12", quantity="YMTC replacing parts of US tools (e.g. electrostatic chucks) with domestic suppliers after the Oct 2022 "
    "controls (SCMP, two anonymous sources, relayed)", item="analogue: parts as the binding constraint", unit="", uncertainty_type="qualitative",
    as_of="2023-09-19", source_title="China Strategy relay of SCMP, 19 Sep 2023: YMTC forges closer ties with domestic supplier to replace US parts",
    url="https://www.chinastrategy.org/2023/09/19/tech-war-chinas-top-memory-chip-maker-ymtc-forges-closer-ties-with-domestic-supplier-to-replace-us-parts-sources-say/",
    date="2023-09-19", page_or_figure="article text", quote="Many semiconductor equipment parts require regular maintenance and replacement.",
    source_type="news relay", grade="B", capture_id="C-d5972a9861ad2163",
    notes=NOTE.format(n="note 203") + " B (solid reporting, anonymous sources). Side 'slower on uptime': the fab kept running and sourced "
    "parts domestically; the binding constraint was parts (ESCs), not drift. Mixed direction overall (D-RS-FADE-03)." +
    CTX.format(p="the section 4 question; parts-layer rows"))
STCN = dict(source_title="Securities Times (STCN), 8 Nov 2025: interview with Shen Bo (ASML EVP, China president)",
            url="https://www.stcn.com/article/detail/3485254.html", date="2025-11-08", source_type="news interview", grade="B",
            capture_id="C-2908657539d17e1f")
SVCCAP = "service.scanner.cover / cover_max, service.local_cover (servicer capacity)"
add(claim_id="FADE-203-13", quantity="ASML staff in mainland China, 2025", item="ASML China headcount", value=2000, unit="person",
    uncertainty_type="lower bound ('over')", as_of="2025-11-08", page_or_figure="article text", quote="ASML在中国大陆的员工总人数逾2000人",
    quote_en="ASML's total staff in mainland China exceeds 2,000", notes=NOTE.format(n="note 203") + CTX.format(p=SVCCAP), **STCN)
add(claim_id="FADE-203-14", quantity="ASML China staff in the computational-lithography and e-beam metrology development teams, 2025",
    item="ASML China developers (not field service)", low=400, high=500, unit="person", uncertainty_type="range", as_of="2025-11-08",
    page_or_figure="article text", quote="计算光刻、电子束量测的两个开发团队有四五百人",
    quote_en="the two development teams, computational lithography and e-beam metrology, have four to five hundred people",
    notes=NOTE.format(n="note 203") + CTX.format(p=SVCCAP), **STCN)
add(claim_id="FADE-203-15", quantity="ASML warehouse / logistics centres in China, 2025 (11 in Sept 2023 per the repo's earlier rows)",
    item="ASML China warehouses", value=15, unit="count", uncertainty_type="point", as_of="2025-11-08", page_or_figure="article text",
    quote="还有15个仓储物流中心、3个开发中心、1个培训中心以及1个维修中心",
    quote_en="and 15 warehouse and logistics centres, 3 development centres, 1 training centre and 1 repair centre",
    notes=NOTE.format(n="note 203") + " Fits pre-positioned spares (our reading)." + CTX.format(p=SVCCAP + "; parts-layer rows"), **STCN)
ZX = dict(source_title="Zhidx (芯东西), 18 Apr 2025: ASML China talent strategy (Mao Qin, ASML China HR GM)", url="https://zhidx.com/p/476012.html",
          date="2025-04-18", source_type="news interview", grade="B", capture_id="C-4f41b448bf79feb0")
add(claim_id="FADE-203-16", quantity="ASML China staff, April 2025", item="ASML China headcount", value=1900, unit="person",
    uncertainty_type="lower bound ('over')", as_of="2025-04-18", page_or_figure="article text", quote="ASML中国员工数已超过1900名",
    quote_en="ASML China's staff exceed 1,900", notes=NOTE.format(n="note 203") + CTX.format(p=SVCCAP), **ZX)
add(claim_id="FADE-203-17", quantity="Training time before a new ASML technical hire works independently", item="servicer training time",
    value=1, unit="year", uncertainty_type="approximate ('about')", as_of="2025-04-18", page_or_figure="article text",
    quote="新入职的ASML技术类人才，通常要经过一年左右的培训才会真正独立开始实际工作",
    quote_en="new ASML technical hires usually need about a year of training before they really start working independently",
    notes=NOTE.format(n="note 203") + " Bears on how fast a third-party servicer could train engineers from scratch; ex-ASML staff skip "
    "it." + CTX.format(p="service.scanner.cover_growth_q, service.local_cover"), **ZX)
add(claim_id="FADE-203-18", quantity="ASML China customer service engineers (field service), 2025: inference", item="ASML China field service "
    "engineers (inferred)", low=1000, high=1200, unit="person", uncertainty_type="judgement range", as_of="2025-11-08",
    source_title="Quinn Ennis, inference on FADE-203-13 / -14 (evidence_hunt_2026-12-06.md 2.1)", date="2026-12-06", source_type="derivation",
    grade="D", depends_on="FADE-203-13;FADE-203-14", derivation="2,000+ staff less 400-500 developers = about 1,500 field-facing at most; "
    "of whom customer service engineers perhaps 1,000-1,200 (judgement, not computed)",
    notes=NOTE.format(n="note 203") + " D: Quinn's inference, not a source figure." + CTX.format(p=SVCCAP))
add(claim_id="FADE-203-19", quantity="ASML Customer Support Engineer (Wuxi) job ad: ASML trains customers in routine maintenance (qualitative)",
    item="routine PM partly fab-run", unit="", uncertainty_type="qualitative", as_of="2026-10-20",
    source_title="ASML Workday job posting J-00354528, Customer Support Engineer, Wuxi (posted 20 Oct 2026)",
    url="https://asml.wd3.myworkdayjobs.com/en-US/ASMLEXT1/job/Customer-Support-Engineer_J-00354528", date="2026-10-20",
    page_or_figure="job description", quote="Train customers in use and routine maintenance of equipment", source_type="job posting",
    grade="A", provenance="official",
    notes=NOTE.format(n="note 203") + " A, qualitative only: routine PM is partly run by fab crews (agrees with Timmermans FADE-204-01 "
    "and Lithos)." + PENDING.format(why="Workday answered HTTP 429 twice (C-8f652f733ae3a043, C-ea9f258e4320a99e)",
                                     f="evidence_hunt_2026-12-06.md 2.2") + CTX.format(p="service.local_cover, svc.scanner.*.recal"))
ANFU = dict(source_title="10jqka (同花顺) relay of Anfu Technology (安孚科技, 603031.SH) investor-platform Q&A, 1 Dec 2026",
            url="https://yuanchuang.10jqka.com.cn/20261201/c682410271.shtml", date="2026-12-01", source_type="investor Q&A relay",
            capture_id="C-6e3c3aff5ebe9129")
add(claim_id="FADE-203-20", quantity="Claim that ASML service keys lock third parties out of key calibration, optical set-up and laser-parameter "
    "work (an anonymous investor's QUESTION, not the company's answer)", item="third-party service lockout (assertion)", unit="",
    uncertainty_type="qualitative", as_of="2026-11-26", page_or_figure="investor question",
    quote="所以第三方只能做机械、流体、光路清洁简单外部维保",
    quote_en="so third parties can only do simple external maintenance: mechanical, fluid and optical-path cleaning",
    grade="D", notes=NOTE.format(n="note 203") + " D: an anonymous assertion in the investor's question. Qualitative support for the "
    "brick / calibration gate only; never graded B." + CTX.format(p="brick.*, svc.scanner.calibration.recal, OQ-002"), **ANFU)
add(claim_id="FADE-203-21", quantity="Anfu's answer: Huashengmai's light-source components substitute for OEM ones; 'the obstacle you mention "
    "does not exist'; samples with customers for validation", item="third-party light source: company denial of the lockout",
    unit="", uncertainty_type="qualitative", as_of="2026-12-01", page_or_figure="company answer", quote="不存在您提到的障碍，相关样品已送客户开展测试验证工作",
    quote_en="the obstacle you mention does not exist; related samples have been sent to customers for testing and validation",
    grade="B", notes=NOTE.format(n="note 203") + " B: interested party, unverified. The same answer says the business is still in R&D "
    "and customer validation. The light-source relief path (note 208), timing unknown." + CTX.format(p="litho.light_src.*"), **ANFU)
add(claim_id="FADE-203-22", quantity="Huashengmai (Hangzhou, founded 2024): core team from ASML and others; JV with Anfu for light-source core parts",
    item="domestic light-source relief path", unit="", uncertainty_type="qualitative", as_of="2026-07-14",
    source_title="Jiemian (界面新闻), 14 Jul 2026: Anfu Technology JV with Huashengmai", url="https://www.jiemian.com/article/14762428.html",
    date="2026-07-14", page_or_figure="article text", quote="该公司成立于2024年，核心团队来自ASML等多家国际知名企业",
    quote_en="the company was founded in 2024; its core team comes from ASML and other well-known international firms",
    source_type="news (company announcement)", grade="B", capture_id="C-4f68a1ee8b9716e2",
    notes=NOTE.format(n="note 203 / 208") + " Interested-party announcement. Relief path only, at validation stage in Dec 2026; timing unknown." +
    CTX.format(p="litho.light_src.dom_start_yr / dom_share_end"))
DNU = " DO NOT USE as a seed, value or range input (note 203): logged so nobody adopts it later."
add(claim_id="FADE-203-23", quantity="'Every six months' ASML on-site support and yield degradation 'within 12 to 18 months' without service "
    "(the writer's own gloss)", item="do-not-use: six months / 12-18 months", unit="", uncertainty_type="unsourced",
    as_of="2026-09-09", source_title="TechTimes, 9 Sep 2026: China memory giants stockpiled ASML scanners",
    url="https://www.techtimes.com/articles/327083/20260909/china-memory-giants-stockpiled-asml-scanners-servicing-ban-only-lever-left.htm",
    date="2026-09-09", page_or_figure="article text", quote="production yields at Chinese fabs would degrade within 12 to 18 months",
    source_type="news (unsourced gloss)", grade="D", capture_id="C-e31182024aff39a4",
    notes=NOTE.format(n="note 203") + " D: not attributed to the FT or any source." + DNU)
add(claim_id="FADE-203-24", quantity="'Optical calibration every six months'; an unnamed Shanghai fab with downtime +15% and failures +20% (self-media)",
    item="do-not-use: 163.com six months / +15% / +20%", unit="", uncertainty_type="unsourced", as_of="2026-03-27",
    source_title="163.com (NetEase self-media), 27 Mar 2026", url="https://c.m.163.com/news/a/KP14G33305568FD5.html", date="2026-03-27",
    page_or_figure="article text", quote="它需要每六个月进行一次精密的光学校准和关键部件更换",
    quote_en="it needs precision optical calibration and key-part replacement every six months", source_type="self-media", grade="D",
    capture_id="C-e5f2609b5706ee5c", notes=NOTE.format(n="note 203") + " D: unsourced; internally inconsistent tool counts." + DNU)
add(claim_id="FADE-203-25", quantity="A SMIC DUV whose yield fell from 98% to 82% after an ArF laser was three months overdue (self-media)",
    item="do-not-use: 163.com 98% -> 82%", unit="", uncertainty_type="unsourced", as_of="2025-10-31",
    source_title="163.com (NetEase self-media), 31 Oct 2025", url="https://www.163.com/dy/article/KD5IJDC505569OJ9.html", date="2025-10-31",
    page_or_figure="article text", quote="生产良率从98%骤降至82%", quote_en="production yield plunged from 98% to 82%",
    source_type="self-media", grade="D", capture_id="C-da2e1ee42ee93b09",
    notes=NOTE.format(n="note 203") + " D: unsourced ('1027' tools here against '1500' elsewhere)." + DNU)

# ---------------------------------------------------------------- note 204
TIM = dict(source_title="B.L.R. Timmermans, Development and application of a decision model for synchronizing condition-based maintenance "
           "at ASML (TU Eindhoven MSc thesis with ASML Customer Support, Nov 2012)", url="https://pure.tue.nl/ws/files/46920607/750547-1.pdf",
           date="2012-11", source_type="thesis", grade="A", capture_id="C-a37dbb70b661feff")
TIMN = (" Grade A- (note 204; the schema stores A-D, so A here): a thesis written inside ASML Customer Support quoting ASML's standard PM "
        "schedules, AT/XT only, data about 2008-12. PROXY ONLY for NXT (the thesis puts NXT out of scope; its 'likely' carry-over is the "
        "author's guess).")
add(claim_id="FADE-204-01", quantity="Who performs ASML's prescribed periodic PM on AT/XT systems (qualitative)", item="PM performed by customers",
    unit="", uncertainty_type="qualitative", as_of="2012", page_or_figure="section 4.1.2, p. 39",
    quote="a set of preventive maintenance actions should be performed by ASML customers",
    notes=NOTE.format(n="note 204") + TIMN + " Supports 'routine PM is fab-run' (with FADE-203-19 and Lithos) and the section 4 question." +
    CTX.format(p="service.local_cover, svc.scanner.*.recal; section 4 question"), **TIM)
for cid, per, d, h in (("FADE-204-02", "Monthly", 30, 9.13), ("FADE-204-03", "Quarterly", 91, 25.72), ("FADE-204-04", "Yearly", 365, 143.72),
                       ("FADE-204-05", "Three-yearly", 1095, 209.38)):
    add(claim_id=cid, quantity=f"AT/XT {per.lower()} periodic PM: downtime per event (interval {d} days)", item=f"AT/XT {per.lower()} PM downtime",
        value=h, unit="hour", uncertainty_type="point (average)", as_of="2012", page_or_figure="section 4.1.2 table, p. 39",
        quote=f"{per} {d} {h}", notes=NOTE.format(n="note 204") + TIMN + f" Interval {d} days." +
        CTX.format(p="litho uptime rows; elicitation seeds (rule2, the lead's)"), **TIM)
add(claim_id="FADE-204-06", quantity="AT/XT random failure rate per machine in the useful-life period (one random failure every 113 days)",
    item="AT/XT mean time between random failures", value=113, unit="day", uncertainty_type="point", as_of="2012",
    page_or_figure="section 4.1, p. 39", quote="one random failure every 113 days",
    notes=NOTE.format(n="note 204") + TIMN + " Events, not drift: on the section 4 list (D-RS-FADE-03)." +
    CTX.format(p="hard-down event rate (section 4 question)"), **TIM)
add(claim_id="FADE-204-07", quantity="Scope of the thesis: NXT and NXE out of scope", item="Timmermans scope", unit="", uncertainty_type="qualitative",
    as_of="2012", page_or_figure="chapter 1, project scope", quote="the newer product families (NXT and NXE) are out of scope",
    notes=NOTE.format(n="note 204") + TIMN, **TIM)
pm = {"m": (9.13, 12), "q": (25.72, 4), "y": (143.72, 1), "t": (209.38, 1 / 3)}
tot = round(sum(h * n for h, n in pm.values()))
add(claim_id="FADE-204-08", quantity="AT/XT scheduled PM hours per year (order of magnitude)", item="AT/XT scheduled PM per year (derived)",
    value=tot, unit="hour", uncertainty_type="order of magnitude", as_of="2012", source_title="Derivation on FADE-204-02..05 (Quinn's "
    "arithmetic, asml_pm_interval.md)", date="2026-12-06", source_type="derivation", grade="D",
    depends_on="FADE-204-02;FADE-204-03;FADE-204-04;FADE-204-05",
    derivation="9.13 x 12 + 25.72 x 4 + 143.72 + 209.38 / 3 = " + str(tot) + " h/yr; double-counts if the yearly PM absorbs that quarter's "
    "PM (the thesis does not say)", notes=NOTE.format(n="note 204") + " D-derived; an order of magnitude for AT/XT, not a measured NXT figure.")
add(claim_id="FADE-204-09", quantity="NIST PAS 5500/275D service contract: quarterly preventive-maintenance visits by the vendor (statement of work)",
    item="PAS 5500 quarterly OEM PM (research tool)", unit="", uncertainty_type="qualitative", as_of="2024-10-23",
    source_title="NIST CNST NanoFab, sources-sought NIST-SS25-01 'ASML Service Contract' (usfcr.com mirror of SAM.gov), 23 Oct 2024",
    url="https://usfcr.com/search/opportunities/?oppId=9a9ff486c24843148779d7387c8a1baf", date="2024-10-23", page_or_figure="3. SCHEDULED SERVICE",
    quote="perform quarterly preventative maintenance (PM) visits to NIST", source_type="government notice", grade="A", provenance="official",
    notes=NOTE.format(n="note 204") + " A, CONTEXT only: a low-utilisation research tool (as W1-209, UCSB, quarterly ASML PM). Same notice "
    "as W4-029 (SAM.gov)." + PENDING.format(why="usfcr.com answered HTTP 403 (C-4eb7054375b1ee80)", f="asml_pm_interval.md item 2"))
CY = dict(source_title="R. Rokitski et al. (Cymer), High reliability ArF light source for double patterning immersion lithography, Proc. SPIE "
          "7640, 76401Q (2010) (Cymer's 2010 compilation PDF)",
          url="https://www.cymer.com/wp-content/uploads/2018/12/Cymer_SPIE_AdvancedLithography_2010.pdf", date="2010",
          source_type="conference paper (vendor)", grade="A", capture_id="C-cca74d5979762f05")
CYN = (" A, OEM-run accelerated test (XLR 600ix, 90 W, on-board control loops active, gas supply assumed). The light source stays in spec "
       "across a full ~30 Bp interval: it fails by consumable end of life, not drift (section 4 list, D-RS-FADE-03).")
add(claim_id="FADE-204-10", quantity="Cymer XLR 600ix extended test: duration and pulses (about 1 year of high-utilisation operation)",
    item="ArF light-source extended test", value=30, unit="billion pulses", uncertainty_type="point", as_of="2010", page_or_figure="p. 2",
    quote="accumulating 30 billion pulses of DUV light", notes=NOTE.format(n="note 204") + CYN +
    CTX.format(p="svc.scanner_q1.light_source.drift_q, svc.scanner_q1.bandwidth.drift_q, litho.light_src.*"), **CY)
add(claim_id="FADE-204-11", quantity="Cymer extended test: wavelength error across 0 / 20 / 30 Bp against the scanner requirement",
    item="ArF wavelength stability over a service interval", value=5, high=12, unit="fm", uncertainty_type="measured (mostly within) vs spec (high)",
    as_of="2010", page_or_figure="p. 3, Figure 3", quote="is clustered mostly within ±5fm compared to a performance requirement for the scanner of ±12fm",
    notes=NOTE.format(n="note 204") + CYN + " high = the scanner requirement." +
    CTX.format(p="svc.scanner_q1.light_source.drift_q, svc.scanner_q1.bandwidth.drift_q"), **CY)
add(claim_id="FADE-204-12", quantity="Cymer extended test: dose variation across 0 / 20 / 30 Bp", item="ArF dose stability over a service interval",
    value=0.1, unit="percent", uncertainty_type="measured (mostly below)", as_of="2010", page_or_figure="p. 4, Figure 6",
    quote="Dose variation is mostly below ±0.1%", notes=NOTE.format(n="note 204") + CYN + CTX.format(p="svc.scanner_q1.dose.drift_q"), **CY)
YOO = dict(**paper("10.1117_12.2658283.pdf"), grade="A")
add(claim_id="FADE-207-01", quantity="Lens aberration on NXT:1980i / 2000i drifts slowly; lens calibration is unavoidable periodic maintenance "
    "(no magnitude, no interval)", item="lens aberration drift (qualitative)", unit="", uncertainty_type="qualitative", as_of="2023",
    page_or_figure="section 2", quote="The aberration of a lens can drift slowly over time, so a lens calibration to minimize the lens aberration is an unavoidable operation.",
    notes=NOTE.format(n="notes 204 / 207") + " A (note 207 corrects note 204's C: full text read; authors at ASML Korea). Full-text "
    "companion of RSCN-005 (abstract, B)." + CTX.format(p=LENS), **YOO)
add(claim_id="FADE-207-02", quantity="Time DRAM fabs spend winding a dedicated scanner's wafers down before a lens calibration and restoring "
    "dedication after it (NOT recalibration downtime)", item="dedication ramp around a lens calibration", unit="", uncertainty_type="qualitative",
    as_of="2023", page_or_figure="abstract", quote="Such a manipulation can take several months resulting in",
    notes=NOTE.format(n="notes 204 / 207") + " A. Corrected wording (note 207): 'several months' is the DRAM dedication ramp around a lens "
    "calibration, not the calibration's downtime. Full-text companion of RSCN-006 (abstract, B)." + CTX.format(p=LENS), **YOO)

# ---------------------------------------------------------------- note 205 (batch 1)
VO = dict(**paper("10.1117_12.848200.pdf"), grade="A")
add(claim_id="FADE-205-01", quantity="XT:1950Hi overlay variation over 1 month (both chucks, X and Y): without vs with BaseLiner control",
    item="overlay drift, loop off vs on (service intact)", value=13, low=6, unit="nm", uncertainty_type="measured (value: loop off; low: loop on)",
    as_of="2010", page_or_figure="pp. 10-11", quote="adds up to 13 nm without control and is reduced to 6 nm with control",
    notes=NOTE.format(n="note 205") + " A as a proxy." + SVC_SCOPE + CTX.format(p=DRIFT_ROWS), **VO)
add(claim_id="FADE-205-02", quantity="XT:1950Hi mean-focus range over 3 months: without vs with BaseLiner control", item="focus drift, loop off vs on "
    "(service intact)", value=29, low=12, unit="nm", uncertainty_type="measured (value: loop off; low: loop on)", as_of="2010",
    page_or_figure="p. 11", quote="The mean focus range without control as a function of time is 29 nm. With control it is reduced to 12 nm.",
    notes=NOTE.format(n="note 205") + " A as a proxy." + SVC_SCOPE + CTX.format(p=DRIFT_ROWS), **VO)
HU = dict(**paper("10.1117_12.879055__q20261206.pdf"), grade="A")
add(claim_id="FADE-205-03", quantity="TSMC 28 nm immersion scanners, overlay exposure state over 113+ days: within 2 nm (3 sigma) with feedback, "
    "within 4 nm without", item="overlay drift, loop off vs on (service intact)", value=4, low=2, unit="nm",
    uncertainty_type="measured 3 sigma (value: loop off; low: loop on)", as_of="2011", page_or_figure="pp. 3-4, Fig. 3",
    quote="Comparing to the results without correction applied, the variation of exposure state within 4 nm was reached.",
    notes=NOTE.format(n="note 205") + " A as a proxy. With correction <2 nm over more than 113 days (same page)." + SVC_SCOPE +
    CTX.format(p=DRIFT_ROWS), **HU)
add(claim_id="FADE-205-04", quantity="TSMC: mean scanner state with vs without correction (drift to 5 nm, trending up, without)",
    item="overlay mean drift, loop off", value=5, low=4, unit="nm", uncertainty_type="measured (value: loop off; low: loop on)", as_of="2011",
    page_or_figure="p. 4", quote="While without correction, the average of the scanner states did drift to 5 nm with a trending up obviously appearing.",
    notes=NOTE.format(n="note 205") + " A as a proxy." + SVC_SCOPE + CTX.format(p=DRIFT_ROWS), **HU)
add(claim_id="FADE-205-05", quantity="TSMC: mean focus stability over 1 month with vs without control", item="focus drift, loop off vs on",
    value=12, low=4, unit="nm", uncertainty_type="measured (value: loop off; low: loop on)", as_of="2011", page_or_figure="p. 7, Fig. 8(a)",
    quote="the mean focus stability is 4 nm with control, 12 nm without control", notes=NOTE.format(n="note 205") + " A as a proxy." +
    SVC_SCOPE + CTX.format(p=DRIFT_ROWS), **HU)
add(claim_id="FADE-205-06", quantity="TSMC: the large moves are events (scheduled PM set-up, sudden tool down), recovered by the control server",
    item="events, not drift (qualitative)", unit="", uncertainty_type="qualitative", as_of="2011", page_or_figure="p. 2",
    quote="The scanner exposure state may tremendously change after a scheduled Performance Maintenance (PM) setup or a sudden tool down.",
    notes=NOTE.format(n="note 205") + " A. Section 4 list (D-RS-FADE-03)." + SVC_SCOPE + CTX.format(p="the section 4 question"), **HU)
BU = dict(**paper("10.1117_12.848613.pdf"), grade="A")
add(claim_id="FADE-205-07", quantity="XT:1900Gi uncontrolled mean focus (chuck 1): stable within a 15 nm band up to week 14, then a hardware "
    "issue, recovered by FOCAL after maintenance", item="focus drift, loop off (service intact), then an event", value=15, unit="nm",
    uncertainty_type="measured band", as_of="2010", page_or_figure="Fig. 18",
    quote="For chuck 1 the scanner shows a stable performance within a focus bandwidth of 15nm up to week 14. Then a hardware-related issue led to an out-of spec situation, which was recovered by a FOCAL update after maintenance actions.",
    notes=NOTE.format(n="note 205") + " A as a proxy. Bounded drift, then an event fixed by maintenance plus recalibration (section 4 list)." +
    SVC_SCOPE + CTX.format(p=DRIFT_ROWS + "; the section 4 question"), **BU)
add(claim_id="FADE-205-08", quantity="XT:1900Gi 3 sigma mean focus stability, uncontrolled vs controlled (chuck 1 13 -> 10 nm; chuck 2 15 -> 10 nm)",
    item="focus 3 sigma, loop off vs on", value=13, low=10, high=15, unit="nm", uncertainty_type="measured (value chuck 1, high chuck 2: loop off; low: loop on)",
    as_of="2010", page_or_figure="Fig. 17 text", quote="reduction of the 3σ mean focus stability from 13nm to 10nm for chuck 1 and 15nm to 10nm for chuck 2",
    notes=NOTE.format(n="note 205") + " A as a proxy." + SVC_SCOPE + CTX.format(p=DRIFT_ROWS), **BU)
add(claim_id="FADE-205-09", quantity="GlobalFoundries: one tool's overlay drifts up to 5 nm between lots under the normal APC controller",
    item="overlay drift between lots (service intact)", value=5, unit="nm", uncertainty_type="measured (up to)", as_of="2010",
    page_or_figure="section 3.6.2, Fig. 10", quote="the second tool (Tool B) drifts up to 5nm between lots",
    notes=NOTE.format(n="note 205") + " A as a proxy." + SVC_SCOPE + CTX.format(p=DRIFT_ROWS), **BU)
HA = dict(**paper("10.1117_12.2011379__q20261206.pdf"), grade="A")
add(claim_id="FADE-205-10", quantity="Samsung: cross-scanner overlay with large scanner drift 8 nm; BaseLiner 4 nm; BaseLiner + CPE 3 nm",
    item="overlay across scanners, loop off vs on", value=8, low=3, unit="nm", uncertainty_type="measured (value: no Baseliner; low: Baseliner + CPE)",
    as_of="2013", page_or_figure="p. 2", quote="The overlay values enlarge to 8 nm when expose at different scanners assuming large scanner drift.",
    notes=NOTE.format(n="note 205") + " A as a proxy. Cross-tool, not a time series." + SVC_SCOPE + CTX.format(p=DRIFT_ROWS + ", matching rows"), **HA)

# ---------------------------------------------------------------- note 207 (batch 2)
CH = dict(**paper("10.1117_12.2258125.pdf"), grade="A")
add(claim_id="FADE-207-03", quantity="9 NXT immersion scanners: fleet mean-focus spread under standard BaseLiner 1.0 (over 50 nm) vs BMMO (within 15 nm)",
    item="fleet focus matching, standard loop vs BMMO", value=50, low=15, unit="nm", uncertainty_type="measured (value: BaseLiner 1.0, 'over'; low: BMMO, 'within')",
    as_of="2017", page_or_figure="Fig. 5 text", quote="BMMO shows an evenly distributed mean focus across all tools of within 15 nm",
    notes=NOTE.format(n="note 207") + " A as a proxy. Same sentence: 'BaseLiner 1.0 illustrates much larger distribution of mean focus over "
    "50 nm'; one scanner about 40 nm from the population. Cross-tool matching, not a time series; bears on the matching term (0.25 of "
    "~3.95 months at q16)." + SVC_SCOPE + CTX.format(p="svc.scanner_q1.matching*.drift_q"), **CH)
SA = dict(**paper("10.1117_12.2218162__q20261206.pdf"), grade="A")
add(claim_id="FADE-207-04", quantity="GlobalFoundries: drift observed on a tool whose residuals still passed the BaseLiner KPIs (qualitative)",
    item="fab-run loop alone does not guarantee product overlay", unit="", uncertainty_type="qualitative", as_of="2016",
    page_or_figure="section 2, Fig. 6", quote="Though the residuals are still low and have passed baseliner KPIs",
    notes=NOTE.format(n="note 207") + " A as a proxy; six months of Baseliner data, no drift rate. Also: 'With time, scanner overlay "
    "parameters could drift and periodic recalibration is needed'." + SVC_SCOPE + CTX.format(p=DRIFT_ROWS), **SA)
WI = dict(**paper("10.1109_ASMC.2011.5898173__q20261206.pdf"), grade="A", )
add(claim_id="FADE-207-05", quantity="IBM / GF / ASML: tools drift until a critical limit, then leave production for base calibration (the "
    "events-at-limits pattern)", item="drift-to-limit then recalibrate (structural)", unit="", uncertainty_type="qualitative", as_of="2011",
    page_or_figure="section on SPC, Fig. 1", quote="a system can be allowed to drift until the data violate some kind of critical value limit",
    notes=NOTE.format(n="note 207") + " A. Same paragraph: the tool is 'taken out of production and one or more of base calibration "
    "procedures performed'. Section 4 list (D-RS-FADE-03)." + SVC_SCOPE + CTX.format(p="the section 4 question"), **WI)

# ---------------------------------------------------------------- note 208 (Gigaphoton, vendor primary)
GVC = (" A, vendor primary (Gigaphoton). VENDOR CAVEAT: the China NXT immersion fleet runs mostly on Cymer light sources, so these are a "
       "cross-vendor check on Cymer's 7-8 months (30 Bp, W2-112), not the fleet's own number.")
LSP = "litho.light_src.* (parts layer), svc.scanner_q1.light_source.drift_q"
TO = dict(**paper("10.1117_12.2583755.pdf"), grade="A")
add(claim_id="FADE-208-01", quantity="Gigaphoton: 200 billion pulses equal 4 to 5 years at HVM (pulses-to-calendar anchor)", item="ArFi HVM years per 200 Bp "
    "(calendar anchor)", low=4, high=5, unit="year", uncertainty_type="vendor statement (range)", as_of="2021",
    page_or_figure="Summary", quote="PM optimization for 200 billion pulses period which is equal to 4 to 5 years.",
    derivation="200 / 5 = 40 to 200 / 4 = 50 Bp per year", notes=NOTE.format(n="note 208") + GVC + CTX.format(p=LSP), **TO)
add(claim_id="FADE-208-02", quantity="Gigaphoton: ArFi light-source module life targeted at a one-year cycle", item="ArFi module life target",
    value=1, unit="year", uncertainty_type="target", as_of="2021", page_or_figure="Introduction",
    quote="ArFi light source’s modules life shall be targeting to one year cycle", notes=NOTE.format(n="note 208") + GVC + CTX.format(p=LSP), **TO)
add(claim_id="FADE-208-03", quantity="Gigaphoton ArF immersion light-source availability", item="ArFi light-source availability", value=99.65,
    unit="percent", uncertainty_type="recorded", as_of="2021", page_or_figure="Motivation and background",
    quote="Gigaphoton’s ArF immersion light sources have been recorded at 99.65% availability", notes=NOTE.format(n="note 208") + GVC, **TO)
add(claim_id="FADE-208-04", quantity="Gigaphoton: running optical modules past plan shortens key-module life in the 3rd and 4th PM cycle",
    item="deferred replacement shortens module life (qualitative)", unit="", uncertainty_type="qualitative", as_of="2021",
    page_or_figure="'Optical modules maximum usage' strategy, Fig. 4",
    quote="But in the 3rd and 4th PM cycle, the key modules life is significantly shortened due to overused optical modules.",
    notes=NOTE.format(n="note 208") + GVC + " The nearest thing to a 'skip service' result: deferral costs life, a parts event." +
    CTX.format(p=LSP + "; the section 4 question"), **TO)
TS = dict(**paper("10.1117_12.2515667.pdf"), grade="A")
add(claim_id="FADE-208-05", quantity="Gigaphoton: oscillator chamber life about 30 Bp, amplifier chamber about 60 Bp (conventional operation)",
    item="ArF chamber life (oscillator; high = amplifier)", value=30, high=60, unit="billion pulses", uncertainty_type="vendor figure (about)",
    as_of="2019", page_or_figure="section on chamber lifetime", quote="In conventional operation, oscillator chamber lifetime is about 30 billion pulses and amplifier chamber lifetime is about 60 billion pulses.",
    notes=NOTE.format(n="note 208") + GVC + " Newer chambers 40 / 80 Bp, 50 Bp oscillator with the new LNM (same paper)." + CTX.format(p=LSP), **TS)
add(claim_id="FADE-208-06", quantity="Gigaphoton: downtime of a full chamber swap (oscillator and amplifier) and of an amplifier-only swap",
    item="ArF chamber swap downtime", value=8, low=2, unit="hour", uncertainty_type="vendor figure (value: both chambers; low: amplifier only)",
    as_of="2019", page_or_figure="Table 4 text", quote="Downtime when exchanging amplifier chamber is 8 hours when both oscillator and amplifier chamber is exchanged.",
    notes=NOTE.format(n="note 208") + GVC + " Amplifier only: 2 hours (same paragraph)." + CTX.format(p=LSP), **TS)
add(claim_id="FADE-208-07", quantity="Gigaphoton: total laser downtime over 180 Bp (about 4 years) on the 30 Bp cycle", item="laser downtime per 180 Bp",
    value=78, low=37, unit="hour", uncertainty_type="simulated (value: 30 Bp cycle; low: 50 Bp cycle)", as_of="2019", page_or_figure="Table 2 text",
    quote="simulation of total downtime in 180 billion pulses operation is about 78 hours", notes=NOTE.format(n="note 208") + GVC +
    " 37 h on the 50 Bp cycle (Table 4, same paper)." + CTX.format(p=LSP), **TS)
SAT = dict(**paper("10.1117_12.2551838.pdf"), grade="A")
add(claim_id="FADE-208-08", quantity="Gigaphoton: chamber end of life shows as rising gas pressure and worsening energy sigma, monitored from logs",
    item="chamber degradation signature (qualitative)", unit="", uncertainty_type="qualitative", as_of="2020", page_or_figure="Fig. 2 text",
    quote="gas pressure increases along with pulse consumption in order to be maintained target energy because output energy gradually decreases along with chamber deterioration",
    notes=NOTE.format(n="note 208") + GVC + " The consumable runs down to a predicted end of life, then a swap: an event, not open-ended drift." +
    CTX.format(p=LSP), **SAT)
lo_m, hi_m = round(30 / 50 * 12), round(40 / 40 * 12)
add(claim_id="FADE-208-09", quantity="Months of HVM until an ArFi laser's chambers reach end of life with no replacement chambers (a parts event, "
    "not drift)", item="ArFi laser chamber end of life without spares (derived)", low=7, high=12, unit="month", uncertainty_type="derived range",
    as_of="2026", source_title="Derivation on FADE-208-01 / -05 and W2-112 (Quinn's reading, note 208; main agrees)", date="2026-12-06",
    source_type="derivation", grade="D", depends_on="FADE-208-01;FADE-208-05;W2-112",
    derivation=f"oscillator 30-40 Bp at 40-50 Bp/yr = {lo_m}-{hi_m} months; Cymer's own 30 Bp = 7-8 months at HVM (W2-112); range 7-12, "
    "sooner if optics are deferred (FADE-208-04)",
    notes=NOTE.format(n="note 208") + " D-derived. A PARTS event on the section 4 list beside Cymer SPIE 2010 (FADE-204-10..12). Relief path: "
    "Huashengmai's domestic light source (FADE-203-21 / -22), at validation stage in Dec 2026, timing unknown." + GVC.replace(" A, vendor primary (Gigaphoton).", "") +
    CTX.format(p=LSP + "; the section 4 question"))

# ---------------------------------------------------------------- note 209
FE = dict(**paper("Fearing_2006_MIT_Intel_Fab23_PM.pdf"), grade="B")
FEN = (" B: primary, written inside Intel, but 2006, flash, vendors and models anonymised ('Lithography 1/2'); not ASML-specific, not "
       "immersion. Context only, on the maintenance-quality -> availability link (section 4 list); no value row, not a seed.")
add(claim_id="FADE-209-01", quantity="Intel Lithography 1: availability about 70% at Fab 23 vs about 90% at the best Intel fab (Fab X)",
    item="litho availability, weaker vs best maintenance (same company)", value=70, high=90, unit="percent", uncertainty_type="chart reading (value: F23; high: Fab X)",
    as_of="2006", page_or_figure="Figure 12, pp. 40-41", quote="Fab X has significantly higher availability and spends twice as much of their downtime on maintenance than F23.",
    notes=NOTE.format(n="note 209") + FEN + " Availability labels on the chart: about 70% (F23) and about 90% (Fab X)." +
    CTX.format(p="the section 4 question"), **FE)
add(claim_id="FADE-209-02", quantity="Intel Lithography 1 per 100 operating hours: downtime 30 h at Fab 23 (maintenance 6, repair 24) vs 10 h at "
    "Fab X (4, 6)", item="litho down hours per 100 h (F23; low = Fab X)", value=30, low=10, unit="hour", uncertainty_type="table (value: F23; low: Fab X)",
    as_of="2006", page_or_figure="table, p. 41", quote="Downtime 30 hours 10 hours Maintenance 6 hours 4 hours Repair 24 hours 6 hours",
    notes=NOTE.format(n="note 209") + FEN + " Weaker maintenance showed up mostly as unscheduled repair, not gradual drift." +
    CTX.format(p="the section 4 question"), **FE)
add(claim_id="FADE-209-03", quantity="Intel Lithography 2: availability 73% at Fab 23 vs 75% at Fab X (the gap is only 2 points)",
    item="litho availability, second tool set", value=73, high=75, unit="percent", uncertainty_type="chart labels (value: F23; high: Fab X)",
    as_of="2006", page_or_figure="Figure 14, p. 43", quote="Availability =73% Availability =75%",
    notes=NOTE.format(n="note 209") + FEN + " One tool type, one comparison; the thesis itself calls this 'identical tool availability but "
    "different maintenance v. repair ratios'.", **FE)

# ---------------------------------------------------------------- note 208 item 3: Hua Hong Wuxi (D-RS-FADE-02)
CB = "https://chinabidding.mofcom.gov.cn/bidDetail/bidding/bulletin/"
HHP = PENDING.format(why="chinabidding.mofcom.gov.cn refused connections (evkit ConnectionError, robots override logged)",
                     f="huahong_wuxi_immersion.md")
HHN = NOTE.format(n="note 208 item 3, D-RS-FADE-02") + " B: award records (official tender site). A bound, not a count; no value change."
HHC = CTX.format(p="litho_cn.vintage.2023 / .2024 (px2b's no-subtraction high end), litho.N_W0")
add(claim_id="FADE-208-10", quantity="Hua Hong Semiconductor (Wuxi) Fab 7: one 193 nm immersion scanner awarded to ASML, 2020-03-10",
    item="Hua Hong Wuxi Fab 7 ArFi award", value=1, unit="count", uncertainty_type="point (award record)", as_of="2020-03-10",
    source_title="China International Tender site, award notice 0613-204022190126/01 (Hua Hong Semiconductor (Wuxi))",
    url=CB + "202003/ff808081708c20ad0170c364b0e13ff8.html", date="2020-03-10", page_or_figure="award notice",
    quote="项目名称：193nm深紫外线浸润式扫描式光刻机", quote_en="Project: 193 nm deep-UV immersion scanning lithography tool",
    source_type="tender award record", grade="B", provenance="official", notes=HHN + HHP + HHC)
for cid, path, d in (("FADE-208-11", "202212/ff80808185248ed50185573b630c7120.html", "2022-12-28"),
                     ("FADE-208-12", "202309/ff808081870df1e9018abbada59c3ca8.html", "2023-09-22")):
    add(claim_id=cid, quantity=f"Hua Hong Semiconductor (Wuxi) Fab 7: one ASML scanner of unstated type ('光刻机'), awarded {d}",
        item="Hua Hong Wuxi Fab 7 untyped ASML scanner award", value=1, unit="count", uncertainty_type="point (award record; type not stated)",
        as_of=d, source_title="China International Tender site, award notice (Hua Hong Semiconductor (Wuxi), item '光刻机')", url=CB + path,
        date=d, page_or_figure="award notice and tender .xls", quote="光刻机", quote_en="lithography tool (type not stated)",
        source_type="tender award record", grade="B", provenance="official", notes=HHN + " Immersion or not is unknown." + HHP + HHC)
for cid, path, lot, n in (("FADE-208-13", "202309/ff808081870df1e9018abbbb59514b1d.html", "1", 3),
                          ("FADE-208-14", "202309/ff808081870df1e9018abbbf07e84f2a.html", "2", 10),
                          ("FADE-208-15", "202309/ff808081870df1e9018abbc0dd58512f.html", "3", 7)):
    add(claim_id=cid, quantity=f"Hua Hong Semiconductor Manufacturing (Wuxi) Fab 9: lot '光刻机{lot}', {n} ASML scanners of unstated type, awarded 2023-09-22",
        item="Hua Hong Wuxi Fab 9 ASML scanner lot", value=n, unit="count", uncertainty_type="point (award record; type in the unpublished chapter 8)",
        as_of="2023-09-22", source_title=f"China International Tender site, award notice 0613-234022123251/0{lot} (Hua Hong Semiconductor Manufacturing (Wuxi))",
        url=CB + path, date="2023-09-22", page_or_figure="award notice and tender .xls", quote=f"光刻机{lot}",
        quote_en=f"lithography tool {lot}", source_type="tender award record", grade="B", provenance="official",
        notes=HHN + " Specs only in chapter 8 (第八章技术规格), not published." + HHP + HHC)
add(claim_id="FADE-208-16", quantity="Hua Hong's 2023 IPO inquiry reply: its 65/55 nm processes run on lower-cost dry scanners, unlike Huali's immersion",
    item="Hua Hong 65/55 nm on dry ArF", unit="", uncertainty_type="qualitative", as_of="2023-04",
    source_title="Hua Hong Semiconductor, second-round IPO inquiry reply (cninfo), April 2023",
    url="https://dataclouds.cninfo.com.cn/sjother/ipo_data/zjh_publish/cf552878f2d011ed9ed9fa163ebe0297.pdf", date="2023-04",
    page_or_figure="question 1.1", quote="实现采用设备成本相对较低的干法光刻机进行生产",
    quote_en="achieving production on dry lithography tools of relatively low equipment cost", source_type="company filing", grade="B",
    provenance="official", capture_id="C-aca3de3a68ab3ff8",
    notes=NOTE.format(n="note 208 item 3, D-RS-FADE-02") + " B (company filing on its own process; about 65/55 nm, not Fab 9's 40 nm)." + HHC)
fab7 = (1, 3)
fab9 = (0, 3 + 10 + 7)
add(claim_id="FADE-208-17", quantity="Hua Hong Wuxi ASML immersion scanners from the public award records: Fab 7 1-3, Fab 9 0-20 (a bound)",
    item="Hua Hong Wuxi ArFi count (inferred bound)", low=fab7[0] + fab9[0], high=fab7[1] + fab9[1], unit="count", uncertainty_type="bound",
    as_of="2026-12-04", source_title="Lane FADEEV derivation on FADE-208-10..16 (Quinn's chinabidding pull, huahong_wuxi_immersion.md)",
    date="2026-12-06", source_type="derivation", grade="D", depends_on="FADE-208-10;FADE-208-11;FADE-208-12;FADE-208-13;FADE-208-14;FADE-208-15;FADE-208-16",
    derivation=f"Fab 7: 1 typed ArFi + up to 2 untyped = {fab7[0]}-{fab7[1]}; Fab 9: 0 to all of 3 + 10 + 7 = {fab9[0]}-{fab9[1]}; "
    f"combined {fab7[0] + fab9[0]}-{fab7[1] + fab9[1]}, holding only if every tool went through this tender site",
    notes=NOTE.format(n="note 208 item 3, D-RS-FADE-02") + " D: the immersion inference on untyped lots. No Hua Hong Wuxi ASML scanner tender "
    "after March 2024. Both Wuxi fabs are Chinese-owned; the 2023-24 Table 28 Jiangsu immersion imports (about 3 + 2) could be Fab 9's, "
    "which supports px2b's no-subtraction high end; it does not move a central." + HHC)

with open(ROOT / "research/FADEEV/claims_fade.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, COLS)
    w.writeheader()
    w.writerows(rows)
print(len(rows), "claims")
