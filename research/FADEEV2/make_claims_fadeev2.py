"""Lane FADEREACH (D-RS-FADE-06 item 12, 06b): writes research/FADEEV2/claims_fadeev2.csv, the evidence rows of collection FADEEV2:
Quinn's three sourcing files of 6 Dec 2026 (copied to $MATCH_COMMS_DIR/inbox/: asml_calibration_who_can_run.md, note 212;
scanner_failure_repair_data.md, note 213; fabs_without_oem_service.md, note 214) and FADE-212-01 / -02 (the bandwidth quotes,
note 212's row mapping). Grades as the files give them; an "A-" is stored as A with "A-" in the notes; a quote the file marks
"search excerpt" (note 214) goes in one grade lower with the flag in the notes; failed collapse predictions are context rows labelled
"prediction, not borne out".

Verification (the lead's standing rule, 6 Dec): a row carries capture_id only when this lane's own evkit capture of the row's URL
(research/FADEEV2/capture_log.csv, http tier) holds the quote by evkit's locator (exact or normalised; never fuzzy). Every other row
is ingested FLAGGED: its notes say "UNVERIFIED (not captured by this lane through evkit; quote as read by Quinn; awaits the
sourcing/captures_2026-12-06 manifest)". An unverified row cannot move a value or support a tier.
Run from the repository root:  <py> research/FADEEV2/make_claims_fadeev2.py"""
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from pipeline.evkit.capture import Store  # noqa: E402
from pipeline.evkit.extract import extract  # noqa: E402
from pipeline.evkit.locate import find_quote  # noqa: E402

COLS = ["claim_id", "quantity", "item", "value", "low", "high", "unit", "uncertainty_type", "as_of", "source_title", "url", "date",
        "page_or_figure", "quote", "quote_en", "source_type", "provenance", "grade", "derivation", "depends_on", "verifier_status",
        "verifier_notes", "supersedes", "notes", "capture_id", "corpus_sha256"]
STORE = Store(ROOT / "evidence/evkit/store")
CAPS = {}
for r in csv.DictReader(open(ROOT / "research/FADEEV2/capture_log.csv", encoding="utf-8")):
    try:
        res = json.loads(r["result"].strip().split("} {")[-1] if "} {" in r["result"] else r["result"].strip())
    except json.JSONDecodeError:
        continue
    if res.get("capture_id") and res.get("status") == 200:
        CAPS[r["url"]] = res["capture_id"]
PAPERS = {r["doi"]: r for r in csv.DictReader(open(ROOT / "raw/manifests/papers.csv", encoding="utf-8"))}

N212 = "Lane FADEREACH, D-RS-FADE-06 (note 212; Quinn's asml_calibration_who_can_run.md {s})."
N213 = "Lane FADEREACH, D-RS-FADE-06 (note 213; Quinn's scanner_failure_repair_data.md {s})."
N214 = "Lane FADEREACH, D-RS-FADE-06 (note 214; Quinn's fabs_without_oem_service.md {s})."
CTX = " Context only for {p}: not on the row's basis; cannot narrow a range or move a central under CONVENTIONS section 2(a)."
UNV = (" UNVERIFIED (not captured by this lane through evkit, or the capture does not hold the quote by evkit's locator; quote as read "
       "by Quinn; awaits the sourcing/captures_2026-12-06 manifest): cannot move a value or support a tier.")
EXC = " SEARCH EXCERPT (the page itself was not opened by Quinn): one grade below the file's."
LOWER = " LOWER BOUND on fragility for NXT immersion scanners (note 214): no case is an immersion-scanner service cut; no scanner row moves on it."
PRED = " PREDICTION, NOT BORNE OUT (note 214): a forecast of collapse the record since has not shown."
TIER_F = "svc.scanner_q1.reach_F.* (tier F, fab-run calibrations)"
TIER_O = "svc.scanner_q1.reach_O.* (tier O, ASML-gated calibrations)"
rows = []
stats = {"verified": 0, "unverified": 0, "corpus": 0}


def add(**k):
    r = {c: "" for c in COLS}
    r.update(verifier_status="unverified", provenance="independent")
    r.update({a: str(b) for a, b in k.items()})
    if not r["corpus_sha256"] and not r["capture_id"]:
        cid = CAPS.get(r["url"])
        ok = False
        if cid and r["quote"] and STORE.has(cid):
            cap = STORE.load(cid)
            qm = find_quote(extract(STORE.payload(cap), cap.content_type, cap.final_url), r["quote"])
            ok = qm.status in ("exact", "normalised")
        if ok:
            r["capture_id"] = cid
            r["notes"] += f" evkit capture {cid} (this lane, http tier)."
            stats["verified"] += 1
        else:
            r["notes"] += UNV
            stats["unverified"] += 1
    elif r["corpus_sha256"]:
        stats["corpus"] += 1
    rows.append(r)


def paper(doi):
    p = PAPERS[doi]
    return dict(corpus_sha256=p["sha256"], url=p["url"], date=p["year"])


# ------------------------------------------------------------------------------------------------ note 212: bandwidth (FADE-212-01/02)
ROK = dict(source_title="R. Rokitski et al. (Cymer), High reliability ArF light source for double patterning immersion lithography, Proc. "
           "SPIE 7640, 76401Q (2010) (Cymer's 2010 compilation PDF)",
           url="https://www.cymer.com/wp-content/uploads/2018/12/Cymer_SPIE_AdvancedLithography_2010.pdf", date="2010",
           source_type="conference paper (vendor)", provenance="official", grade="A")
BW = ("svc.scanner_q1.bandwidth.drift_q (china.reach.held under fade_form reach), litho.light_src.* (the chamber's end of life, "
      "parts layer)")
add(claim_id="FADE-212-01", quantity="Cymer XLR 600ix extended test: laser bandwidth across 0 / 20 / 30 Bp (about 1 year of high-utilisation "
    "operation): target unchanged at 300 fm, variation mostly within 25 fm", item="ArF bandwidth stability over a chamber interval",
    value=25, high=25, unit="fm", uncertainty_type="measured (mostly within)", as_of="2010", page_or_figure="Figure 5 caption",
    quote="bandwidth variation is mostly within 25fm",
    notes=N212.format(s="row mapping, bandwidth") + " A (OEM-run accelerated test, on-board control loops active, gas supply assumed). "
    "Bandwidth is held by the laser's own on-board control through a full chamber interval; it ends with the chamber's end of life "
    "(a consumable in the parts layer), not by a drift a calibration removes. Supports 'bandwidth not read' under fade_form reach." +
    " Bears on: " + BW + ".", **ROK)
add(claim_id="FADE-212-02", quantity="TSMC with Cymer: the laser's Gas Lifetime eXtension (GLX) control stabilises bandwidth by adjusting "
    "the F2 gas concentration (an on-board laser function)", item="ArF bandwidth control mechanism (qualitative)", unit="",
    uncertainty_type="qualitative", as_of="2008", source_title="R. C. Peng et al. (TSMC; Cymer), CD control enhancement by laser bandwidth "
    "stabilization for advanced lithography application, Proc. SPIE 7140, 714041 (2008) (private copy, licensed full text)",
    page_or_figure="abstract", quote="The LASER bandwidth variation was stabilized by changing laser F2 gas concentration",
    source_type="conference paper", provenance="independent", grade="A",
    notes=N212.format(s="row mapping, bandwidth") + " A (fab-authored with the laser vendor). Without GLX, bandwidth drifts over a gas fill "
    "('variability in voltage and bandwidth due to the frequent gas refills'); the correction is the laser's own control with a gas "
    "supply, not an ASML calibration. With FADE-212-01: bandwidth is not read under reach (held). Bears on: " + BW + ".",
    **paper("10.1117/12.804616"))

# ------------------------------------------------------------------------------------------------ note 212: calibration access
TIM = dict(source_title="B.L.R. Timmermans, Development and application of a decision model for synchronizing condition-based maintenance "
           "at ASML, TU/e MSc thesis, Nov 2012", url="https://pure.tue.nl/ws/files/46920607/750547-1.pdf", date="2012-11",
           source_type="thesis", provenance="official", grade="A")
TIMN = " Grade A- (ASML Customer Service case study; the schema stores A-D, so A here); AT/XT 2008-12, a proxy for NXT."
add(claim_id="FADE-212-03", quantity="Who performs ASML's prescribed PM on AT/XT, and what it holds: minor adjustments and calibrations",
    item="routine PM calibrations: customer's responsibility (qualitative)", unit="", uncertainty_type="qualitative", as_of="2012",
    page_or_figure="p. 8, section 1.3.6", quote="The actions include mostly minor adjustments, calibrations, cleaning, measuring, and inspections",
    notes=N212.format(s="section 1") + TIMN + " Tier F evidence." + CTX.format(p=TIER_F), **TIM)
add(claim_id="FADE-212-04", quantity="A PM action is a 'simple' recalibration of the component (AT/XT)", item="PM = simple recalibration "
    "(qualitative)", unit="", uncertainty_type="qualitative", as_of="2012", page_or_figure="p. 40",
    quote="a PM action consists of a", notes=N212.format(s="section 1") + TIMN + " Full sentence per the file: \"a PM action consists of a "
    "'simple' recalibration of this component\". Tier F evidence." + CTX.format(p=TIER_F), **TIM)
LW = dict(source_title="Lithos Graphein, 'The Lithography War' (lithowar.com, Nov 2026)", url="https://lithowar.com/lithography-war/",
          date="2026-11", source_type="blog / expert essay", grade="C")
LWN = " C: pseudonymous practitioner; SAME SOURCE KEY as the Lithos interview (T-b6af7911ac, XLG-*), never a second source beside it."
add(claim_id="FADE-212-05", quantity="LithoWar: major fabs, including those in China, do routine PM with their own staff", item="routine PM "
    "in-house at major fabs (qualitative)", unit="", uncertainty_type="qualitative", as_of="2026-11", page_or_figure="article text",
    quote="For the major fabs, including those inside China, their own staff do this work, because it's much cheaper than paying ASML.",
    notes=N212.format(s="section 1") + LWN + CTX.format(p=TIER_F), **LW)
add(claim_id="FADE-212-06", quantity="LithoWar: the fab on its own can keep the machines running", item="fab self-sufficiency (qualitative)",
    unit="", uncertainty_type="qualitative", as_of="2026-11", page_or_figure="article text",
    quote="The fab on its own can keep these machines running and they know how to prevent them from breaking.",
    notes=N212.format(s="section 1") + LWN + CTX.format(p=TIER_F), **LW)
ZP = dict(source_type="job advertisement (fab)", provenance="official", grade="A", as_of="2026", date="2026")
add(claim_id="FADE-212-07", quantity="SMIC litho equipment engineer (J11632): installation, commissioning and preventive maintenance in-house",
    item="SMIC in-house scanner PM (qualitative)", unit="", uncertainty_type="qualitative", page_or_figure="job description",
    source_title="SMIC job ad 光刻设备工程师 (J11632), Beijing (zhaopin)", url="https://www.zhaopin.com/jobdetail/CC000439650J40539012607.htm",
    quote="负责光刻设备（光刻机）安装调试与预防保养", quote_en="responsible for installation/commissioning and preventive maintenance of lithography tools",
    notes=N212.format(s="section 1") + " A (the company's own ad)." + CTX.format(p=TIER_F), **ZP)
add(claim_id="FADE-212-08", quantity="SMIC equipment engineer, litho (J10227): installation, daily PM and maintenance in-house",
    item="SMIC in-house scanner PM (qualitative)", unit="", uncertainty_type="qualitative", page_or_figure="job description",
    source_title="SMIC job ad 设备工程师-光刻设备 (J10227) (smics.zhiye.com)",
    url="https://smics.zhiye.com/socialxq?c=&jc=1&jobId=390609967&ky=&p=1%5E-1%2C3%5E-1", quote="负责机台的安装，日常预防保养及维护",
    quote_en="responsible for tool installation, daily preventive maintenance and upkeep",
    notes=N212.format(s="section 1") + " A (the company's own ad)." + CTX.format(p=TIER_F), **ZP)
LP = dict(source_title="Headhunter ad, '光刻 Scanner 设备工程师', Shanghai, unnamed 12-inch foundry (liepin)",
          url="https://www.liepin.com/a/78484389.shtml", date="2026", as_of="2026", source_type="job advertisement (headhunter)", grade="B")
add(claim_id="FADE-212-09", quantity="Fab-side scanner PM duties: lens cleaning, optical-path calibration, wafer-stage accuracy calibration, "
    "laser module replacement", item="fab-run scanner PM calibrations (qualitative)", unit="", uncertainty_type="qualitative",
    page_or_figure="job description", quote="完成镜头清洁、光路校准、工件台精度标定、激光模块更换、真空检漏、耗材更换等标准 PM 作业",
    quote_en="completing standard PM work such as lens cleaning, optical-path calibration, wafer-stage accuracy calibration, laser module "
    "replacement, vacuum leak checks and consumable replacement",
    notes=N212.format(s="sections 1, 6, 7") + " B (unnamed client; mixes ASML, Nikon, KrF and i-line tools)." + CTX.format(p=TIER_F), **LP)
add(claim_id="FADE-212-10", quantity="Fab-side periodic calibration of overlay, CD, focus and exposure energy", item="fab-run overlay / focus / "
    "dose calibration (qualitative)", unit="", uncertainty_type="qualitative", page_or_figure="job description",
    quote="定期完成 Overlay、CD、Focus、曝光能量等关键光学参数校准", quote_en="periodically complete calibration of key optical parameters "
    "such as overlay, CD, focus and exposure energy",
    notes=N212.format(s="section 5") + " B." + CTX.format(p=TIER_F), **LP)
add(claim_id="FADE-212-11", quantity="The same ad: the OEM handles major hardware failures, version upgrades and firmware updates",
    item="OEM-run major repairs and upgrades (qualitative)", unit="", uncertainty_type="qualitative", page_or_figure="job description",
    quote="长期对接 ASML、尼康原厂技术支持，处理设备重大硬件故障、版本升级、固件更新",
    quote_en="liaise long-term with ASML/Nikon OEM support to handle major hardware failures, version upgrades and firmware updates",
    notes=N212.format(s="section 1") + " B. Tier O evidence (major repair and software are OEM-run)." + CTX.format(p=TIER_O), **LP)
AJ = dict(source_type="job advertisement (OEM)", provenance="official", grade="A", as_of="2026", date="2026")
add(claim_id="FADE-212-12", quantity="ASML Shanghai customer support engineer: trains customers in routine maintenance",
    item="ASML trains customers in routine maintenance (qualitative)", unit="", uncertainty_type="qualitative", page_or_figure="job description",
    source_title="ASML job ad, Customer Support Engineer (Scanner), Shanghai (J00284542)",
    url="https://www.asml.com/en/careers/find-your-job/customer-support-engineer-scanner---j00284542",
    quote="Train customers in use and routine maintenance of equipment.", notes=N212.format(s="section 1") + CTX.format(p=TIER_F), **AJ)
add(claim_id="FADE-212-13", quantity="ASML FSE (Samsung DUV, Austin): installation, qualification, repair and maintenance, with transfer of "
    "knowledge to the customer", item="ASML FSE role (qualitative)", unit="", uncertainty_type="qualitative", page_or_figure="job description",
    source_title="ASML job ad, Field Service Engineer - Samsung DUV, Austin (J-00355084)",
    url="https://asml.wd3.myworkdayjobs.com/en-US/ASMLEXT1/job/Field-Service-Engineer---Samsung-DUV_J-00355084",
    quote="responsible for the necessary transfer of knowledge to the customer",
    notes=N212.format(s="section 1") + CTX.format(p=TIER_F), **AJ)
add(claim_id="FADE-212-14", quantity="ASML Taichung DUV FSE: executes PM and upgrades (at some fabs ASML does the PM)", item="ASML-run PM at "
    "some fabs (qualitative)", unit="", uncertainty_type="qualitative", page_or_figure="job description",
    source_title="ASML job ad, CS DUV Field Service Engineer, Taichung (J00341278)",
    url="https://www.asml.com/en/careers/find-your-job/cs-duv-field-service-engineer-taichung-j00341278",
    quote="Execute preventive maintenance (PM) and system upgrades according to standard procedures",
    notes=N212.format(s="section 1") + " Counter-evidence for tier F 'all' at every fab: who runs PM varies by contract." +
    CTX.format(p=TIER_F), **AJ)
add(claim_id="FADE-212-15", quantity="TSMC Washington equipment engineer (photo): plans and performs PM with the technician team",
    item="fab-run PM (qualitative)", unit="", uncertainty_type="qualitative", page_or_figure="job description",
    source_title="TSMC Washington job ad, Equipment Engineer - Photo (tealhq)",
    url="https://www.tealhq.com/job/equipment-engineer-photo_7ea1a574a88b0100e72e87c94e43166bada36",
    quote="Plan and perform preventative maintenance of eqp. with technician team", notes=N212.format(s="section 1") + CTX.format(p=TIER_F), **ZP)
add(claim_id="FADE-212-16", quantity="Micron Taiwan EUV: the engineer coordinates ASML performing PM (counter-example)",
    item="ASML-run PM at some fabs (qualitative)", unit="", uncertainty_type="qualitative", page_or_figure="job description (aggregator summary)",
    source_title="Micron Taiwan, Engineer, EUV Equipment (watchjobs.net aggregator)",
    url="https://watchjobs.net/zh/explore/job/c1235-43128426/ENGINEER-EUV-EQUIPMENT-%E7%BE%8E%E5%85%89%E7%A7%91%E6%8A%80",
    quote="协调ASML供应商执行指定机台的预防性维护", quote_en="coordinate the ASML supplier to perform PM on designated tools",
    source_type="job advertisement (aggregator)", grade="B", as_of="2026", date="2026",
    notes=N212.format(s="section 1") + " B (aggregator summary). EUV, a counter-example." + CTX.format(p=TIER_F))
SPIE_ABS = dict(source_type="conference paper (abstract)", grade="A", provenance="independent")
add(claim_id="FADE-212-17", quantity="Lens aberration measurement hardware (ILIAS) is integrated in the scanner", item="on-tool lens "
    "metrology (qualitative)", unit="", uncertainty_type="qualitative", as_of="2004", date="2004", page_or_figure="abstract",
    source_title="M. van de Kerkhof et al., Full optical column characterization of DUV lithographic projection tools, SPIE 2004",
    url="https://doi.org/10.1117/12.536331", quote="The phase measurement interferometer hardware (ILIAS: Integrated Lens Interferometer At "
    "Scanner) integrated into high-NA ArF lithographic projection tools", notes=N212.format(s="section 2") + CTX.format(p=TIER_O), **SPIE_ABS)
add(claim_id="FADE-212-18", quantity="On-scanner distortion control is in the scanner software; an external interface enables machine-to-"
    "machine matching", item="on-scanner lens and matching control (qualitative)", unit="", uncertainty_type="qualitative", as_of="2022",
    date="2022", page_or_figure="abstract", source_title="F. Klinkhamer et al., On-scanner high-spatial-frequency overlay control using a "
    "distortion manipulator, SPIE 2022", url="https://doi.org/10.1117/12.2614031",
    quote="an external scanner overlay optimization interface is made available that enables machine-to-machine matching",
    notes=N212.format(s="sections 2, 4") + " Matching runs through an external interface (tier F)." + CTX.format(p=TIER_F), **SPIE_ABS)
add(claim_id="FADE-212-19", quantity="Lens calibration is one of the most important periodic scanner maintenance processes (ASML Korea "
    "authors; CLM lens model)", item="lens calibration as periodic maintenance (qualitative)", unit="", uncertainty_type="qualitative",
    as_of="2023", date="2023", page_or_figure="abstract", source_title="J.-D. Yoo et al. (ASML Korea), Wafer in process impact simulation "
    "caused by lens calibration, SPIE 12496 (2023)", url="https://doi.org/10.1117/12.2658283",
    quote="lens calibration, one of the most important scanner maintenance processes",
    notes=N212.format(s="section 2 and main's addendum") + " A on the tooling (ASML's calibration lens model and lens emulator); who runs it "
    "is an inference at C. Tier O evidence (lens set-up ASML-gated, unresolved)." + CTX.format(p=TIER_O), **SPIE_ABS)
add(claim_id="FADE-212-20", quantity="Each lens model is calibrated per machine (ASML set-up patent)", item="per-machine lens calibration "
    "(qualitative)", unit="", uncertainty_type="qualitative", as_of="2025", date="2025", page_or_figure="[0007]",
    source_title="EP 4 564 096 A1, Method of setting up of a lithography apparatus (ASML), 2025",
    url="https://data.epo.org/publication-server/rest/v1.2/patents/EP4564096NWA1/document.html",
    quote="each lens model should be individually calibrated", source_type="patent", provenance="official", grade="A",
    notes=N212.format(s="section 2") + " Does not say who performs the set-up." + CTX.format(p=TIER_O))
add(claim_id="FADE-212-21", quantity="Claim that key calibrations, optical-path calibration and laser parameters need OEM key unlock "
    "(the company denies it)", item="service-key claim (qualitative)", unit="", uncertainty_type="qualitative", as_of="2026", date="2026",
    page_or_figure="investor Q&A", source_title="Anfu investor Q&A (jinguxun)", url="https://www.jinguxun.com/article/news/11166379",
    quote="关键校准、光路标定、激光器参数等操作都需要原厂授权密钥解锁", quote_en="key calibrations, optical-path calibration and laser parameters "
    "need OEM authorisation-key unlock", source_type="investor Q&A (anonymous question)", grade="D",
    notes=N212.format(s="sections 2, 7") + " D (anonymous investor's assertion; the company answers 不存在您提到的障碍)." + CTX.format(p=TIER_O))
add(claim_id="FADE-212-22", quantity="ASML text (2018 job ad, reposted): field service recovery is a complex set of calibration tests, the "
    "same procedure used in the ASML factory", item="post-repair recovery by ASML FSEs (qualitative)", unit="", uncertainty_type="qualitative",
    as_of="2018", date="2018-05", page_or_figure="job ad text (repost)", source_title="ASML job ad 'Java Architect server based solutions' "
    "(2018, reposted on a jobs blog)", url="https://allplacement-papers.blogspot.com/2018/05/java-architect-server-based-solutions.html",
    quote="recovery, is the process in which a complex set of calibration tests is executed on the equipment to bring the performance back "
    "to specification", source_type="job advertisement (OEM, repost)", grade="C",
    notes=N212.format(s="section 3") + " B/C in the file (an ASML text seen only as a repost): stored C. Tier O evidence." + CTX.format(p=TIER_O))
add(claim_id="FADE-212-23", quantity="ASML calibration software: calibrate / measure / diagnose (CPD) applications on the machine's central "
    "host", item="ASML CPD calibration software (qualitative)", unit="", uncertainty_type="qualitative", as_of="2021", date="2021",
    page_or_figure="slide 8", source_title="ASML / Motar, Model-driven production software development for calibration at ASML, MATLAB "
    "Expo 2021 (Public, approved by ASML TPB)",
    url="https://www.mathworks.com/content/dam/mathworks/mathworks-dot-com/images/responsive/supporting/events/matlab-expo-2021/proceedings/matlab-expo-2021-model-driven-production-software-development-for-calibration-at-asml-edt.pdf",
    quote="CPDs on machine's central host", source_type="presentation (OEM)", provenance="official", grade="A",
    notes=N212.format(s="section 3") + " Does not say whether customers can launch CPDs." + CTX.format(p=TIER_O))
add(claim_id="FADE-212-24", quantity="Unsourced claim that ASML interlocks erase calibration matrices restorable only with proprietary keys",
    item="key-lock claim (qualitative)", unit="", uncertainty_type="qualitative", as_of="2026", date="2026", page_or_figure="article text",
    source_title="globeinteldesk.com, China DUV lithography mass production reality (unsourced)",
    url="https://globeinteldesk.com/china-duv-lithography-mass-production-reality-asml-gap/",
    quote="erasing calibration matrices that can only be restored using proprietary cryptographic keys", source_type="web article (unsourced)",
    grade="D", notes=N212.format(s="section 3") + " D (no source)." + CTX.format(p=TIER_O))
add(claim_id="FADE-212-25", quantity="Fab job ad (GalaxyCore, Shanghai): tool commissioning and matching, periodic maintenance in-house",
    item="fab-run matching (qualitative)", unit="", uncertainty_type="qualitative", as_of="2026", date="2026", page_or_figure="job description",
    source_title="格科半导体 (GalaxyCore), Litho Scanner 设备工程师, Shanghai (bebee)", url="https://bebee.com/cn/jobs/litho-scanner--ss-cn-1wqbdnb",
    quote="设备调试和matching", quote_en="tool commissioning and matching", source_type="job advertisement (fab)", provenance="official", grade="A",
    notes=N212.format(s="section 4") + CTX.format(p=TIER_F))
add(claim_id="FADE-212-26", quantity="US fab ad (Insight Global, Austin): start-up / baselining of new XT scanners and tool-to-tool matching",
    item="fab-run baselining and matching (qualitative)", unit="", uncertainty_type="qualitative", as_of="2026", date="2026",
    page_or_figure="job description", source_title="Insight Global ad for a US fab, Photolithography Process Engineer, Austin (usnlx)",
    url="https://veterans.usnlx.com/austin-tx/photolithography-process-engineer/2807317DFE51493AA2F59E89CC7E7E68/job/",
    quote="Conduct startup/baselining activities on new ASML Twinscan XT Scanner installations.", source_type="job advertisement (agency)",
    grade="B", notes=N212.format(s="section 4") + CTX.format(p=TIER_F))
add(claim_id="FADE-212-27", quantity="Micron and ASML co-authored scanner matching (XT:1900i to NXT:1950i with FlexRay)", item="joint "
    "fab-OEM matching (qualitative)", unit="", uncertainty_type="qualitative", as_of="2013", date="2013", page_or_figure="abstract",
    source_title="Y. He et al. (Micron, ASML), A study on the automation of scanner matching, SPIE 2013", url="https://doi.org/10.1117/12.2014402",
    quote="we matched an ASML XT:1900i using a DOE to an ASML NXT:1950i scanner using FlexRay",
    notes=N212.format(s="section 4") + " A (abstract); a joint activity." + CTX.format(p=TIER_F), **SPIE_ABS)
add(claim_id="FADE-212-28", quantity="ASML matching patent derives matching from recurrent stability-control monitoring data",
    item="matching from monitor-wafer data (qualitative)", unit="", uncertainty_type="qualitative", as_of="2025", date="2025",
    page_or_figure="claims / description", source_title="US 12,306,545, Determining lithographic matching performance (ASML)",
    url="https://patents.us/US12306545", quote="recurrent monitoring for stability control", source_type="patent", provenance="official",
    grade="A", notes=N212.format(s="section 4") + CTX.format(p=TIER_F))
GP = dict(source_title="US 2011/0205520 A1 (ASML), scanner stability module (Google Patents)",
          url="https://patents.google.com/patent/US20110205520A1/en", date="2011", as_of="2011", source_type="patent", provenance="official",
          grade="A", unit="", uncertainty_type="qualitative", page_or_figure="description")
add(claim_id="FADE-212-29", quantity="Scanner stability module drives the system to a pre-defined baseline", item="BaseLiner-type drift "
    "correction (qualitative)", quote="the scanner stability module automatically drives the system towards a pre-defined baseline",
    notes=N212.format(s="section 5") + " Tier F evidence (fab-run drift correction with ASML-licensed applications and monitor wafers)." +
    CTX.format(p=TIER_F + "; svc.scanner_q1.coupling.*"), **GP)
add(claim_id="FADE-212-30", quantity="Monitor wafers are exposed in lot operations with production-like settings", item="monitor wafers "
    "(qualitative)", quote="scanner stability module monitor wafers are exposed in lot operations",
    notes=N212.format(s="section 5") + CTX.format(p=TIER_F + "; svc.scanner_q1.coupling.*"), **GP)
add(claim_id="FADE-212-31", quantity="Focus monitoring and control on NXT immersion with DBF metrology, BaseLiner run periodically",
    item="fab-run focus monitoring (qualitative)", unit="", uncertainty_type="qualitative", as_of="2017", date="2017", page_or_figure="abstract",
    source_title="Enhanced methodology of focus control and monitoring on scanner tool, SPIE 2017", url="https://doi.org/10.1117/12.2258125",
    quote="Current scanner tool health monitoring methods include running BaseLiner to ensure proper tool stability on a periodic basis",
    notes=N212.format(s="section 5") + CTX.format(p=TIER_F), **SPIE_ABS)
add(claim_id="FADE-212-32", quantity="ASML service revenue: a service contract for scanner and laser, service on optics, relocations",
    item="ASML service scope (qualitative)", unit="", uncertainty_type="qualitative", as_of="2021-09-29", date="2021-09-29",
    page_or_figure="slide 5", source_title="W. Allan (ASML EVP Customer Support), Installed Base Management Opportunity, ASML Investor Day 2021",
    url="https://edge.sitecorecloud.io/asmlnetherlaaea-asmlcom-prd-5369/media/project/asmlcom/asmlcom/asml/files/investors/investor-days/2021/asml-investor-day-2021_installed-base--service-strategy---wayne-allan.pdf",
    quote="Service contract for scanner and laser", source_type="investor presentation (OEM)", provenance="official", grade="A",
    notes=N212.format(s="sections 7, 8") + " Tier O evidence (optics and laser set-up under ASML service)." + CTX.format(p=TIER_O))
add(claim_id="FADE-212-33", quantity="ASML improvement levers: automated recovery / calibration after maintenance; recoveries after part swap",
    item="post-swap recovery ASML-run (qualitative)", unit="", uncertainty_type="qualitative", as_of="2021-09-29", date="2021-09-29",
    page_or_figure="slide 14", source_title="W. Allan, ASML Investor Day 2021 (as FADE-212-32)",
    url="https://edge.sitecorecloud.io/asmlnetherlaaea-asmlcom-prd-5369/media/project/asmlcom/asmlcom/asml/files/investors/investor-days/2021/asml-investor-day-2021_installed-base--service-strategy---wayne-allan.pdf",
    quote="Automated recovery / calibration of systems after maintenance", source_type="investor presentation (OEM)", provenance="official",
    grade="A", notes=N212.format(s="section 8") + " Tier O evidence." + CTX.format(p=TIER_O))
add(claim_id="FADE-212-34", quantity="Cymer FSE (LinkedIn): maintains and calibrates DUV and EUV light sources", item="light-source service "
    "by Cymer (qualitative)", unit="", uncertainty_type="qualitative", as_of="2026", date="2026", page_or_figure="profile",
    source_title="LinkedIn profile, Cymer field service engineer, Hillsboro", url="https://linkedin.com/in/daniel-s-babcock",
    quote="Maintain and calibrate DUV and EUV light source for ASML and Nikon lithography scanners.", source_type="self-written profile",
    grade="C", notes=N212.format(s="section 7") + " C." + CTX.format(p="litho.light_src.*"))
add(claim_id="FADE-212-35", quantity="NIST PAS 5500 sole-source notice: vendor's factory-trained personnel, ASML training, special tooling",
    item="ASML-only special tooling for service (qualitative)", unit="", uncertainty_type="qualitative", as_of="2024-10", date="2024-10",
    page_or_figure="statement of work", source_title="NIST CNST sole-source notice NIST-SS25-01, ASML PAS 5500/275D service (matchawards mirror)",
    url="https://matchawards.com/national_institute_of_standards_and_technology/posts/113360876048391260",
    quote="Engineers shall have access to any special tooling required when performing service and repair to system.",
    source_type="government notice", provenance="official", grade="A",
    notes=N212.format(s="section 8") + " A, but an old stepper at a lab with no in-house tool staff. Tier O evidence." + CTX.format(p=TIER_O))
add(claim_id="FADE-212-36", quantity="LithoWar: unplanned work escalates from the local ASML team to the regional office to Veldhoven",
    item="escalation path (qualitative)", unit="", uncertainty_type="qualitative", as_of="2026-11", page_or_figure="article text",
    quote="If they can't fix it, it's escalated to ASML's regional office in China,",
    notes=N212.format(s="section 8") + LWN + " Tier O evidence." + CTX.format(p=TIER_O), **LW)
add(claim_id="FADE-212-37", quantity="Anecdote: a Chinese fab disassembled a DUV tool and needed ASML to recover it (single unnamed source)",
    item="disassembly anecdote (qualitative)", unit="", uncertainty_type="qualitative", as_of="2025-10-25", date="2025-10-25",
    page_or_figure="article text", source_title="Asia Times, 25 Oct 2025, China reportedly caught reverse engineering ASML's DUV lithography",
    url="https://asiatimes.com/2025/10/china-reportedly-caught-reverse-engineering-asmls-duv-lithography/",
    quote="ASML sent some techs. They discovered that the Chinese broke the machine when they disassembled it and tried to put it back together.",
    source_type="news (single unnamed source)", grade="D", notes=N212.format(s="section 8") + " D." + CTX.format(p=TIER_O))
add(claim_id="FADE-212-38", quantity="Dutch government: servicing in the form of parts, software and technology exports is licensable, "
    "extended to older types from 7 Sep 2024", item="servicing export licence (qualitative)", unit="", uncertainty_type="qualitative",
    as_of="2024-10-04", date="2024-10-04", page_or_figure="answers to parliamentary questions (Dassen), BZ2405706",
    source_title="Dutch government, answers to parliamentary questions on spare-part export licences for ASML machines, 4 Oct 2024",
    url="https://open.overheid.nl/documenten/4704f2d5-0021-4d5f-9227-5173aee37e04/file",
    quote="De uitvoer van dienstverlening, in de vorm van uitvoer van speciaal ontworpen onderdelen, software en technologie voor deze "
    "apparatuur, wordt daarmee ook gecontroleerd.", quote_en="The export of services, in the form of exports of specially designed parts, "
    "software and technology for this equipment, is thereby also controlled.", source_type="government document", provenance="official",
    grade="A", notes=N212.format(s="section 9") + " Software updates and feature keys are ASML-only." + CTX.format(p=TIER_O))
add(claim_id="FADE-212-39", quantity="Reuters: ASML needs a licence to supply spare parts and software updates to Chinese customers' "
    "restricted tools", item="servicing licence (qualitative)", unit="", uncertainty_type="qualitative", as_of="2024-09-10", date="2024-09-10",
    page_or_figure="article text", source_title="Reuters, 10 Sep 2024, ASML needs licence to service some equipment in China",
    url="https://www.reuters.com/technology/asml-needs-licence-service-some-equipment-china-dutch-government-says-2024-09-10/",
    quote="ASML needs a licence to provide spare parts and software updates", source_type="news", grade="B",
    notes=N212.format(s="section 9") + CTX.format(p=TIER_O))
add(claim_id="FADE-212-40", quantity="LithoWar: scanner software licensed to one site; features unlocked with ASML software keys",
    item="software keys for features (qualitative)", unit="", uncertainty_type="qualitative", as_of="2026-11", page_or_figure="article text",
    quote="features are unlocked with ASML software keys", notes=N212.format(s="section 9") + LWN + " About features, not calibrations." +
    CTX.format(p=TIER_O), **LW)
add(claim_id="FADE-212-41", quantity="UCSB Nanofab: ASML troubleshooting and calibration information held under ASML legal restrictions",
    item="calibration procedures held by users under confidentiality (qualitative)", unit="", uncertainty_type="qualitative", as_of="2026",
    date="2026", page_or_figure="wiki page", source_title="UCSB Nanofab wiki, ASML Stepper 3 Error Recovery, Troubleshooting and Calibration",
    url="https://wiki.nanofab.ucsb.edu/wiki/ASML_Stepper_3_Error_Recovery,_Troubleshooting_and_Calibration",
    quote="Due to ASML Legal restrictions, all ASML troubleshooting info has been moved to this document", source_type="university wiki",
    provenance="official", grade="A", notes=N212.format(s="section 9") + " A, weak (PAS 5500 at a university)." + CTX.format(p=TIER_F))
add(claim_id="FADE-212-42", quantity="ASML CEO (Semafor, 16 Nov 2026, translated transcript): someone else with a different name tag will "
    "continue serving the system a minute after ASML leaves", item="servicer substitution (interested party)", unit="",
    uncertainty_type="qualitative", as_of="2026-11-16", date="2026-11-16", page_or_figure="translated transcript",
    source_title="Coinlive (JinseFinance translation) of C. Fouquet at Semafor, 16 Nov 2026",
    url="https://www.coinlive.com/news/asml-ceo-one-minute-after-withdrawing-from-the-chinese-factory",
    quote="someone else will be there with a different name tag and continue serving the system a minute after we leave",
    source_type="news (retranslated transcript)", provenance="official", grade="D",
    notes=N212.format(s="section 10") + " The file grades it B as attribution; under main's F-2 ruling (D-RS-FADE-05) an interested party's "
    "unevidenced claim is D; retranslated from Chinese, verify against the video before quoting verbatim. The tier-O 'half' reading "
    "(ex-ASML staff at a domestic servicer) cites it as context." + CTX.format(p=TIER_O + "; service.local_cover"))
add(claim_id="FADE-212-43", quantity="CNAS: ASML DUVi tools need maintenance only ASML can provide, about every six months (unnamed expert)",
    item="service indispensable claim (unsourced)", unit="", uncertainty_type="qualitative", as_of="2025-12-19", date="2025-12-19",
    page_or_figure="commentary text", source_title="CNAS Insights, 19 Dec 2025, The export control loophole fueling China's chip production",
    url="https://www.cnas.org/publications/commentary/cnas-insights-the-export-control-loophole-fueling-chinas-chip-production",
    quote="ASML's DUVi lithography machines require specialized maintenance that only the company can provide.",
    source_type="think-tank commentary (unsourced)", grade="D", notes=N212.format(s="section 10") + " D (no source)." + CTX.format(p=TIER_O))
add(claim_id="FADE-212-44", quantity="EU General Technology Note: controls do not apply to the minimum technology necessary for installation, "
    "operation, maintenance or repair of authorised goods", item="servicing exemption (qualitative)", unit="", uncertainty_type="qualitative",
    as_of="2020", date="2020", page_or_figure="Annex I, General Technology Note", source_title="EU Regulation 2020/1749, Annex I (openlegislation.uk)",
    url="https://openlegislation.uk/eu-regulation-2020-1749/annex-I/division-LIST/division-3",
    quote="Controls do not apply to that", source_type="regulation", provenance="official", grade="A",
    notes=N212.format(s="section 11") + " Full sentence per the file: 'Controls do not apply to that technology which is the minimum "
    "necessary for the installation, operation, maintenance (checking) or repair of those goods which are not controlled or whose export "
    "has been authorised.'" + CTX.format(p="servicing scope (service lever)"))

# ------------------------------------------------------------------------------------------------ note 213: failure and repair data
TN = N213.format(s="item 1") + TIMN
add(claim_id="FADE-213-01", quantity="AT/XT random failures resulting in significant downtime: 8.855e-3 per machine-day (one every 113 days)",
    item="AT/XT significant failure rate", value=0.0088550, unit="1/day", uncertainty_type="point (field data)", as_of="2012",
    page_or_figure="pp. 38-39", quote="8.8550", notes=TN + " The per-day figure behind FADE-204-06 (one random failure every 113 days); "
    "365 / 113 = 3.2 significant failures a tool-year, the rate in svc.scanner_q1.repair_down (note 213), which reads FADE-204-06's 113.",
    **TIM)
add(claim_id="FADE-213-02", quantity="AT/XT average time to repair, components A and B", item="AT/XT MTTR (two monitored components)",
    low=11.3, high=24.1, unit="hour", uncertainty_type="two components", as_of="2012", page_or_figure="p. 39 (cf. Table K.1)",
    quote="The average time to repair for component A and B is 11.3 and 24.1 hours, respectively", notes=TN + CTX.format(
        p="svc.scanner_q1.repair_down (cross-check), svc.scanner_q1.setup.hours"), **TIM)
add(claim_id="FADE-213-03", quantity="AT/XT downtime related to the set-up of an unscheduled down (customer interface, diagnosis, parts wait), "
    "components A and B", item="AT/XT unscheduled-down set-up time", low=26.2, high=27.2, unit="hour", uncertainty_type="two components",
    as_of="2012", page_or_figure="Table K.1, p. 101", quote="Amount of downtime that is related to the setup of a unscheduled down",
    notes=TN + " Total unscheduled down ~37.5-51.3 h (Quinn's arithmetic, not in the thesis)." + CTX.format(
        p="svc.scanner_q1.repair_down (cross-check)"), **TIM)
add(claim_id="FADE-213-04", quantity="AT/XT: ~75% of downtime is not repair; 50-60% is the set-up of the repair (interface, diagnostics, "
    "waiting for spares and tooling)", item="AT/XT downtime split", low=50, high=60, unit="percent", uncertainty_type="range", as_of="2012",
    page_or_figure="p. 5", quote="about 50 to 60% of the downtime is consumed by the so called setup of the repair",
    notes=TN + CTX.format(p="svc.scanner_q1.repair_down (cross-check), svc.scanner_q1.setup.hours"), **TIM)
add(claim_id="FADE-213-05", quantity="AT/XT emergency spare shipment by air takes about 24 hours", item="emergency spare shipment time",
    value=24, unit="hour", uncertainty_type="approximate", as_of="2012", page_or_figure="pp. 4-5", quote="approximately 24 hours",
    notes=TN + CTX.format(p="svc.scanner_q1.repair_down (cross-check)"), **TIM)
KOOL21 = ("https://media.asml.com/asmlnetherlaaea-asmlcom-prd-5369/media/project/asmlcom/asmlcom/asml/files/investors/investor-days/2021/"
          "asml-investor-day-2021_business-line-duv---ron-kool.pdf")
add(claim_id="FADE-213-06", quantity="NXT:2050i early-life MTBI: 180 hours reliability reached 13 weeks after installation",
    item="NXT early-life MTBI", value=180, unit="hour", uncertainty_type="point (13-week value, early life)", as_of="2021-09-29",
    date="2021-09-29", page_or_figure="slide 13", source_title="R. Kool (ASML EVP DUV), ASML Investor Day 2021, business line DUV",
    url=KOOL21, quote="180 hours reliability in 13 weeks", source_type="investor presentation (OEM)", provenance="official", grade="A",
    notes=N213.format(s="item 2") + " MTBI counts every interrupt (~49 a year at 180 h), not only significant failures." +
    CTX.format(p="svc.scanner_q1.setup.lambda_q (check)"))
add(claim_id="FADE-213-07", quantity="NXT:2000i: record-time ramp to 150 hours 13-week reliability", item="NXT early-life MTBI",
    value=150, unit="hour", uncertainty_type="point (13-week value)", as_of="2018", date="2018", page_or_figure="slide 4",
    source_title="R. Kool, ASML Investor Day 2018, DUV products and business opportunity",
    url="https://media.asml.com/asmlnetherlaaea-asmlcom-prd-5369/media/project/asmlcom/asmlcom/asml/files/investors/investor-days/2018/duv-products-and-business-opportunity-ron-kool.pdf",
    quote="150 hours", source_type="investor presentation (OEM)", provenance="official", grade="A",
    notes=N213.format(s="item 2") + CTX.format(p="svc.scanner_q1.setup.lambda_q (check)"))
WA = ("https://edge.sitecorecloud.io/asmlnetherlaaea-asmlcom-prd-5369/media/project/asmlcom/asmlcom/asml/files/investors/investor-days/2021/"
      "asml-investor-day-2021_installed-base--service-strategy---wayne-allan.pdf")
add(claim_id="FADE-213-08", quantity="DUV: mature platform with >97% average availability", item="ASML DUV fleet availability", low=97,
    unit="percent", uncertainty_type="lower bound", as_of="2021-08", date="2021-09-29", page_or_figure="slide 11",
    source_title="W. Allan, ASML Investor Day 2021 (as FADE-212-32)", url=WA, quote="DUV: mature platform with >97% average availability",
    source_type="investor presentation (OEM)", provenance="official", grade="A",
    notes=N213.format(s="item 3") + CTX.format(p="svc.scanner_q1.repair_down (cross-check)"))
add(claim_id="FADE-213-09", quantity="ASML: uptime producing customer wafers is below uptime capable of producing wafers (layer "
    "qualification after system down and other process-specific losses); slide percentages >97%, >90-95%, >85-90%",
    item="post-down layer qualification loss (C reading of the slide)", low=2, high=7, unit="percentage points", uncertainty_type="reading",
    as_of="2021", date="2021-09-29", page_or_figure="slide 13", source_title="W. Allan, ASML Investor Day 2021 (as FADE-212-32)", url=WA,
    quote="layer qualification after system down", source_type="investor presentation (OEM)", provenance="official", grade="C",
    notes=N213.format(s="item 3") + " C: the 2-7 point reading rests on an ambiguous slide layout (the quote itself is A). Not counted in "
    "repair_down; the set-up events carry it (note 213)." + CTX.format(p="svc.scanner_q1.setup.hours, setup.yield_loss"))
add(claim_id="FADE-213-10", quantity="NXT:1980Di: global system uptime >97%", item="NXT:1980Di uptime", low=97, unit="percent",
    uncertainty_type="lower bound", as_of="2026-12-06", date="2026-12-06", page_or_figure="product page",
    source_title="ASML product page, TWINSCAN NXT:1980Di", url="https://www.asml.com/en/products/duv-lithography-systems/twinscan-nxt1980di",
    quote="global system uptime of >97%", source_type="product page (OEM)", provenance="official", grade="A",
    notes=N213.format(s="item 3") + CTX.format(p="svc.scanner_q1.repair_down (cross-check)"))
add(claim_id="FADE-213-11", quantity="NXT:870 KrF fleet availability well above 95% (13-week average)", item="NXT:870 availability",
    low=95, unit="percent", uncertainty_type="lower bound", as_of="2024", date="2024", page_or_figure="slide 20",
    source_title="H. Boom (ASML EVP DUV), ASML Investor Day 2024",
    url="https://media.asml.com/asmlnetherlaaea-asmlcom-prd-5369/media/project/asmlcom/asmlcom/asml/files/investors/investor-days/2024/05_duv-products-and-business-opportunity---herman-boom.pdf",
    quote="Fleet availability well above 95% at 13-weeks averaged", source_type="investor presentation (OEM)", provenance="official",
    grade="A", notes=N213.format(s="item 3") + CTX.format(p="svc.scanner_q1.repair_down (cross-check)"))
LAM = dict(source_title="A. Lamghari-Idrissi, R. Basten, N. Dellaert, G.J. van Houtum, Which spare parts service measure to choose for a "
           "front-end wafer fab?, IEEE Trans. Semicond. Manuf. 33(4), 2020 (open TU/e copy)",
           url="https://research.tue.nl/p/file/document/173608711/09087883.pdf", date="2020", as_of="2020",
           source_type="journal article", provenance="independent", grade="B")
LAMN = N213.format(s="item 4") + " B: model inputs 'inspired by the practice of ASML', not measured means."
add(claim_id="FADE-213-12", quantity="Mean emergency-shipment time of a spare part (ASML-practice model input)", item="emergency spare "
    "shipment mean", value=48, unit="hour", uncertainty_type="model input", page_or_figure="numerical section", quote="The mean tem is 48 hours",
    notes=LAMN + " On the basis of svc.scanner_q1.repair_down's central: the extra hours per failure without ASML logistics (note 213).", **LAM)
add(claim_id="FADE-213-13", quantity="Engineering time per down (diagnostics, component swap, machine recovery), ASML-practice model input",
    item="engineering time per down", value=12, unit="hour", uncertainty_type="model input", page_or_figure="numerical section",
    quote="teng hours is set at 12 hours", notes=LAMN + CTX.format(p="svc.scanner_q1.repair_down (serviced baseline)"), **LAM)
add(claim_id="FADE-213-14", quantity="Time to repair has four steps; spare parts supply is the key source of variation", item="repair steps "
    "(qualitative)", unit="", uncertainty_type="qualitative", page_or_figure="introduction",
    quote="Among these four steps, the spare parts supply is the key source of variation",
    notes=N213.format(s="item 4") + " A in the file (a statement of the paper, not a model input); stored B with the paper's other rows "
    "(one grade per source here; the file grades the paper A/B)." + CTX.format(p="svc.scanner_q1.repair_down"), **LAM)
LAMT = dict(source_title="A. Lamghari-Idrissi, A New After-Sales Service Measure for Stable Customer Operations, PhD thesis, TU/e 2021",
            url="https://research.tue.nl/p/file/document/170119352/thesis", date="2021", as_of="2021", source_type="thesis",
            provenance="independent", grade="A", unit="", uncertainty_type="qualitative")
add(claim_id="FADE-213-15", quantity="Front-end fab systems fail only a few times per year despite high utilisation", item="failure frequency "
    "(qualitative)", page_or_figure="p. ~35", quote="fail only a few times per year despite their high utilization level",
    notes=N213.format(s="item 4") + " A (qualitative), consistent with Timmermans's ~3.2 a year." +
    CTX.format(p="svc.scanner_q1.repair_down (rate)"), **LAMT)
add(claim_id="FADE-213-16", quantity="Up to 27 days for WIP to normalise after a 24 h photolithography down (citing Oomen, ASML, 2016)",
    item="fab-level knock-on of a litho down", page_or_figure="p. 6", quote="it can take up to 27 days for the work-in-progress inventory to "
    "get back to normal after a 24 hours downtime of the photolithography equipment",
    notes=N213.format(s="item 4") + " A/B (relays an ASML talk). Not in the model's fade terms." + CTX.format(p="svc.scanner_q1.setup.hours"),
    **LAMT)
add(claim_id="FADE-213-17", quantity="ASML: the ideal recovery after repairs or maintenance is a 140-step procedure of tests and calibrations",
    item="post-repair recovery procedure (qualitative)", unit="", uncertainty_type="qualitative", as_of="2019", date="2019",
    page_or_figure="talk abstract", source_title="F. Jilderda (ASML), Process Mining Machine Recoveries to Reduce Downtime, Process Mining Camp 2019",
    url="https://fluxicon.com/camp/2019/1", quote="The ideal recovery is described by a procedure containing a sequence of 140 steps.",
    source_type="conference talk (OEM)", provenance="official", grade="A",
    notes=N213.format(s="item 5") + " No hours. Bears on whether every significant failure needs an ASML-grade set-up (setup.lambda_q check)." +
    CTX.format(p="svc.scanner_q1.setup.lambda_q, setup.hours"))
add(claim_id="FADE-213-18", quantity="A vast amount of downtime is calibration and testing after a machine down (part swap)",
    item="post-swap calibration downtime (qualitative)", unit="", uncertainty_type="qualitative", as_of="2013", date="2013",
    page_or_figure="thesis text", source_title="van der Aalst, TU/e MSc thesis 2013 (ASML CBM)", url="https://pure.tue.nl/ws/files/46939870/760093-1.pdf",
    quote="A vast amount of downtime is related to the calibration and testing activities that need to be done after a machine down",
    source_type="thesis", provenance="official", grade="A", notes=N213.format(s="item 5") + CTX.format(p="svc.scanner_q1.setup.hours"))
add(claim_id="FADE-213-19", quantity="ASML service actions: Diagnostics, Access, Replace, Recovery", item="service-action phases "
    "(qualitative)", unit="", uncertainty_type="qualitative", as_of="2021", date="2021", page_or_figure="thesis text",
    source_title="Traas, U Twente BSc thesis (ASML Customer Support, EXE:5000 labour hours)",
    url="https://essay.utwente.nl/fileshare/file/89304/89304_Traas_BA_BMS.pdf", quote="Diagnostics, Access, Replace, and Recovery",
    source_type="thesis", provenance="official", grade="A", notes=N213.format(s="item 5") + CTX.format(p="svc.scanner_q1.setup.hours"))
add(claim_id="FADE-213-20", quantity="One hour of machine downtime can cost up to EUR 72,000 (ASML 2014)", item="cost of downtime",
    value=72000, unit="EUR/hour", uncertainty_type="upper ('up to')", as_of="2014", date="2023", page_or_figure="thesis text",
    source_title="J. van der Haar, TU/e MSc thesis 2023 (DRL for ASML's service network)",
    url="https://pure.tue.nl/ws/portalfiles/portal/312783304/Master_Thesis_Joost_van_der_Haar.pdf", quote="72,000",
    source_type="thesis", provenance="official", grade="A", notes=N213.format(s="item 5") + CTX.format(p="none (context)"))
EP = dict(source_title="EP 4 279 992 A1 (ASML; Collignon, Hauptmann), Method of optimizing maintenance of a lithographic apparatus, 22 Nov 2023",
          url="https://data.epo.org/publication-server/rest/v1.0/publication-dates/20231122/patents/EP4279992NWA1/document.pdf",
          date="2023-11-22", as_of="2023-11-22", source_type="patent", provenance="official", grade="A", unit="", uncertainty_type="qualitative")
add(claim_id="FADE-213-21", quantity="Wafer-table swap: C-time (ramp-down / ramp-up loss) typically much greater than the down itself",
    item="post-swap ramp loss (qualitative)", page_or_figure="[0041]-[0042]", quote="C-time is typically much greater than A+B-time",
    notes=N213.format(s="item 6") + CTX.format(p="svc.scanner_q1.setup.hours, setup.yield_loss (check)"), **EP)
add(claim_id="FADE-213-22", quantity="Ramp-down: layers stop exposure in turn, at intervals of a few days to a few weeks, before the swap",
    item="ramp-down over weeks (qualitative)", page_or_figure="[0039]",
    quote="at intervals of a few days to a couple or few weeks between the ramping down of each successive layer",
    notes=N213.format(s="item 6") + CTX.format(p="svc.scanner_q1.setup.hours (check)"), **EP)
add(claim_id="FADE-213-23", quantity="Ramp-up: the APC loop restarts without metrology data, so early post-swap wafers are out of spec and reworked",
    item="post-swap rework (qualitative)", page_or_figure="[0040]", quote="the correction loop or APC loop needs to be restarted",
    notes=N213.format(s="item 6") + CTX.format(p="svc.scanner_q1.setup.yield_loss (check)"), **EP)
US24 = dict(source_title="US 2025/0021024 A1 (ASML; Levy, Ng), Utility stage for photolithographic apparatus and method (Google Patents)",
            url="https://patents.google.com/patent/US20250021024A1/en", date="2025", as_of="2022-10-20", source_type="patent",
            provenance="official", grade="A", unit="", uncertainty_type="qualitative", page_or_figure="background")
add(claim_id="FADE-213-24", quantity="Wafer-table contamination can cause machine downtime of several days", item="wafer-table contamination "
    "downtime (qualitative)", quote="Contamination of the wafer table can result in a machine downtime of several days.",
    notes=N213.format(s="item 6") + " On the basis of svc.scanner_q1.repair_down's high end (multi-day downs; 7 days with no parts supply, "
    "note 213).", **US24)
add(claim_id="FADE-213-25", quantity="Manually cleaning a hot spot, tool down to tool up, takes 1-3 hours", item="hot-spot clean time",
    low=1, high=3, unit="hour", uncertainty_type="range", quote="manually cleaning a hot spot from tool down to tool up takes 1-3 hours",
    notes=N213.format(s="item 6") + CTX.format(p="svc.scanner_q1.repair_down (low end)"),
    **{k: v for k, v in US24.items() if k not in ("unit", "uncertainty_type")})
add(claim_id="FADE-213-26", quantity="Wafer-table cleaning causes roughly a 2% availability hit (ASML goal 0.5%), immersion systems",
    item="wafer-table cleaning availability hit", value=2, high=2, unit="percent", uncertainty_type="approximate", as_of="2016", date="2016",
    page_or_figure="abstract", source_title="Tajerian, TU/e thesis 2016 (ASML, confidential), wafer table cleaning (abstract)",
    url="https://research.tue.nl/en/publications/feasibility-study-of-efficiency-of-wafer-table-cleaning-liquids-a/",
    quote="Currently cleaning WT contaminations causes roughly 2% availability hit", source_type="thesis (abstract)", provenance="official",
    grade="A", notes=N213.format(s="item 6") + CTX.format(p="svc.scanner_q1.repair_down (cross-check)"))
add(claim_id="FADE-213-27", quantity="SMT2020 testbed (Intel co-author): litho breakdowns MTTF 10,080 min, MTTR 705.59 min, exponential",
    item="litho MTTF / MTTR (synthetic testbed)", low=705.59, high=10080, unit="minute", uncertainty_type="model input (MTTR low, MTTF high)",
    as_of="2020", date="2020", page_or_figure="SMT2020_HVLM downcal.txt",
    source_title="Kopp, Hassoun, Kalir (Intel), Moench, SMT2020 testbed dataset (TU Dresden LogiFabSim repository)",
    url="https://tlscm.mw.tu-dresden.de/scm/api/v2/repositories/git/LogiFabSim/content/12fb5ff8b24074eab4df98dc556a608e5545606e/datasets/SMT2020_HVLM/downcal.txt",
    quote="BREAK_Litho mttf_by_cal exponential 10080 min exponential 705.59 min Litho", source_type="dataset (synthetic)", grade="B",
    notes=N213.format(s="item 7") + " B (synthetic but 'credible' testbed; an MTBI-like rate)." + CTX.format(p="svc.scanner_q1.setup.lambda_q (check)"))
add(claim_id="FADE-213-28", quantity="EUV NXE:3400C installed base at 83% average availability, best 90%; collector swap <8 h",
    item="EUV availability", value=83, high=90, unit="percent", uncertainty_type="average (best as high)", as_of="2020-11-05",
    date="2020-11-05", page_or_figure="slides", source_title="M. Purvis (ASML), Availability of EUVL sources on NXE:3400C, EUVL Source Workshop 2020",
    url="https://www.euvlitho.com/2020/S44.pdf", quote="Installed base at 83% average availability", source_type="presentation (OEM)",
    provenance="official", grade="A", notes=N213.format(s="item 8") + " EUV, context." + CTX.format(p="none (EUV context)"))
add(claim_id="FADE-213-29", quantity="Chip Foundry Services glossary: lithography tool MTBF target 200-500 hours (unsourced; DO NOT USE)",
    item="do-not-use: litho MTBF target", low=200, high=500, unit="hour", uncertainty_type="unsourced", as_of="2026", date="2026",
    page_or_figure="glossary", source_title="Chip Foundry Services glossary, MTBF",
    url="https://www.chipfoundryservices.com/glossary.php?term=mtbf-mean-time-between-failures",
    quote="lithography tools (steppers/scanners): 200-500 hours", source_type="vendor glossary (unsourced)", grade="D",
    notes=N213.format(s="item 9") + " D, DO NOT USE (listed only to flag it).")

# ------------------------------------------------------------------------------------------------ note 214: fabs without OEM service
def x(g):           # one grade lower for a search excerpt
    return {"A": "B", "B": "C", "C": "D", "D": "D"}[g]


EEO = dict(source_title="经济观察网 (Economic Observer), 沈怡然, 22 Oct 2022", url="https://www.eeo.com.cn/2022/1022/563532.shtml",
           date="2022-10-22", as_of="2022-10-17", source_type="news", unit="", uncertainty_type="qualitative", page_or_figure="article text")
add(claim_id="FADE-214-01", quantity="One week after the Oct 2022 rules, individual tools stopped at a Chinese customer (US-vendor employee)",
    item="tool-level outage within a week (qualitative)", quote="一家中国客户出现了个别设备的停转", quote_en="individual tools had stopped at a "
    "Chinese customer", grade=x("B"), notes=N214.format(s="section 1a") + " B in the file." + EXC + LOWER, **EEO)
add(claim_id="FADE-214-02", quantity="After US engineers left: some tools stop for lack of parts; others have spare modules nobody can swap "
    "or calibrate", item="tool-level outages: parts and know-how (qualitative)", quote="另一些设备在个别模块有备份，但没有人会换，也没人会调机校准",
    quote_en="others had spare modules, but nobody could swap them or calibrate", grade=x("B"),
    notes=N214.format(s="section 1a") + " B in the file." + EXC + LOWER, **EEO)
add(claim_id="FADE-214-03", quantity="Hardware can be calibrated in-house; software is a black box sent to US headquarters",
    item="in-house hardware calibration vs OEM software (qualitative)", quote="硬件可以自己校准，软件则像一个黑盒子",
    quote_en="hardware can be calibrated in-house; software is like a black box", grade=x("B"),
    notes=N214.format(s="section 1a") + " B in the file." + EXC + LOWER + CTX.format(p=TIER_F + "; " + TIER_O), **EEO)
add(claim_id="FADE-214-04", quantity="YMTC chairman asked toolmakers to buy back tools the company cannot use (Bloomberg via Tom's Hardware)",
    item="YMTC unusable tools (qualitative)", unit="", uncertainty_type="qualitative", as_of="2023-06-30", date="2023-06-30",
    page_or_figure="article text", source_title="Tom's Hardware via Bloomberg, 30 Jun 2023",
    url="https://www.tomshardware.com/news/ymtc-chairman-asks-suppliers-to-buy-back-fab-tools",
    quote="asked producers of wafer fab equipment to buy back tools the company cannot use", source_type="news", grade=x("B"),
    notes=N214.format(s="section 1b") + " B in the file." + EXC + LOWER)
add(claim_id="FADE-214-05", quantity="SCMP (two anonymous sources): parts need regular replacement; YMTC replacing electrostatic chucks with "
    "a Beijing firm", item="YMTC parts substitution (qualitative)", unit="", uncertainty_type="qualitative", as_of="2023-09-20",
    date="2023-09-20", page_or_figure="article text", source_title="SCMP, 20 Sep 2023, YMTC and domestic parts",
    url="https://www.scmp.com/tech/tech-war/article/3235074/", quote="Among the many components needed to be replaced at YMTC are electrostatic chucks.",
    source_type="news", grade=x("B"), notes=N214.format(s="section 1b") + " B in the file. Etch / deposition parts (e-chucks), not scanner "
    "parts." + EXC + LOWER)
add(claim_id="FADE-214-06", quantity="TrendForce (Dec 2022): YMTC severely constrained from raising bit output", item="YMTC forecast "
    "(prediction)", unit="", uncertainty_type="forecast", as_of="2022-12-16", date="2022-12-16", page_or_figure="press release",
    source_title="TrendForce press release, 16 Dec 2022", url="https://www.trendforce.com/presscenter/news/20221216-11503.html",
    quote="YMTC is going to be severely constrained from raising its bit output", source_type="analyst forecast", grade=x("B"),
    notes=N214.format(s="section 1c") + " B in the file (a forecast)." + EXC + PRED + LOWER)
add(claim_id="FADE-214-07", quantity="YMTC slashed up to 70% of its orders from Naura", item="YMTC expansion stalled", high=70, unit="percent",
    uncertainty_type="upper ('up to')", as_of="2023-02-10", date="2023-02-10", page_or_figure="article text",
    source_title="SCMP, 10 Feb 2023", url="https://www.scmp.com/tech/tech-war/article/3209770/",
    quote="YMTC has slashed up to 70 per cent of its orders from Naura Technology", source_type="news", grade=x("B"),
    notes=N214.format(s="section 1c") + " B in the file. Expansion, not installed output." + EXC + LOWER)
YP = dict(source_title="YMTC IPO prospectus (申报稿), SSE, 21 Aug 2026", url="https://pdf.dfcfw.com/pdf/H2_AN202608211828282178_1.pdf",
          date="2026-08-21", source_type="company filing", provenance="official", grade="A")
add(claim_id="FADE-214-08", quantity="YMTC capacity utilisation 2026Q1 / 2025 / 2024 / 2023: 98.02% / 97.91% / 95.43% / 94.42%",
    item="YMTC utilisation after the Oct 2022 US service cut", low=94.42, high=98.02, unit="percent", uncertainty_type="annual series "
    "(2023 low, 2026Q1 high)", as_of="2026-03-31", page_or_figure="prospectus (operating data)", quote="98.02%",
    notes=N214.format(s="section 1c") + " A. The YMTC backtest's record (note 214 task 1): first full year after the cut 94.42%, then "
    "95.43%, 97.91%, 98.02%; 2022 is not in the window. Process tools under a US-only cut (ASML and Japanese service continued)." + LOWER, **YP)
add(claim_id="FADE-214-09", quantity="YMTC spare-part price index (2023 = 100): 2026Q1 71.88, 2025 77.12, 2024 115.98", item="YMTC spare-part "
    "price index", low=71.88, high=115.98, unit="index (2023 = 100)", uncertainty_type="series", as_of="2026-03-31",
    page_or_figure="prospectus (input prices)", quote="115.98", notes=N214.format(s="section 1c") + " A." + LOWER +
    CTX.format(p="scenario.cut_effectiveness.part, stock.cover_months"), **YP)
add(claim_id="FADE-214-10", quantity="YMTC's top spare-part supplier in 2026Q1 is a trader (23.04% of purchases)", item="trader channel for "
    "spare parts", value=23.04, unit="percent", uncertainty_type="point", as_of="2026-03-31", page_or_figure="prospectus (top suppliers)",
    quote="贸易商", quote_en="trader", notes=N214.format(s="section 1c") + " A. Grey / secondary channels carried the supply." + LOWER +
    CTX.format(p="scenario.cut_effectiveness.part (leakage)"), **YP)
add(claim_id="FADE-214-11", quantity="YMTC: spares stockpiled early in line construction are ageing; a write-down was booked",
    item="YMTC early stockpile (qualitative)", unit="", uncertainty_type="qualitative", as_of="2026-03-31", page_or_figure="prospectus (inventory)",
    quote="公司在生产线建设初期储备部分备品备件", quote_en="the company stockpiled some spare parts early in line construction",
    notes=N214.format(s="section 1c") + " A." + LOWER + CTX.format(p="stock.cover_months"), **YP)
CP = dict(source_title="CXMT IPO prospectus (申报稿), SSE, 30 Dec 2025",
          url="https://static.sse.com.cn/stock/disclosure/announcement/c/202512/002170_20251230_B8QS.pdf", date="2025-12-30",
          source_type="company filing", provenance="official", grade="A")
add(claim_id="FADE-214-12", quantity="CXMT capacity utilisation 2022 / 2023 / 2024 / 2025H1: 85.45%, 87.06%, 92.46%, 94.63%",
    item="CXMT utilisation", low=85.45, high=94.63, unit="percent", uncertainty_type="series (2022 low, 2025H1 high)", as_of="2025-06-30",
    page_or_figure="prospectus (operating data)", quote="各期产能利用率分别为 85.45%、87.06%、92.46%和 94.63%",
    quote_en="utilisation in each period was 85.45%, 87.06%, 92.46% and 94.63%", notes=N214.format(s="section 1d") + " A." + LOWER, **CP)
add(claim_id="FADE-214-13", quantity="CXMT spare-part price index (2022 = 100): 2023 148.26, 2024 156.53, 2025H1 97.29", item="CXMT "
    "spare-part price index", low=97.29, high=156.53, unit="index (2022 = 100)", uncertainty_type="series", as_of="2025-06-30",
    page_or_figure="prospectus (input prices)", quote="156.53", notes=N214.format(s="section 1d") + " A." + LOWER, **CP)
add(claim_id="FADE-214-14", quantity="TechNews: US vendors cannot help CXMT maintain its tools; impact not yet determinable", item="CXMT "
    "service withdrawal 2025 (qualitative)", unit="", uncertainty_type="qualitative", as_of="2025-02-17", date="2025-02-17",
    page_or_figure="article text", source_title="TechNews, 17 Feb 2025", url="https://technews.tw/2025/02/17/cxmt-fab-korea-memory-factory/",
    quote="美系設備商不能協助其設備維護", quote_en="US equipment vendors cannot help maintain its tools", source_type="news", grade=x("B"),
    notes=N214.format(s="section 1d") + " B/C in the file: stored at C, one below B." + EXC + LOWER)
add(claim_id="FADE-214-15", quantity="SMIC (Q4 2020 call): short-shelf-life parts secured for 3 months, other parts for half a year",
    item="SMIC parts buffer", low=3, high=6, unit="month", uncertainty_type="range (two classes)", as_of="2021-02-05", date="2021-02-05",
    page_or_figure="article text", source_title="CNA, 5 Feb 2021, SMIC Q4 2020 call", url="https://www.cna.com.tw/news/acn/202102050177.aspx",
    quote="確保保存期較短的零件在3個月內不會中斷", quote_en="ensure short-shelf-life parts are not interrupted within 3 months", source_type="news",
    grade=x("B"), notes=N214.format(s="section 1e") + " B in the file." + EXC + LOWER + CTX.format(p="stock.cover_months"))
add(claim_id="FADE-214-16", quantity="US suppliers resumed parts and on-site service to SMIC (Morgan Stanley via The Paper, early 2021)",
    item="SMIC service gap 2-3 months (qualitative)", unit="", uncertainty_type="qualitative", as_of="2021-03-02", date="2021-03-02",
    page_or_figure="article text", source_title="The Paper, 2 Mar 2021 (relaying Morgan Stanley)",
    url="https://www.thepaper.cn/newsDetail_forward_11506656", quote="美国设备供应商近期恢复了对中芯国际的零组件供应和现场服务",
    quote_en="US equipment suppliers recently resumed parts supply and on-site service to SMIC", source_type="news relay", grade=x("C"),
    notes=N214.format(s="section 1e") + " C in the file." + EXC + LOWER)
add(claim_id="FADE-214-17", quantity="FT (Dec 2023): SMIC's 7 nm lines run with no software updates and no vendor engineers", item="SMIC "
    "advanced lines without vendor service (partial case)", unit="", uncertainty_type="qualitative", as_of="2023-12-02", date="2023-12-02",
    page_or_figure="article text", source_title="Liberty Times relaying the FT, 2 Dec 2023", url="https://ec.ltn.com.tw/article/breakingnews/4507507",
    quote="沒有軟體更新，也沒有設備廠工程師進行維護服務", quote_en="no software updates, no vendor engineers for maintenance",
    source_type="news relay", grade=x("C"), notes=N214.format(s="section 1e") + " C in the file. The most comparable case to ASML immersion "
    "(partial: ASML service still licensed for most fabs)." + EXC + LOWER + CTX.format(p=TIER_F))
add(claim_id="FADE-214-18", quantity="Leslie Wu (FT, Dec 2023): some machine-part stocks will run out in 2-3 years", item="SMIC parts "
    "run-out forecast (prediction)", low=2, high=3, unit="year", uncertainty_type="forecast", as_of="2023-12-02", date="2023-12-02",
    page_or_figure="article text", source_title="Liberty Times relaying the FT, 2 Dec 2023", url="https://ec.ltn.com.tw/article/breakingnews/4507507",
    quote="一些機器零件庫存將在2到3年內耗盡", quote_en="some machine-part stocks will run out in 2 to 3 years", source_type="news relay",
    grade=x("C"), notes=N214.format(s="section 1e") + " C in the file." + EXC + PRED + LOWER)
add(claim_id="FADE-214-19", quantity="SMIC 2025Q1: an unexpected event in annual facility maintenance affected process precision and yield, "
    "for four to five months", item="SMIC maintenance incident (qualitative)", low=4, high=5, unit="month", uncertainty_type="range",
    as_of="2025-05-09", date="2025-05-09", page_or_figure="article text", source_title="EE Times China, 9 May 2025, SMIC co-CEO Zhao Haijun",
    url="https://www.eet-china.com/mp/a403418.html", quote="以上影响预计延续到未来四到五个月", quote_en="the effects are expected to last four to "
    "five months", source_type="news (executive quoted)", grade=x("B"), notes=N214.format(s="section 1e") + " B in the file; SMIC did not "
    "attribute it to vendor-service loss." + EXC + LOWER)
add(claim_id="FADE-214-20", quantity="AMAT forced to halt maintenance services for some China customers (USD 400m FY2025 revenue loss)",
    item="AMAT service halt 2025 (qualitative)", value=400, unit="USD million", uncertainty_type="point", as_of="2025-02-18", date="2025-02-18",
    page_or_figure="article text", source_title="TrendForce relaying Bloomberg, 18 Feb 2025",
    url="https://www.trendforce.com/news/2025/02/18/news-applied-materials-faces-400m-revenue-loss-as-part-of-maintenance-services-halted-in-china/",
    quote="halt equipment maintenance services for some customers in China", source_type="news relay", grade=x("B"),
    notes=N214.format(s="section 1e") + " B in the file. No customer-side outcome." + EXC + LOWER)
add(claim_id="FADE-214-21", quantity="FT (Dec 2025) via Tom's Hardware: third-party teams install upgraded stages, lenses and sensors on "
    "older ASML DUV tools, sidestepping ASML", item="third-party NXT retrofits (qualitative)", unit="", uncertainty_type="qualitative",
    as_of="2025-12-19", date="2025-12-19", page_or_figure="article text", source_title="Tom's Hardware relaying the FT, 19 Dec 2025",
    url="https://www.tomshardware.com/tech-industry/semiconductors/china-is-squeezing-more-life-out-of-asmls-older-duv-tools-as-chip-controls-tighten",
    quote="Third-party engineering teams are then brought in to install them", source_type="news relay", grade=x("C"),
    notes=N214.format(s="section 1f") + " C in the file." + EXC + LOWER + CTX.format(p="service.scanner.cover, service.local_cover, " + TIER_O))
add(claim_id="FADE-214-22", quantity="Reuters explainer (Triolo): decline over weeks or months; no known alternatives for lenses and lasers",
    item="expert opinion on unserviced decline", unit="", uncertainty_type="qualitative", as_of="2024-04-04", date="2024-04-04",
    page_or_figure="article text", source_title="Reuters explainer via AOL, Why maintaining ASML equipment is the new front in US-China chip war",
    url="https://www.aol.com/news/explainer-why-maintaining-asml-equipment-134859733.html",
    quote="nobody has ever tried running an advanced machine without the company's help", source_type="news (expert opinion)", grade="C",
    notes=N214.format(s="section 1f") + " C (expert opinion, no data)." + LOWER)
add(claim_id="FADE-214-23", quantity="ASML China: 800+ customer service engineers resolving 95% of problems locally (2023)", item="ASML China "
    "service staff", value=800, unit="person", uncertainty_type="lower bound ('over')", as_of="2023-09-27", date="2023-09-27",
    page_or_figure="article text", source_title="China Daily, 27 Sep 2023", url="https://cn.chinadaily.com.cn/a/202309/27/WS651388b0a310936092f23dba.html",
    quote="800多名客户服务工程师", quote_en="800+ customer service engineers", source_type="news", grade="B",
    notes=N214.format(s="section 1f") + " B. The pool that could be rehired (W3-067 holds the same figure)." + CTX.format(
        p="service.scanner.cover_max, service.local_cover"))
add(claim_id="FADE-214-24", quantity="Zephyr (Suzhou): DUV and i-line scanner refurbishment, maintenance and troubleshooting by ex-OEM experts",
    item="third-party DUV servicer claim (vendor)", unit="", uncertainty_type="qualitative", as_of="2026-12-06", date="2026-12-06",
    page_or_figure="service page", source_title="智风起 (Zephyr, Suzhou) service page", url="https://zpher.cn/products/service/",
    quote="提供 DUV、i-Line 光刻机的翻新、维保、疑难问题排查", quote_en="DUV and i-line scanner refurbishment, maintenance and troubleshooting",
    source_type="vendor page", grade="D", notes=N214.format(s="section 2") + " D (vendor claim; no customer, no immersion named)." +
    CTX.format(p="service.scanner.cover"))
add(claim_id="FADE-214-25", quantity="Self-media (OFweek 2023): advanced tools need the OEM for spares and repair; advanced capacity likely to "
    "decline", item="decline forecast (prediction)", unit="", uncertainty_type="forecast", as_of="2023-07-31", date="2023-07-31",
    page_or_figure="article text", source_title="OFweek, 31 Jul 2023", url="https://ee.ofweek.com/2023-07/ART-8120-2800-30605262.html",
    quote="很可能会出现一轮先进产能下滑的趋势", quote_en="a round of decline in advanced capacity is likely", source_type="self-media", grade="D",
    notes=N214.format(s="section 2") + " D." + EXC + PRED + LOWER)
TR = dict(source_title="Trouw, 4 Sep 2024, D. Waterval, Russische wapens zijn akelig effectief met dank aan Nederlandse ASML-machines",
          url="https://www.trouw.nl/duurzaamheid-economie/russische-wapens-zijn-akelig-effectief-met-dank-aan-nederlandse-asml-machines~b2a9aff4/",
          date="2024-09-04", as_of="2024-09-04", source_type="news", grade="B", page_or_figure="article text")
add(claim_id="FADE-214-26", quantity="Russia: at least 170 shipments of ASML spare parts since the war began (customs data)",
    item="Russia grey-channel ASML parts", low=170, unit="shipment", uncertainty_type="lower bound ('minstens')",
    quote="nog minstens 170 keer reserveonderdelen voor ASML-machines", quote_en="at least 170 times spare parts for ASML machines",
    notes=N214.format(s="section 3") + " B. Dry PAS 5500 / TWINSCAN 1250D." + LOWER + CTX.format(p="scenario.cut_effectiveness.part"), **TR)
add(claim_id="FADE-214-27", quantity="Experts (Trouw): without new spare parts a machine can break after just a year", item="parts run-out "
    "forecast (prediction)", value=1, unit="year", uncertainty_type="forecast",
    quote="Zonder nieuwe reserveonderdelen kan een machine na een jaar al stuk gaan", quote_en="without new spare parts a machine can break "
    "after just a year", notes=N214.format(s="section 3") + " B for the attribution; the forecast has not been borne out because parts kept "
    "arriving." + PRED + LOWER, **TR)
add(claim_id="FADE-214-28", quantity="Mikron raised document and bank-card chip output 2.6x in 2023, to 7.5 million, on 3,000 wafers a month",
    item="Mikron output after the 2022 cut", value=2.6, unit="ratio", uncertainty_type="point", as_of="2023-12-19", date="2023-12-19",
    page_or_figure="article text", source_title="Kommersant, 19 Dec 2023", url="https://www.kommersant.ru/doc/6411251",
    quote="увеличил производство чипов для документов и банковских карт в 2,6 раза", quote_en="raised output of chips for documents and "
    "bank cards 2.6 times", source_type="news", grade=x("B"), notes=N214.format(s="section 3") + " B in the file (RMK-004 holds the same "
    "fact)." + EXC + LOWER)
add(claim_id="FADE-214-29", quantity="Mikron deputy GD: with restricted access to Western equipment, switched to Chinese, Belarusian and "
    "other equipment", item="Mikron equipment substitution (qualitative)", unit="", uncertainty_type="qualitative", as_of="2023-06-01",
    date="2023-06-01", page_or_figure="article text", source_title="Kommersant, 1 Jun 2023", url="https://www.kommersant.ru/doc/6015501",
    quote="сменил его на китайское, белорусское и других стран", quote_en="switched it to Chinese, Belarusian and other countries'",
    source_type="news", grade=x("B"), notes=N214.format(s="section 3") + " B in the file." + EXC + LOWER)
add(claim_id="FADE-214-30", quantity="Stepper Care Services: support for GCA steppers for customers with no OEM support, since 2002",
    item="GCA third-party service (qualitative)", unit="", uncertainty_type="qualitative", as_of="2026", date="2026", page_or_figure="service page",
    source_title="Stepper Care Services (Texas), service page", url="https://www.steppercareservices.com/service",
    quote="to customers who no longer have support for their equipment", source_type="vendor page", grade=x("C"),
    notes=N214.format(s="section 5b") + " C in the file." + EXC + LOWER)
add(claim_id="FADE-214-31", quantity="ASML transferred the Micralign line to Beta Squared in 2012 to ensure service and parts",
    item="Micralign managed handover (qualitative)", unit="", uncertainty_type="qualitative", as_of="2012-06-27", date="2012-06-27",
    page_or_figure="article text", source_title="Silicon Semiconductor, 27 Jun 2012",
    url="https://siliconsemiconductor.net/article/75839/ASML_Transfers_Micralign_To_BSL",
    quote="ASML transferred all assets and rights of its Micralign Product Line to Beta Squared Lithography", source_type="news",
    grade=x("B"), notes=N214.format(s="section 5c") + " B in the file." + EXC + LOWER)
add(claim_id="FADE-214-32", quantity="Fujian Jinhua (Oct 2018): the three US suppliers withdrew all resident technicians the first day; tools "
    "stopped", item="Jinhua step case (qualitative)", unit="", uncertainty_type="qualitative", as_of="2018-10-30", date="2018-10-30",
    page_or_figure="article text", source_title="大成律师事务所 (Dentons China) WeChat article", url="https://mp.weixin.qq.com/s/5ZGdoazCit6Rhs9kFHoJfw",
    quote="当天就将驻厂技术人员全数撤出", quote_en="withdrew all resident technicians the same day", source_type="law-firm commentary",
    grade=x("C"), notes=N214.format(s="section 6") + " C in the file. A fab in ramp that lost its process partner; not a fade of installed "
    "tools, never a decay-rate seed." + EXC + LOWER)
add(claim_id="FADE-214-33", quantity="ESCT (vendor blog): a single discontinued controller, RF generator or chamber consumable can idle a "
    "whole process module", item="discrete failure mode (qualitative)", unit="", uncertainty_type="qualitative", as_of="2026-08-03",
    date="2026-08-03", page_or_figure="blog", source_title="ESCT, OEM end-of-life notification actions, 3 Aug 2026",
    url="https://esct-fab-support.com/oem-end-of-life-notification-actions/",
    quote="a single discontinued controller, RF generator or chamber consumable can idle an entire process module", source_type="vendor blog",
    grade="D", notes=N214.format(s="section 5d") + " D." + EXC + LOWER)

for r in rows:          # every row cites the files' collection; ids unique
    assert r["grade"] in "ABCD", r
assert len({r["claim_id"] for r in rows}) == len(rows)
with open(ROOT / "research/FADEEV2/claims_fadeev2.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, COLS)
    w.writeheader()
    w.writerows(rows)
print(len(rows), "claims;", stats)
