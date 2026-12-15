"""Lane CONVOUT round 2 (D-RS-CONVOUT-02): claims for conv.output_mh100e_q from Quinn's captures of 6 Dec 2026
($MATCH_COMMS_DIR/inbox/captures_2026-12-06/, manifests manifest_cnoutput.csv and manifest_epoch.csv). Every quote is asserted to
appear in the captured file (HTML stripped, whitespace collapsed) and the file's sha256 is checked against the manifest; the note of
each row names the file and its sha256. The briefing .md is never read. Writes research/CONVOUT/claims_convout.csv for
python -m pipeline.evidence.ingest (--no-fetch: nothing is fetched; no Bright Data). Grades follow main's rulings (6 Dec):
Epoch's Huawei volumes C (SemiAnalysis independence group), Epoch's Cambricon quarterly H100e B, Kessler A, Xu A, Bloomberg /
Reuters targets C (anonymous plans), broker notes C."""
import csv, hashlib, html, math, os, re, sys
from pathlib import Path

CAP = Path(os.path.expanduser("$MATCH_COMMS_DIR/inbox/captures_2026-12-06"))
OUT = Path(__file__).with_name("claims_convout.csv")
MAN = {}
for m in ("manifest_cnoutput.csv", "manifest_epoch.csv"):
    for r in csv.DictReader(open(CAP / m)):
        if r["sha256"]:
            MAN[r["file"]] = (m, r["url"], r["sha256"])


def text(f):
    b = (CAP / f).read_bytes()
    assert hashlib.sha256(b).hexdigest() == MAN[f][2], f
    if f.endswith(".csv"):
        return re.sub(r"\s+", " ", b.decode("utf-8"))
    t = b.decode("utf-8", errors="replace")
    t = re.sub(r"(?is)<script.*?</script>|<style.*?</style>", " ", t)
    t = re.sub(r'(?is)<[^>]*?(?:aria-label|alt)="([^"]*)"[^>]*>', r" \1 ", t)   # keep chart alt / aria text
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", t)))


def cap_note(f, indep, group):
    m, url, sha = MAN[f]
    return (f"Capture: captures_2026-12-06/{f} ({m}), sha256 {sha}; quote checked in the capture by "
            f"research/CONVOUT/make_claims_convout.py. Independence group: {group}. CTS/IFP-independent: {indep}. Lane CONVOUT, "
            f"D-RS-CONVOUT-02.")


rows = []


def add(cid, f, quote, grade, quantity, item, value="", low="", high="", unit="", as_of="", title="", date="", loc="",
        quote_en="", stype="", prov="independent", indep="yes", group="", notes="", derivation="", depends="", supersedes=""):
    t = text(f)
    for q in quote.split(" [...] "):
        assert re.sub(r"\s+", " ", q) in t, (cid, q[:80])
    rows.append(dict(claim_id=cid, quantity=quantity, item=item, value=value, low=low, high=high, unit=unit,
                     uncertainty_type="point" if not low else "range", as_of=as_of, source_title=title, url=MAN[f][1], date=date,
                     page_or_figure=loc, quote=quote, quote_en=quote_en, source_type=stype, provenance=prov, grade=grade,
                     derivation=derivation, depends_on=depends, verifier_status="unverified", verifier_notes="",
                     supersedes=supersedes, notes=(notes + " " if notes else "") + cap_note(f, indep, group)))


EPR = "2da2d6138c805565.html"
T_EPR = "Epoch AI (Somala), Will Huawei catch up to Nvidia by 2030? (Huawei's roadmap to 2031), 2026-09-04, updated 2026-09-24"
add("CONVOUT-EPR-001", EPR, "Huawei’s estimated 2026 production of 1.5 million units translates to 880,000 H100-equivalents (H100e) of compute.",
    "C", "Huawei Ascend production 2026 (Epoch estimate), units and H100e (dense 8-bit)", "Huawei Ascend, all models, 2026",
    "880000", unit="H100e", as_of="2026", title=T_EPR, date="2026-09-24", loc="Production volume", stype="research report",
    group="SemiAnalysis (Epoch's Huawei volumes are synthesized mainly from SemiAnalysis; main's ruling 6 Dec)",
    notes="Huawei only. 1.5M units = 880,000 H100e: 0.587 H100e a unit over the year. Graded C under main's ruling (Huawei 2026 volumes not traced to a documented basis).")
add("CONVOUT-EPR-002", EPR, "of the roughly 1.5 million Ascend units we estimate for 2026, only about 240,000 use domestic HBM, while another 750,000 use less advanced non-HBM memory",
    "C", "Huawei Ascend 2026 units by memory: domestic HBM ~240,000; non-HBM ~750,000 (of ~1.5M)", "Huawei Ascend 2026 memory split",
    "240000", unit="chip", as_of="2026", title=T_EPR, date="2026-09-24", loc="HBM section", stype="research report",
    group="SemiAnalysis", notes="Context: the remaining ~510k use stockpiled or smuggled foreign HBM.")
add("CONVOUT-EPR-003", EPR, "Huawei at 0.1M in 2026, 0.4M in 2027, and 1.5M in 2028",
    "C", "Huawei AI compute production with domestic (CXMT + XMC) HBM only, H100e a year: 0.1M (2026), 0.4M (2027), 1.5M (2028)",
    "Huawei, domestic-HBM-only scenario", "400000", unit="H100e", as_of="2027", title=T_EPR, date="2026-09-24",
    loc="chart 'With domestic HBM only...' (alt text)", stype="research report", group="SemiAnalysis (CXMT HBM path)",
    notes="A scenario floor, not an estimate: excludes the stockpile, smuggled HBM and (from context) the non-HBM 950PR. 0.4M a year = 0.1M H100e a quarter in 2027.")
HUB = "4c48ae69a393301d.csv"
T_HUB = "Epoch AI, Data on AI chip sales: timelines by chip (CSV, data updated 2026-12-02)"
add("CONVOUT-EHUB-001", HUB, "Q1 2026 Ascend 910C,Huawei,2026-01-01,2026-03-31,,256783,83000,467000,202416.0,65000.0,368000.0 [...] Q2 2026 Ascend 910C,Huawei,2026-04-01,2026-06-30,,171188,55000,311000,134944.0,44000.0,245000.0 [...] Q2 2026 Ascend 950PR,Huawei,2026-04-01,2026-06-30,,138000,108000,168000,69732.0,55000.0,85000.0",
    "C", "Huawei Ascend H100e sold in 2026H1 (Epoch hub rows): Q1 202,416; Q2 134,944 + 69,732 = 204,676; H1 407,092 H100e on 565,971 units",
    "Huawei Ascend 2026H1", "407092", unit="H100e", as_of="2026H1", title=T_HUB, date="2026-12-02", loc="rows Q1/Q2 2026 Ascend 910C, Q2 2026 Ascend 950PR",
    stype="dataset", group="SemiAnalysis", derivation="202,416 + 134,944 + 69,732 = 407,092 H100e; units 256,783 + 171,188 + 138,000 = 565,971",
    notes="Same rows as Q4-1-005 / Q4-1-006 (no Q3/Q4 2026 Huawei rows as of 2026-12-02). Graded C (main's ruling).")
add("CONVOUT-EHUB-002", HUB, "2026 Q1 - Siyuan 590,Cambricon,2026-01-01,2026-03-31,,47922,43500,52800,12398.0,11300.0,13700.0 [...] 2026 Q2 - Siyuan 590,Cambricon,2026-04-01,2026-06-30,,47795,42700,53400,12365.0,11100.0,13800.0",
    "B", "Cambricon Siyuan 590 H100e sold, 2026Q1 12,398 and 2026Q2 12,365 (Epoch revenue model)", "Cambricon 2026H1",
    "12398", "11100", "13800", unit="H100e", as_of="2026H1", title=T_HUB, date="2026-12-02", loc="rows 2026 Q1/Q2 - Siyuan 590",
    stype="dataset", group="Cambricon filings (Epoch revenue model anchored on the 2025 annual report)",
    notes="B at best (ASP assumptions; main's ruling). Huawei + Cambricon 2026Q1 0.2148M, Q2 0.2170M H100e.")
METH = "7665326e3d48d219.html"
T_METH = "Epoch AI, AI chip sales documentation: methodology"
add("CONVOUT-EMETH-001", METH, "The U.S. Commerce Department offered a much lower figure—just 200,000 total Ascends. This number is out of step with other estimates and may be scoped to chips produced entirely in China’s indigenous supply chain.",
    "B", "Epoch's treatment of the US Commerce 200k Ascend figure for 2025 (set aside as out of step)", "Huawei Ascend 2025 (method)",
    "200000", unit="chip", as_of="2025", title=T_METH, loc="Huawei section", stype="methodology", group="Epoch method",
    notes="Recorded against CONVOUT-KES-001 (A): the tension is not resolved by Epoch's view (main's ruling).")
add("CONVOUT-EMETH-002", METH, "For 2025, Cambricon’s annual report discloses total units produced (127,673) and total units sold (117,436) across all product lines.",
    "B", "Cambricon 2025 units produced 127,673 and sold 117,436 (annual report, as Epoch relays it): the anchor of Epoch's Cambricon rows",
    "Cambricon 2025 units", "117436", unit="chip", as_of="2025", title=T_METH, loc="Cambricon section", stype="methodology",
    group="Cambricon filings", notes="The annual report itself would be A; this is Epoch's relay (B).")
KES = "f3fb555cbc205326.html"
add("CONVOUT-KES-001", KES, "So our assessment is that Huawei's Ascend chip production capacity for 2025 will be at or below 200,000.",
    "A", "US Commerce (Under Secretary Kessler): Huawei Ascend production capacity for 2025 at or below 200,000 chips",
    "Huawei Ascend 2025 capacity", "200000", unit="chip", as_of="2025", prov="official",
    title="House Foreign Affairs Committee hearing, 12 June 2025 (GPO transcript CHRG-119hhrg62140), testimony of Jeffrey Kessler",
    date="2025-06-12", loc="Mr. Kessler's answer", stype="government transcript", group="US government",
    notes="Tension: Epoch (CONVOUT-EMETH-001) sets it aside as out of step (Epoch ~800k units in 2025); possibly scoped to indigenous-supply-chain chips. Not resolved here; 2025, so context only for 2027Q1.")
XU = "151f59760d1beca1.html"
T_XU = "Economic Observer (经济观察网), Eric Xu (徐直军) media roundtable, 2026-12-01"
add("CONVOUT-XU-001", XU, "基于昇腾950DT的超节点则主要用于训练场景，目前还在测试中，规模供货预计在今年底或明年初。",
    "A", "Huawei (rotating chairman Eric Xu): Ascend 950DT SuperPoD still in testing; volume supply expected end-2026 or early 2027",
    "Huawei Ascend 950DT timing", unit="", as_of="2026-12-01", prov="official", title=T_XU, date="2026-12-01", loc="roundtable report",
    quote_en="The 950DT-based SuperPoD is mainly for training, is still in testing, and volume supply is expected at the end of this year or the start of next year.",
    stype="company statement (news report)", group="Huawei",
    notes="The HBM-based 950DT is only starting volume supply at 2027Q1.")
add("CONVOUT-XU-002", XU, "昇腾950率先推出的是PR版本，主要面向推理场景，目前上市体量还不算大。 [...] 现在能产多少就供应多少，我们希望产业链加快扩产，快一点、多产一点。",
    "A", "Huawei (Eric Xu): the 950PR came first and its volumes are not yet large; Huawei supplies as much as it can produce",
    "Huawei Ascend 950PR volume, supply-bound", as_of="2026-12-01", prov="official", title=T_XU, date="2026-12-01", loc="roundtable report",
    quote_en="The Ascend 950 launched first in its PR version, mainly for inference; its market volume is not yet large. [...] We supply as much as we can produce; we hope the supply chain expands faster.",
    stype="company statement (news report)", group="Huawei")
JT = "ce5f222afca08a4e.html"
add("CONVOUT-BBG-001", JT, "The Chinese company plans to make about 600,000 of its marquee 910C Ascend chips next year, roughly double this year’s level [...] will raise output for its Ascend product line in 2026 to as many as 1.6 million dies",
    "C", "Huawei 2026 plan (Bloomberg, anonymous): about 600,000 910C; Ascend line up to 1.6M dies", "Huawei Ascend 2026 plan",
    "600000", unit="chip", as_of="2026 (plan, reported 2025-09-29)", prov="unclear or leaked",
    title="Bloomberg (Yuan Gao), via The Japan Times 2025-09-30: Huawei to double output of top AI chip as Nvidia wavers in China",
    date="2025-09-30", loc="paras 2-3", stype="news", group="Bloomberg (anonymous sources)",
    notes="A plan from anonymous sources (C). Same claim as Q4-1-023 / Q6-2-018; this row adds the 6 Dec capture of a syndicated copy (Bloomberg's own page 403).")
TL = "b919f38c26d1c58b.html"
add("CONVOUT-RTR-001", TL, "Huawei plans to ship about 750,000 950PRs this year, according to two of the people.",
    "C", "Huawei 2026 plan (Reuters, anonymous): about 750,000 Ascend 950PR shipped", "Huawei 950PR 2026 plan", "750000", unit="chip",
    as_of="2026 (plan, reported 2026-03-27)", prov="unclear or leaked",
    title="Reuters via TimesLive 2026-03-27: ByteDance, Alibaba show keen interest in Huawei's new AI chip", date="2026-03-27",
    stype="news", group="Reuters (anonymous sources)", notes="Same claim as RT20b-014; 6 Dec capture of the syndicated copy (Reuters 401).")
WG = "20f794502eb3c216.html"
add("CONVOUT-BRK-001", WG, "今年昇腾整体出货量约130万—140万卡， 其中 950系列合计约90万卡 （950PR约75万—76万卡、其余约15万卡）、910系列约40万卡。 明年出货规划约300万卡 。当前HBM缺口较大，仍需多渠道拿货，是明年产能爬坡的主要约束。 [...] 新一代960预计明年一季度回片， 市场二季度启动、七月中下旬开始放量",
    "C", "Broker note (明远投研, 2026-12-01): Ascend 2026 shipments ~1.3-1.4M cards (950 ~0.9M, 910 ~0.4M); 2027 plan ~3M; HBM the main constraint; 960 volume from mid/late July 2027",
    "Huawei Ascend shipments 2026, plan 2027", "1350000", "1300000", "1400000", unit="chip", as_of="2026", prov="unclear or leaked",
    title="明远投研, 华为昇腾产业更新汇报 (wogoo), 2026-12-01", date="2026-12-01", stype="broker note", group="broker channel notes",
    notes="Anonymous broker channel check. 2026 at 0.9M x 0.505 + 0.4M x 0.76 = 0.76M H100e (0.19 a quarter).")
DC = "0a29c3dc40d4e78d.html"
add("CONVOUT-BRK-002", DC, "2026年出货约910系列30余万颗、950系列约65万颗，以950PR为主，950DT占比不高。2027年规划总出货200万颗量级甚至更高",
    "C", "Broker call summary (稻草财经, 2026-12-04): 2026 Ascend shipments 910 >0.3M + 950 ~0.65M (mostly 950PR); 2027 plan ~2M or more",
    "Huawei Ascend shipments 2026, plan 2027", "950000", unit="chip", as_of="2026", prov="unclear or leaked",
    title="稻草财经, 国产AI芯片龙头（昇腾）电话会纪要总结, 2026-12-04", date="2026-12-04", stype="broker note", group="broker channel notes")
EM = "b09b218718034c3c.html"
add("CONVOUT-BRK-003", EM, "2026 年昇腾芯片总出货量已从最初预计的 95 万颗，上修至115–120 万颗，其中昇腾 950 预计出货 80 万颗。",
    "C", "Channel note (eastmoney, 2026-03-11): 2026 Ascend shipments revised from 0.95M to 1.15-1.2M, of which 950 0.8M",
    "Huawei Ascend shipments 2026 (expectation)", "1175000", "1150000", "1200000", unit="chip", as_of="2026", prov="unclear or leaked",
    title="东方财富 财富号, 昇腾芯片调研纪要, 2026-03-11", date="2026-03-11", stype="broker note", group="broker channel notes")

# --- derived rows -------------------------------------------------------------------------------------------------------------
E26, H1, U26, UH1 = 880000, 407092, 1500000, 565971
UH2 = U26 - UH1
H2 = E26 - H1
per_unit = H2 / UH2
hq = H2 / 2 / 1e6
chain = (hq + 0.06) * 0.36 / 0.34
assert abs(per_unit - 0.5063) < 1e-3 and abs(chain - 0.3139) < 1e-3
rows.append(dict(claim_id="Q4-D-006-c1", quantity="Domestic AI chip output per quarter at 2027Q1 (all vendors), H100e",
    item="ascend_output", value=f"{chain:.3f}", low="", high="", unit="", uncertainty_type="point", as_of="2027-03-31",
    source_title="Verifier derivation (Q4-D-006), per-unit factor corrected (lane CONVOUT)", url="", date="2026-12-06",
    page_or_figure="", quote="", quote_en="", source_type="derivation", provenance="independent", grade="C",
    derivation=(f"Corrects Q4-D-006's ~0.6 H100e a unit for Epoch's 2026H2 Huawei units. Epoch's own figures: 2026 1,500,000 units = 880000 "
                f"H100e (CONVOUT-EPR-001); 2026H1 407092 H100e on 565,971 units (CONVOUT-EHUB-001); so 2026H2 = 934,029 units and "
                f"880000 - 407092 = 472,908 H100e = {per_unit:.3f} a unit (the 950PR's 0.505; the stockpile 910Cs were sold in H1), not 0.6. "
                f"Huawei 2026H2 = 472,908 / 2 = {hq:.4f} M H100e a quarter (was 0.28). Q4-D-006's chain, its own judgements held fixed: "
                f"(Huawei {hq:.4f} + Cambricon/others 0.06) x its rise into 2027 (central 0.36 over its 2026H2 sum 0.34) = "
                f"{hq + 0.06:.4f} x 0.36 / 0.34 = {chain:.3f}."),
    depends_on="Q4-D-006;CONVOUT-EPR-001;CONVOUT-EHUB-001", verifier_status="corrected", verifier_notes="", supersedes="Q4-D-006",
    notes=("Census-correction rule item 1 (CONVENTIONS.md section 2): an arithmetic error in the derivation behind conv.output_mh100e_q's "
           "central (the per-unit factor; flagged by the RVOL verifier on 2026-10-27, 'the central used 0.6 H100e a unit where Epoch's 2026 "
           "rows imply 0.51', never filed as a correction). Low and high of Q4-D-006 (B9b 0.30; Goldman 0.50) are not recomputed here. "
           "Lane CONVOUT, D-RS-CONVOUT-02a.")))
# The stated bridge from 2026 actuals to 2027Q1 (four paths; spread, not percentiles)
g = (1300000 / 986000) ** 0.375
p1, p2 = 0.293, 0.271
p3 = (hq + 0.073) * g
p4 = chain
paths = sorted([p1, p2, p3, p4])
med = (paths[1] + paths[2]) / 2
rows.append(dict(claim_id="CONVOUT-D-002", quantity="China's domestic AI chip output at 2027Q1 (all designers, Epoch's dense 8-bit H100e), M H100e a quarter: the stated bridge from 2026 actuals",
    item="Chinese AI chips, all designers", value=f"{med:.3f}", low=f"{min(paths):.3f}", high=f"{max(paths):.3f}", unit="",
    uncertainty_type="range", as_of="2027Q1", source_title="derivation (lane CONVOUT) on IFP 2026/2027 totals, Epoch's 2026 actuals and Q4-D-006-c1",
    url="", date="2026-12-06", page_or_figure="", quote="", quote_en="", source_type="derivation", provenance="independent", grade="C",
    derivation=(f"Four paths to the middle of 2027Q1. (1) IFP's 2026 and 2027 quarterly averages, log-linear: 0.293 (ROUT-010). (2) The "
                f"measured 2026H1 (0.276, RVOL-031) with IFP's 2026 remainder, linear to 2027's average: 0.271 (ROUT-010). (3) Epoch's 2026H2 "
                f"Huawei rate ({hq:.4f}, Q4-D-006-c1) + the measured non-Huawei 2026H1 rate 0.073 (RVOL-031) grown at IFP's 2026->2027 rate "
                f"(1.3/0.986 a year) over the 0.375 year from mid-2026H2 to mid-2027Q1 (x {g:.4f}): {p3:.3f}. (4) Q4-D-006-c1's chain: "
                f"{p4:.3f}. Spread {min(paths):.3f}-{max(paths):.3f}, median {med:.3f}. Timing: 2027Q1 is not above the trend in any source "
                f"that addresses it: the 950DT reaches volume supply only around the turn of 2026/27 (CONVOUT-XU-001, A), the 950PR's volume "
                f"is 'not yet large' (CONVOUT-XU-002, A), the 960 reaches volume from July 2027 (CONVOUT-BRK-001, C), HBM is the constraint "
                f"(CONVOUT-BRK-001), and the stockpile 910C channel is zero in 2027 (ROUT-006, RHBM2-012)."),
    depends_on="ROUT-010;RVOL-031;Q4-D-006-c1;ROUT-001;ROUT-002;CONVOUT-XU-001;CONVOUT-XU-002;CONVOUT-BRK-001",
    verifier_status="unverified", verifier_notes="", supersedes="", notes="Ends are the paths' spread, not percentiles. Lane CONVOUT, D-RS-CONVOUT-02a."))

cols = ["claim_id", "quantity", "item", "value", "low", "high", "unit", "uncertainty_type", "as_of", "source_title", "url", "date",
        "page_or_figure", "quote", "quote_en", "source_type", "provenance", "grade", "derivation", "depends_on", "verifier_status",
        "verifier_notes", "supersedes", "notes"]
with open(OUT, "w", newline="") as fh:
    w = csv.DictWriter(fh, cols, lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
print(f"{len(rows)} claims -> {OUT}; per unit {per_unit:.4f}; huawei H2 {hq:.4f}/q; chain {chain:.4f}; paths {[round(p,4) for p in paths]}; median {med:.4f}")
