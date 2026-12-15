"""Lane parts215 (D-RS-P215-01 / -01a): writes research/FADEEV2/claims_215.csv, the evidence rows of Quinn's
asml_spare_parts_china.md (6 Dec 2026; main's note 215), collection FADEEV2, ids FADE-215-<nn> (lane fadereach writes other
FADEEV2 ids, so the prefix keeps them apart). Grades are the file's own; a split grade ("A/B", "C/D", "A/C") goes in at the lower
letter with the split in the notes. Rows are read from evkit captures this lane made (capture_id; URL taken from the evkit index so
it is the capture's own). A row whose quote this lane did not capture is flagged UNVERIFIED (D-RS-P215-01a). Items already in the
evidence table are NOT re-entered: they are listed as pointers in validation/restructure/parts215/PARTS215_POINTERS.csv and named in
the related rows' notes. Derived rows are computed here from the read values (no number typed twice). Run from the repository root.

Every row is CONTEXT ONLY: not on any row's basis; it cannot narrow a range or move a central under CONVENTIONS section 2(a)."""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
COLS = ["claim_id", "quantity", "item", "value", "low", "high", "unit", "uncertainty_type", "as_of", "source_title", "url", "date",
        "page_or_figure", "quote", "quote_en", "source_type", "provenance", "grade", "derivation", "depends_on", "verifier_status",
        "verifier_notes", "supersedes", "notes", "capture_id", "corpus_sha256"]
URL = {}
for line in open(ROOT / "evidence/evkit/store/index.jsonl", encoding="utf-8"):
    r = json.loads(line)
    URL.setdefault(r["cid"], r["url"])

FILE = "Quinn's asml_spare_parts_china.md (6 Dec 2026)"
NOTE = "Lane parts215, D-RS-P215-01 (note 215; " + FILE + " {s})."
CTX = " Context only for {p}: not on the row's basis; cannot narrow a range or move a central under CONVENTIONS section 2(a)."
FLAG = ("FLAG UNVERIFIED (P215-01a): quote not captured by this lane; awaiting sourcing/captures_2026-12-06/manifest.csv. "
        "Cannot move a value or support a suggested action. ")
PARTS = "litho.light_src.*, litho.stage_optics.*, litho.gen_spares.*, stock.cover_months / cover_scale"
rows = []
N = [0]


def add(cap=None, flagged=False, **k):
    N[0] += 1
    r = {c: "" for c in COLS}
    r.update(verifier_status="unverified", provenance="independent", claim_id=f"FADE-215-{N[0]:02d}")
    r.update({a: str(b) for a, b in k.items()})
    if cap:
        r["capture_id"] = cap
        r["url"] = URL[cap]
    if flagged:
        r["notes"] = FLAG + r["notes"]
    rows.append(r)
    return r["claim_id"]


# ---------------------------------------------------------------- 1.1 Comtrade, China-reported imports (USD)
CT = dict(source_title="UN Comtrade public API (preview): China (156) imports, flow M, HS 848690 / 848620", source_type="official statistics",
          provenance="official", grade="A", unit="USD m (CIF)", uncertainty_type="point (customs value)")
CTN = (" China-reported (CIF). 848690 covers parts for ALL 8486 machines, not lithography only (no litho split before China's 2026 "
       "10-digit code 8486909910).")
COMTRADE = {  # year: (capture, tools 848620 [idx, value], parts 848690 [idx, value])  values as served, read from the capture
    2017: ("C-b8c553f71a1deef5", (0, 993138716.0), (1, 44677336.0)),
    2018: ("C-72cfd49310b1f90d", (0, 2416524715.0), (1, 95364173.0)),
    2019: ("C-77c8b10bc56a607f", (0, 1588422743.0), (1, 63704977.0)),
    2020: ("C-11c6ecf35605bd79", (0, 2624290280.0), (1, 91272624.0)),
    2021: ("C-514c7f4d8141361b", (0, 3239403114.0), (1, 122709433.0)),
    2022: ("C-69893e3164a86f66", (0, 2563856719.0), (1, 111984966.0)),
    2023: ("C-aa9cdd02fec31752", (0, 7241694072.0), (1, 174894858.0)),
    2024: ("C-3c369e37686426d2", (0, 9531226511.0), (1, 218187612.0)),
    2025: ("C-c289741142dca422", (0, 9814533535.0), (1, 275022074.0)),
}
ids_ct = {}
for y, (cap, tools, parts) in COMTRADE.items():
    ptr = " Pointer: B17-007 (nl.import_share.sme_parts) states the 2022 and 2025 dollar values in its notes; this row is the captured series point." if y in (2022, 2025) else ""
    ids_ct[("parts", y)] = add(cap, quantity=f"China imports of HS 848690 (parts for 8486 machines) from the Netherlands, {y}",
                               item="CN imports HS 848690 from NL", value=round(parts[1] / 1e6, 1), as_of=str(y), date=str(y),
                               page_or_figure=f"data[{parts[0]}] record, partnerCode 528, cmdCode 848690",
                               quote=f"$.data[{parts[0]}].primaryValue: {parts[1]}",
                               notes=NOTE.format(s="1.1") + CTN + ptr + CTX.format(p=PARTS), **CT)
    ids_ct[("tools", y)] = add(cap, quantity=f"China imports of HS 848620 (litho-class tools) from the Netherlands, {y} (memo)",
                               item="CN imports HS 848620 from NL", value=round(tools[1] / 1e6, 1), as_of=str(y), date=str(y),
                               page_or_figure=f"data[{tools[0]}] record, partnerCode 528, cmdCode 848620",
                               quote=f"$.data[{tools[0]}].primaryValue: {tools[1]}",
                               notes=NOTE.format(s="1.1") + " Memo: the denominator for parts-to-tool ratios." + CTX.format(p=PARTS), **CT)
OTHER = {2021: ("C-07cf06519adbf10a", {0: 7018755540.0, 392: 1477517445.0, 842: 2942965958.0}),
         2025: ("C-0ecabdef7307ac93", {0: 5737816405.0, 392: 1606483886.0, 842: 806076595.0})}
PN = {0: "the world", 392: "Japan", 842: "the United States"}
IDX = {0: 0, 392: 1, 842: 2}
for y, (cap, vals) in OTHER.items():
    for p, v in vals.items():
        ids_ct[(p, y)] = add(cap, quantity=f"China imports of HS 848690 from {PN[p]}, {y}", item=f"CN imports HS 848690 from {PN[p]}",
                             value=round(v / 1e6, 1), as_of=str(y), date=str(y),
                             page_or_figure=f"data[{IDX[p]}] record, partnerCode {p}, cmdCode 848690",
                             quote=f"$.data[{IDX[p]}].primaryValue: {v}",
                             notes=NOTE.format(s="1.1, bottom line 2") + CTN + (" US-origin parts include the Cymer light-source route; "
                             "Japan the Gigaphoton route." if p in (392, 842) else "") + CTX.format(p=PARTS + ", litho.light_src lever shares"), **CT)
ratio = {y: COMTRADE[y][2][1] / COMTRADE[y][1][1] for y in (2021, 2022, 2023, 2024, 2025)}
cum = lambda y: sum(COMTRADE[k][1][1] for k in COMTRADE if k <= y)
add(quantity="NL-origin parts (HS 848690) as a share of the same year's NL-origin tool imports (HS 848620), China-reported, 2021-2025; and "
    "as a share of cumulative tool imports since 2017 (2021 and 2025)", item="CN parts-to-tool ratio, NL origin",
    value=round(ratio[2025], 4), low=round(min(ratio.values()), 4), high=round(max(ratio.values()), 4), unit="share",
    uncertainty_type="arithmetic (value: 2025; low/high: 2021-25 range)", as_of="2025", grade="A", provenance="independent",
    source_title="Lane parts215 arithmetic on the captured Comtrade series (FADE-215 Comtrade rows)", date="2026-12-06", source_type="derivation",
    depends_on=";".join(ids_ct[(k, y)] for y in range(2017, 2026) for k in ("parts", "tools")),
    derivation="; ".join(f"{y}: {COMTRADE[y][2][1]/1e6:.1f}/{COMTRADE[y][1][1]/1e6:.1f} = {ratio[y]:.3f}" for y in ratio) +
    f"; cumulative: 2021 {COMTRADE[2021][2][1]/1e6:.1f}/{cum(2021)/1e6:.0f} = {COMTRADE[2021][2][1]/cum(2021):.4f}, "
    f"2025 {COMTRADE[2025][2][1]/1e6:.1f}/{cum(2025)/1e6:.0f} = {COMTRADE[2025][2][1]/cum(2025):.4f}",
    notes=NOTE.format(s="1.1, bottom line 1") + " Arithmetic only (the file's 3.8/4.4/2.4/2.3/2.8% and 1.1%/0.7%). Parts did not keep "
    "pace with the installed base." + CTN + CTX.format(p=PARTS))

# ---------------------------------------------------------------- 1.2 Eurostat, NL-reported exports to China (EUR)
ES = dict(source_title="Eurostat Comext DS-045409 (API): reporter NL, partner CN, flow 2 (exports), VALUE_IN_EUROS",
          source_type="official statistics", provenance="official", grade="A", unit="EUR m", uncertainty_type="point (trade value)")
ANN = "C-68ebe940a8f7cb50"
ANNV = {2019: 161765808, 2020: 138216416, 2021: 154012035, 2022: 143374765, 2023: 227966502, 2024: 318382004, 2025: 367465421}
ids_es = {}
for i, (y, v) in enumerate(ANNV.items()):
    if y >= 2022:       # B17-012's notes carry 2022-2025 (EUR 143m, 228m, 318m, 367m): pointer, no second row
        continue
    ids_es[y] = add(ANN, quantity=f"Netherlands exports of HS 848690 to China, {y} (annual)", item="NL exports HS 848690 to CN (annual)",
                    value=round(v / 1e6, 1), as_of=str(y), date=str(y), page_or_figure=f"value index {i} (time {y})",
                    quote=f"$.value.{i}: {v}", notes=NOTE.format(s="1.2") + " 2022-2025 are in B17-012's notes (pointer, no second "
                    "row); the same capture holds them (value index 3-6)." + CTX.format(p=PARTS), **ES)
MON = "C-98eb02c623807673"
MONTHS = [f"2025-{m:02d}" for m in range(1, 13)] + [f"2026-{m:02d}" for m in range(1, 10)]
TOOLS_M = [344492097, 671399577, 441427517, 261991576, 464831170, 656391305, 552679879, 442908112, 1003355636, 511700861, 635115084,
           1328771859, 11963260, 274712908, 370118241, 27469177, 30913692, 421916312, 484446462, 693313166, 671533305]
PARTS_M = [23362634, 25493746, 25378760, 20411586, 20472111, 13052596, 25540156, 25527767, 37941322, 34019659, 47095220, 69169864,
           18131633, 40208776, 28633295, 33555939, 27016636, 22255973, 25165952, 42352411, 42512523]
ids_m = {}
for prod, series, off in (("848620", TOOLS_M, 0), ("848690", PARTS_M, len(MONTHS))):
    for j, (m, v) in enumerate(zip(MONTHS, series)):
        ids_m[(prod, m)] = add(MON, quantity=f"Netherlands exports of HS {prod} ({'tools' if prod == '848620' else 'parts'}) to China, {m}",
                               item=f"NL exports HS {prod} to CN (monthly)", value=round(v / 1e6, 1), as_of=m, date=m,
                               page_or_figure=f"value index {off + j} (product {prod}, time {m})", quote=f"$.value.{off + j}: {v}",
                               notes=NOTE.format(s="1.2") + " New: monthly to September 2026 (B17 ran to July 2026, annual)." +
                               CTX.format(p=PARTS), **ES)
s = lambda ser, a, b: sum(ser[MONTHS.index(a):MONTHS.index(b) + 1])
p25, p26 = s(PARTS_M, "2025-01", "2025-09"), s(PARTS_M, "2026-01", "2026-09")
t25, t26 = s(TOOLS_M, "2025-01", "2025-09"), s(TOOLS_M, "2026-01", "2026-09")
q4 = s(PARTS_M, "2025-10", "2025-12")
y25 = s(PARTS_M, "2025-01", "2025-12")
dep_m = ";".join(ids_m[k] for k in ids_m)
DS = dict(grade="A", provenance="independent", source_type="derivation", date="2026-12-06",
          source_title="Lane parts215 arithmetic on the captured Eurostat monthly series (FADE-215 Eurostat rows)", depends_on=dep_m)
add(quantity="NL parts exports to China, January-September 2026 vs the same months of 2025 (EUR m and growth)", item="NL parts exports to "
    "CN, Jan-Sep y/y", value=round(p26 / 1e6, 1), low=round(p25 / 1e6, 1), unit="EUR m", uncertainty_type="arithmetic (value: 2026; low: 2025)",
    as_of="2026-09", derivation=f"2026 Jan-Sep {p26/1e6:.1f} vs 2025 Jan-Sep {p25/1e6:.1f}: {p26/p25-1:+.1%}",
    notes=NOTE.format(s="1.2") + " The file's +29%." + CTX.format(p=PARTS), **DS)
add(quantity="NL tool exports (HS 848620) to China, January-September 2026 vs 2025 (EUR m and growth)", item="NL tool exports to CN, Jan-Sep y/y",
    value=round(t26 / 1e6, 1), low=round(t25 / 1e6, 1), unit="EUR m", uncertainty_type="arithmetic (value: 2026; low: 2025)", as_of="2026-09",
    derivation=f"2026 Jan-Sep {t26/1e6:.1f} vs 2025 Jan-Sep {t25/1e6:.1f}: {t26/t25-1:+.1%}",
    notes=NOTE.format(s="1.2") + " The file's -38% (its bottom line says 'more than half'; the arithmetic gives -38%)." + CTX.format(p=PARTS), **DS)
add(quantity="NL parts exports to China as a share of tool exports, January-September 2026 vs 2025", item="NL parts/tools ratio, Jan-Sep",
    value=round(p26 / t26, 4), low=round(p25 / t25, 4), unit="share", uncertainty_type="arithmetic (value: 2026; low: 2025)", as_of="2026-09",
    derivation=f"{p26/1e6:.1f}/{t26/1e6:.1f} = {p26/t26:.3f} (2026); {p25/1e6:.1f}/{t25/1e6:.1f} = {p25/t25:.3f} (2025)",
    notes=NOTE.format(s="1.2") + " The file's 9.4% vs 4.5%." + CTX.format(p=PARTS), **DS)
add(quantity="NL parts exports to China in Q4 2025 and its share of the 2025 total", item="NL parts exports to CN, Q4 2025", value=round(q4 / 1e6, 1),
    unit="EUR m", uncertainty_type="arithmetic", as_of="2025-12", derivation=f"Oct-Dec 2025 = {q4/1e6:.1f}; share of 2025 ({y25/1e6:.1f}) = {q4/y25:.1%}",
    notes=NOTE.format(s="1.2") + " The file's EUR 150m, 41%." + CTX.format(p=PARTS), **DS)

# ---------------------------------------------------------------- 1.3 China's litho-parts tariff line
add("C-9eb663f9e2388d4b", quantity="China's 2026 tariff: a 10-digit code for parts and accessories of photolithography equipment (8486909910)",
    item="CN litho-parts customs code", unit="", uncertainty_type="qualitative", as_of="2026", date="2026",
    source_title="terms.lawnwing.com, HS 8486909910 (tariff database)", page_or_figure="page text",
    quote="10 位海关编码是 8486909910", quote_en="the 10-digit customs code is 8486909910", source_type="tariff database", grade="C",
    notes=NOTE.format(s="1.3") + " The file grades A/C (tariff-database excerpts; the official tariff PDF not opened): entered at C. "
    "The 10-digit series by origin is not public (stats.customs.gov.cn needs a slider captcha; not retrieved). If Quinn pulls it by "
    "hand (note 215 section 3) it replaces the litho-share assumption in PARTS215_COVER.csv." + CTX.format(p="stock.cover_months / cover_scale"))
add("C-dce923d8e690da1b", quantity="84869099.00 abolished; 84869099.10 is parts and accessories of photolithography equipment for "
    "semiconductor devices or ICs", item="CN litho-parts customs code", unit="", uncertainty_type="qualitative", as_of="2026", date="2026",
    source_title="i5a6.com HS code lookup, 84869099", page_or_figure="page text", quote="光刻设备用零件及附件",
    quote_en="parts and accessories of photolithography equipment", source_type="tariff database", grade="C",
    notes=NOTE.format(s="1.3") + " '已作废' (abolished) is on the same page for 84869099.00." + CTX.format(p="stock.cover_months / cover_scale"))

# ---------------------------------------------------------------- 1.4 stockpiling reporting
add("C-cd8d62b17e27565e", quantity="Chinese chip firms stockpiling equipment, spare parts and materials ahead of the US-Japan-Netherlands "
    "tightening (Feb 2023; anonymous sources)", item="spares stockpiling (qualitative)", unit="", uncertainty_type="qualitative",
    as_of="2023-02-24", date="2023-02-24", source_title="South China Morning Post, 24 Feb 2023: Tech war: Chinese chip firms stockpile equipment "
    "ahead of US-Japan-Netherlands agreement tightening", page_or_figure="article text",
    quote="Chinese semiconductor companies are scrambling to stockpile chip-making equipment, spare parts and other related materials",
    source_type="news", grade="B", notes=NOTE.format(s="1.4") + " B (solid reporting, anonymous sources). No quantity, no months of cover." +
    CTX.format(p="stock.cover_months / cover_scale"))
add(None, flagged=True, quantity="ASML CFO rules out earlier stockpiling of systems in China (tools, not spares; Oct 2025)",
    item="tool stockpiling denial (qualitative)", unit="", uncertainty_type="qualitative", as_of="2025-10-15", date="2025-10-15",
    url="https://www.reuters.com/world/asia-pacific/asml-cfo-says-decline-china-sales-not-linked-with-previous-stockpiling-2025-10-15/",
    source_title="Reuters, 15 Oct 2025: ASML CFO says decline in China sales not linked with previous stockpiling (Roger Dassen)",
    page_or_figure="article text (search excerpt via MarketScreener)",
    quote="The reason I rule out (previous) stockpiling is because systems that we ship ... are actually in a chips factory",
    source_type="news", grade="B", provenance="official",
    notes="Capture pending: reuters.com robots.txt disallows evkit's http tier and the unblock tier is unavailable in this worktree "
    "(no Bright Data key here; 0 requests). " + NOTE.format(s="1.4") + " Named interested party; about tools, not spares." +
    CTX.format(p="stock.cover_months / cover_scale"))

# ---------------------------------------------------------------- 2 wear parts
AET = dict(source_title="China Electronic Technology (chinaaet.com / AET), 29 Mar 2024, relaying 芯智讯", date="2024-03-29",
           page_or_figure="article text", source_type="news relay")
st2 = add("C-f90417c7b07886f4", quantity="Replacement interval of the parts ASML scanners' wafer stages use for alignment and positioning",
          item="wafer-stage alignment/positioning parts life", value=2, unit="year", uncertainty_type="approximate ('generally')",
          as_of="2024-03-29", quote="ASML光刻的工件台对准定位用的部件，一般来说，两年就需要更换",
          quote_en="the parts ASML scanners' wafer stages use for alignment and positioning generally need replacing every two years",
          grade="C", notes=NOTE.format(s="2") + " C: unnamed ('据芯智讯了解'). Which model row carries stage alignment parts is checked in "
          "PARTS215_CHECKS.csv (litho.stage_optics, low 3 years)." + CTX.format(p="litho.stage_optics.mean_yr"), **AET)
add("C-f90417c7b07886f4", quantity="Scanners without after-sales maintenance may develop problems within a week (unnamed trade press)",
    item="unserviced scanner: time to first problem (qualitative)", unit="", uncertainty_type="qualitative", as_of="2024-03-29",
    quote="如果这些设备离开了售后维护，甚至可能会在一周之内就会出现问题",
    quote_en="if these tools lose after-sales maintenance, problems may appear even within a week", grade="C",
    notes=NOTE.format(s="2") + " C: unnamed, no data. Widen-only at most." + CTX.format(p="litho.service_loss, svc.* (fade; read only)"), **AET)
add("C-f90417c7b07886f4", quantity="US Under Secretary Alan Estevez: the US pushes allies not to service 'critical parts', not peripheral "
    "parts Chinese firms can repair themselves", item="servicing-ban scope (qualitative)", unit="", uncertainty_type="qualitative",
    as_of="2024-03-29", quote="我们正在推动不对这些关键部件提供服务",
    quote_en="we are pushing for these critical parts not to be serviced", grade="B", provenance="official",
    notes=NOTE.format(s="2") + " B: named official via a Chinese relay; the same piece reports he does not intend to restrict servicing "
    "of '更多中国企业能够自行修复的外围部件' (peripheral parts Chinese firms can repair)." + CTX.format(p="litho.*.lever, service scope"), **AET)
add("C-ff2816d0feda15dc", quantity="Immersion scanner (NXT:1980/2000) wafer-table edge contamination from wafer backside wear and immersion-hood "
    "residual water causes overlay defects", item="wafer-table edge wear (mechanism)", unit="", uncertainty_type="qualitative",
    as_of="2019", date="2019", source_title="Self-written CV of a former TSMC lithography equipment engineer (cake.me)",
    page_or_figure="resume text", quote="wafer table surface edge gradually becomes contaminated because wafer backside wear and the immersion hood residual water",
    source_type="CV / self-published", grade="D",
    notes=NOTE.format(s="2") + " The file grades C/D (self-written CV): entered at D. Mechanism only, no interval. Pointer: W1-171 "
    "(wafer table replaced 'after months', A)." + CTX.format(p="litho.gen_spares, svc.scanner_q1.table.drift_q (fade; read only)"))
pat = add("C-0510956adf17c058", quantity="ASML substrate-table patent: tables clamp by vacuum on burls (vacuum sheet with vacuum connections and "
          "recesses for burls)", item="ArFi wafer-table clamping type", unit="", uncertainty_type="qualitative", as_of="2023",
          date="2023-11-30", source_title="US 2023/0384694 A1 (ASML), substrate tables", page_or_figure="claims / abstract",
          quote="vacuum sheet including a plurality of vacuum connections and a plurality of recesses configured to receive a plurality of burls",
          source_type="patent", grade="A", provenance="official",
          notes=NOTE.format(s="2") + CTX.format(p="litho.gen_spares; etch.esc (kept apart)"))
add(None, quantity="Reading: NXT DUV wafer tables clamp by vacuum; electrostatic clamping is the EUV solution, so electrostatic-chuck shortages "
    "(YMTC) concern etch and deposition tools, and domestic ESC makers are no substitute for NXT wafer tables", item="ESC vs scanner table (reading)",
    unit="", uncertainty_type="judgement", as_of="2026-12-06", date="2026-12-06",
    source_title="Quinn Ennis, reading of US 2023/0384694 A1 (asml_spare_parts_china.md section 2)", source_type="derivation", grade="D",
    depends_on=pat, derivation="vacuum-on-burls clamping (the patent) -> ESC evidence is an etch/deposition story, not a scanner-table one",
    notes=NOTE.format(s="2") + " D: Quinn's inference. Pointers: FADE-203-12 (YMTC ESC), B12-068 (japan.share.esc)." +
    CTX.format(p="litho.gen_spares; etch.esc"))
ASML = dict(source_title="ASML product page, TWINSCAN NXT:1980Di", date="2026-12-06", page_or_figure="page text", source_type="company page",
            grade="A", provenance="official")
add("C-55a6a7eadb58284b", quantity="ASML NXT:1980Di: immersion hood design improvements (no life or replacement interval given)",
    item="immersion hood (no interval)", unit="", uncertainty_type="qualitative", as_of="2026-12-06",
    quote="Immersion hood design improvements widen the window to optimize defectivity",
    notes=NOTE.format(s="2") + " Replacement interval of the immersion hood: not found." + CTX.format(p="litho.stage_optics / gen_spares"), **ASML)
add("C-55a6a7eadb58284b", quantity="ASML NXT:1980Di: gas lifetime extensions and a maintenance scheduler for routine maintenance (no numbers)",
    item="laser gas / routine maintenance (no numbers)", unit="", uncertainty_type="qualitative", as_of="2026-12-06",
    quote="gas lifetime extensions", notes=NOTE.format(s="2") + " The page also names the 'maintenance scheduler'." +
    CTX.format(p="litho.light_src.*"), **ASML)

# ---------------------------------------------------------------- 3 rules (new only; the rest are pointers)
add("C-17dfa2447dc24978", quantity="Netherlands: from 1 April 2025 more technology (e.g. specific measuring and inspection equipment) under a "
    "national authorisation requirement", item="NL controls widened 2025", unit="", uncertainty_type="qualitative", as_of="2025-01-15",
    date="2025-01-15", source_title="Government.nl, 15 Jan 2025: Klever: export controls on advanced semiconductor manufacturing equipment to be tightened",
    page_or_figure="news text", quote="national authorisation requirement", source_type="government statement", grade="A", provenance="official",
    notes=NOTE.format(s="3") + CTX.format(p="scenario / lever rows (NL)"))

# ---------------------------------------------------------------- 4.1 U-Precision prospectus and reply (private PDFs)
UP = dict(source_title="U-Precision (北京华卓精科科技股份有限公司), STAR IPO prospectus (申报稿), cninfo, filed 30 Jun 2026", date="2026-06-30",
          source_type="company filing", grade="A", provenance="official")
UR = dict(source_title="U-Precision (北京华卓精科), reply to the exchange's IPO inquiry (审核问询函回复), cninfo, Sep 2026", date="2026-09-18",
          source_type="company filing", grade="A", provenance="official")
PDFN = " PDF kept as a private capture (evkit store, gitignored; never committed)."
up1 = add("C-c5b185f41785d5d1", quantity="U-Precision ESCs bought in volume by Naura, Leuven Instruments and AMEC for 12-inch deposition and etch tools",
          item="domestic ESC customers (etch/deposition)", unit="", uncertainty_type="qualitative", as_of="2026-06-30", page_or_figure="p.113 (1-1-112)",
          quote="北方华创、鲁汶仪器、中微公司等的批量采购", quote_en="bought in volume by Naura, Leuven Instruments, AMEC and others",
          notes=NOTE.format(s="4.1") + PDFN + " The same page offers ESC optimisation and refurbishment ('翻新服务'). Etch/deposition, not "
          "scanner tables." + CTX.format(p="etch.esc (kept off the scanner rows), litho.gen_spares"), **UP)
up2 = add("C-c5b185f41785d5d1", quantity="U-Precision's nano-precision motion and metrology systems (the litho dual stage line): main customers "
          "Company K and Company M", item="domestic stage customers", unit="", uncertainty_type="qualitative", as_of="2026-06-30",
          page_or_figure="p.105 (1-1-104)", quote="主要客户包括公司K、公司M 等", quote_en="main customers include Company K and Company M",
          notes=NOTE.format(s="4.1") + PDFN + " p.164 adds that this line is still at small-batch sales ('仍处于小批量销售阶段')." +
          CTX.format(p="litho.stage_optics.dom_share_end / alpha"), **UP)
add("C-c5b185f41785d5d1", quantity="U-Precision risk factor: the main customers of its stage business can already make the product themselves",
    item="stage customer self-supply", unit="", uncertainty_type="qualitative", as_of="2026-06-30", page_or_figure="p.34 (1-1-32)",
    quote="主要客户已具备相关产品的自供能力", quote_en="the main customers already have the ability to supply the product themselves",
    notes=NOTE.format(s="4.1") + PDFN + CTX.format(p="litho.stage_optics.dom_share_end / alpha"), **UP)
up4 = add("C-372ac585b4d05f69", quantity="U-Precision: apart from one complete system sold to Company M in 2025, all complete stage systems were "
          "bought by Company K", item="domestic stage customers", unit="", uncertainty_type="qualitative", as_of="2026-09-18",
          page_or_figure="p.180 (8-1-178)", quote="除2025 年度向公司M 实现销售1 套整体产品外",
          quote_en="apart from selling one complete system to Company M in 2025",
          notes=NOTE.format(s="4.1") + PDFN + " The reply calls Company K '核心产品整机装备领域的核心厂商' (a core maker of complete equipment); "
          "the file's wording '国内领先的半导体设备制造企业' was not found in the captured text." + CTX.format(p="litho.stage_optics.dom_share_end / alpha"), **UR)
add("C-372ac585b4d05f69", quantity="U-Precision: acceptance cycle of the nano-precision motion and metrology system (months), 2025 / 2024 / 2023",
    item="stage acceptance cycle", value=35.67, low=0.23, high=35.67, unit="month", uncertainty_type="table (value: 2024; low: 2023; 2025: 4.85)",
    as_of="2026-09-18", page_or_figure="p.145 (8-1-143 table, 单位：月)", quote="纳米精度运动及测控系统 4.85 35.67 0.23",
    notes=NOTE.format(s="4.1") + PDFN + CTX.format(p="litho.stage_optics.dom_start_yr / alpha delta_q"), **UR)
cls = add("C-25fddc84290e0a80", quantity="U-Precision (2020): the immersion dual stage (DWSi) is still in development; SMEE the only customer "
          "of its dual stages", item="domestic immersion stage status", unit="", uncertainty_type="qualitative", as_of="2020-06-30",
          date="2020-06-30", source_title="Cailian Press (CLS), 30 Jun 2020, on U-Precision's earlier IPO filing", page_or_figure="article text",
          quote="后者适用于浸没式光刻机，目前仍处于研发阶段", quote_en="the latter, for immersion scanners, is still in development",
          source_type="news", grade="B",
          notes=NOTE.format(s="4.1") + " B (named reporting on a filing). The same article: '向华卓精科采购光刻机双工件台的客户仅有上海微电子一家' "
          "(SMEE is the only customer)." + CTX.format(p="litho.stage_optics.dom_share_end / alpha"))
add(None, quantity="Reading: Company K is probably SMEE; U-Precision's stage is for new domestic scanners, with no evidence of fitting or "
    "repairing ASML NXT stages", item="domestic stage vs ASML (reading)", unit="", uncertainty_type="judgement", as_of="2026-12-06",
    date="2026-12-06", source_title="Quinn Ennis, reading of the U-Precision filings (asml_spare_parts_china.md 4.1)", source_type="derivation",
    grade="D", depends_on=";".join([up2, up4, cls]), derivation="K buys all complete systems; SMEE the only dual-stage customer in 2020 (CLS); "
    "Huajin 2024 names U-Precision as SMEE's stage supplier -> K = SMEE (inference)",
    notes=NOTE.format(s="4.1") + " D: inference." + CTX.format(p="litho.stage_optics.dom_share_end / alpha"))

# ---------------------------------------------------------------- 4.2 RSLaser
rs1 = add("C-a210a8a458e21131", quantity="RSLaser (科益虹源) states refurbishment and maintenance services for litho light sources as a core business",
          item="domestic light-source refurbishment (claimed)", unit="", uncertainty_type="qualitative", as_of="2022", date="2022",
          source_title="RSLaser campus recruitment page (51job, company-written), c.2022", page_or_figure="company profile",
          quote="光刻机光源产品的翻新维护技术服务", quote_en="refurbishment and maintenance technical services for litho light-source products",
          source_type="company page", grade="A", provenance="official",
          notes=NOTE.format(s="4.2") + " A as a self-description (the claim exists), not as proof of capability on Cymer/Gigaphoton "
          "XLR-class chambers: no named fab customer, no qualification found." + CTX.format(p="litho.light_src.r / r_keep"))
add(None, flagged=True, quantity="RSLaser Xuzhou base: will provide litho excimer-laser refurbishment services after phase one; holds the 02 "
    "project's immersion light-source R&D project", item="domestic light-source refurbishment (claimed)", unit="", uncertainty_type="qualitative",
    as_of="2021-06-08", date="2021-06-08", url="https://www.eet-china.com/mp/a55658.html",
    source_title="EET-China, 8 Jun 2021, on RSLaser's Xuzhou base (project head quoted)", page_or_figure="article text (search excerpt)",
    quote="并提供光刻准分子激光器翻新服务", quote_en="and provide litho excimer-laser refurbishment services", source_type="news", grade="B",
    notes="Capture pending: eet-china.com timed out on the http tier (read timeout 90 s); unblock tier unavailable here. " +
    NOTE.format(s="4.2") + CTX.format(p="litho.light_src.r / r_keep"))
RSP = []
for cap, num, title, ttl_en in (("C-70907b20a51c62fe", "CN115912021A", "一种气体激光器放电腔及其调整检测系统、调整检测方法",
                                 "gas-laser discharge chamber, and its adjustment / inspection system and method"),
                                ("C-05085e3b189d50c7", "WO2020192217A1", "一种适用于激光器放电腔的钝化方法和钝化装置",
                                 "passivation method and device for a laser discharge chamber"),
                                ("C-9ddb26fa950063c4", "CN116960716A", "准分子激光器能量掉点恢复方法及装置",
                                 "excimer-laser energy-dropout recovery method and device")):
    RSP.append(add(cap, quantity=f"RSLaser patent {num}: {ttl_en} (chamber-rebuild know-how)", item="RSLaser chamber patents", unit="",
                   uncertainty_type="qualitative", as_of="2026-12-06", date="2026-12-06", source_title=f"{num} (Google Patents; applicant "
                   "Beijing RSlaser Opto Electronics Technology Co Ltd)", page_or_figure="title", quote=title, quote_en=ttl_en,
                   source_type="patent", grade="A", provenance="official",
                   notes=NOTE.format(s="4.2") + " Shows chamber-rebuild know-how, not work on Cymer or Gigaphoton units." +
                   CTX.format(p="litho.light_src.r / r_keep")))
add(None, flagged=True, quantity="Content-farm claim that RSLaser's ArF source passed validation at SMIC and other leading fabs",
    item="RSLaser ArF validation (unsupported)", unit="", uncertainty_type="qualitative", as_of="2026", date="2026",
    source_title="xunmei365.com (content farm; URL not given in the file)", page_or_figure="", quote="已通过中芯国际等头部晶圆厂的验证",
    source_type="web page (content farm)", grade="D", notes=NOTE.format(s="4.2") + " D: content farm; no URL in the file. Do not use for "
    "a central." + CTX.format(p="litho.light_src.r / r_keep"))
add(None, flagged=True, quantity="RSLaser 193 nm product rated for 250-45 nm (not 1980i-class 6 kHz, 120 W immersion power)",
    item="RSLaser ArF rating", unit="", uncertainty_type="qualitative", as_of="2026", date="2026",
    source_title="pedaily, citing instrument.com.cn (URL not given in the file)", page_or_figure="", quote="250nm-45nm",
    source_type="news relay", grade="C", notes=NOTE.format(s="4.2") + " C." + CTX.format(p="litho.light_src.r / r_keep"))

# ---------------------------------------------------------------- 4.3 Qier
add(None, flagged=True, quantity="Hangzhou government (2018): the immersion system is one of the four core parts of an immersion scanner; only "
    "ASML and Nikon have the technology", item="immersion system (context)", unit="", uncertainty_type="qualitative", as_of="2018-10-22",
    date="2018-10-22", url="https://cxkc.hangzhou.gov.cn/art/2018/10/22/art_1228965235_39966022.html",
    source_title="Hangzhou government (cxkc.hangzhou.gov.cn), 22 Oct 2018, on Qier (启尔机电)", page_or_figure="article text",
    quote="目前，国际上仅荷兰ASML和日本Nikon拥有浸液系统技术", quote_en="internationally only ASML and Nikon have immersion-system technology",
    source_type="government statement", grade="A", provenance="official",
    notes="Capture pending: cxkc.hangzhou.gov.cn timed out on the http tier; unblock tier unavailable here. " + NOTE.format(s="4.3") +
    CTX.format(p="litho.stage_optics / gen_spares (immersion hood)"))
add("C-17f2c897a64bc846", quantity="Qier (浙江启尔机电): maker and seller of scanner immersion heads; SMIC Capital (中芯聚源) in its A+ round (Jan 2021)",
    item="domestic immersion-head maker", unit="", uncertainty_type="qualitative", as_of="2022-10", date="2022-10",
    source_title="36Kr PitchHub company profile, 浙江启尔机电技术有限公司", page_or_figure="profile", quote="光刻机浸没头产销商",
    quote_en="maker and seller of scanner immersion heads", source_type="aggregator profile", grade="C",
    notes=NOTE.format(s="4.3") + " No evidence that Qier units or hood parts are fitted to ASML NXT tools." +
    CTX.format(p="litho.stage_optics / gen_spares (immersion hood)"))
add("C-2cc3f159fb54b0ed", quantity="Qier patent CN116643464B: an immersion control unit around the last projection lens element (hood design)",
    item="Qier immersion-hood patent", unit="", uncertainty_type="qualitative", as_of="2026-07-14", date="2026-07-14",
    source_title="CN116643464B (Google Patents; applicant Zhejiang Cheer Technology Co ltd)", page_or_figure="description",
    quote="浸没控制单元环绕在末端投影物镜的径向外侧", quote_en="the immersion control unit surrounds the last projection lens radially",
    source_type="patent", grade="A", provenance="official", notes=NOTE.format(s="4.3") + CTX.format(p="litho.stage_optics / gen_spares (immersion hood)"))
add("C-e7a1e99cb5dfda3f", quantity="Self-media: a supplier's parts are in volume production for Qier's scanner products", item="Qier scanner "
    "parts (self-media)", unit="", uncertainty_type="qualitative", as_of="2026-12", date="2026-12", source_title="sanhuba.cn self-media post",
    page_or_figure="post text", quote="启尔机电后续光刻机产品", quote_en="Qier's later scanner products", source_type="self-media", grade="D",
    notes=NOTE.format(s="4.3") + " D." + CTX.format(p="litho.stage_optics / gen_spares (immersion hood)"))

# ---------------------------------------------------------------- 4.4 optics
add("C-9bf7f28baea05690", quantity="Maolai (茂莱光学) IR, asked whether it entered ASML's supply chain: customer details not disclosed",
    item="domestic optics: ASML link (not disclosed)", unit="", uncertainty_type="qualitative", as_of="2026-04-20", date="2026-04-20",
    source_title="10jqka (同花顺), 20 Apr 2026: Maolai investor Q&A", page_or_figure="article text",
    quote="关于具体客户及业务合作细节，因涉及商业保密信息，不便披露", quote_en="customer and cooperation details are commercially confidential",
    source_type="company IR (relayed)", grade="B", provenance="official", notes=NOTE.format(s="4.4") + CTX.format(p="litho.stage_optics.dom_share_end / alpha"))
add("C-ddbd9d74ffd39b85", quantity="Fujing (福晶科技) IR: products mainly for lasers and optical communications; no litho use confirmed",
    item="domestic optics: litho use (not confirmed)", unit="", uncertainty_type="qualitative", as_of="2025-09-24", date="2025-09-24",
    source_title="zonghengnews relay of 10jqka, 24 Sep 2025: Fujing investor Q&A", page_or_figure="article text",
    quote="公司产品主要应用于激光和光通讯等光电领域", quote_en="the company's products are mainly used in lasers, optical communications and other photonics",
    source_type="company IR (relayed)", grade="B", provenance="official", notes=NOTE.format(s="4.4") + CTX.format(p="litho.stage_optics.dom_share_end / alpha"))
add("C-a7933cec00d71c69", quantity="FT via Taiwanese relay: Hubble and Yuanzhi Xinghuo invested in Zhiqi Photonics (至期光子, spun out of Fujing in "
    "2022) for projection-lens elements; RSLaser seen as China's representative DUV light-source developer", item="domestic lens / light-source "
    "investment", unit="", uncertainty_type="qualitative", as_of="2026-09-08", date="2026-09-08",
    source_title="BigGo Finance (Taiwan), relaying the FT of 8 Sep 2026", page_or_figure="article text",
    quote="兩檔基金均投資了至期光子", quote_en="both funds invested in Zhiqi Photonics", source_type="news relay", grade="C",
    notes=NOTE.format(s="4.4") + " Pointer: W4-048 (Zeiss lenses obtainable on China's secondary market, FT Sep 2026) for the lens part "
    "of the same report; not re-entered." + CTX.format(p="litho.stage_optics.dom_share_end / alpha"))
add("C-48f5d344da7bd465", quantity="FT via cnyes: Yuliangsheng (宇量昇) plans to produce 12 DUV scanners by end-2026", item="domestic DUV output plan",
    value=12, unit="count", uncertainty_type="plan", as_of="2026-09-09", date="2026-09-09", source_title="cnyes (鉅亨網) post relaying the FT, 9 Sep 2026",
    page_or_figure="post text", quote="宇量昇計畫在2026年底前生產12台DUV光刻機", quote_en="Yuliangsheng plans to produce 12 DUV scanners by end-2026",
    source_type="news relay", grade="C", notes=NOTE.format(s="4.4 / 4.5") + CTX.format(p="domestic tool supply (context)"))
add("C-18a96d1712f02fba", quantity="Huajin Securities (2024): 国科精密 is developing and industrialising projection optics including NA 0.82 and NA 1.35; "
    "U-Precision is SMEE's stage supplier", item="domestic projection optics R&D", unit="", uncertainty_type="qualitative", as_of="2024-07-18",
    date="2024-07-18", source_title="Huajin Securities research report, 18 Jul 2024 (dfcfw PDF)", page_or_figure="p.3",
    quote="正在承担NA为0.82、NA为1.35等", quote_en="is undertaking NA 0.82, NA 1.35 and other", source_type="sell-side research", grade="B",
    notes=NOTE.format(s="4.4") + " The same page: '华卓精科是上海微电子光刻机工件台供应商'." + CTX.format(p="litho.stage_optics.dom_share_end / alpha"))
add(None, flagged=True, quantity="Aopu (奥普): gratings and encoders validated with 20-plus key customers, for machine tools; no litho qualification",
    item="domestic encoders (no litho qualification)", unit="", uncertainty_type="qualitative", as_of="2026", date="2026",
    source_title="Weibo summary of Aopu's 2025 annual report (URL not given in the file)", page_or_figure="", quote="20余家重点客户",
    source_type="self-media", grade="D", notes=NOTE.format(s="4.4") + " D." + CTX.format(p="litho.stage_optics.dom_share_end / alpha"))

# ---------------------------------------------------------------- 4.5 domestic scanners
add("C-04ac815d0b495a08", quantity="The Information via PANews: a Shanghai state-backed firm began small-batch immersion DUV production: about 5 "
    "units in 2026, about 20 in 2027; some key parts still from Japan", item="domestic immersion DUV output plan", value=5, high=20,
    unit="count", uncertainty_type="plan (value: 2026; high: 2027)", as_of="2026-07-27", date="2026-07-27",
    source_title="PANews, 27 Jul 2026, relaying The Information", page_or_figure="article text", quote="今年计划出货约5台，2027年增至约20台",
    quote_en="plans to ship about 5 this year, rising to about 20 in 2027", source_type="news relay", grade="C",
    notes=NOTE.format(s="4.5") + " Against about 343 ASML immersion tools in Chinese-owned fabs (B17-023): domestic tools cannot replace "
    "lost ASML capacity within 1-3 years (the file's reading)." + CTX.format(p="domestic tool supply (context)"))

# ---------------------------------------------------------------- bottom line (D)
TRADE = ";".join([ids_ct[("parts", y)] for y in range(2017, 2026)] + [ids_ct[(p, y)] for y in (2021, 2025) for p in (0, 392, 842)])
BL = dict(unit="", uncertainty_type="judgement", as_of="2026-12-06", date="2026-12-06", source_type="derivation", grade="D")
add(None, quantity="Judgement: customs data show no large stockpile of Dutch-origin spares; the one signal is 2026 (parts +29% while tools fell), "
    "EUR hundreds of millions, not billions; US-origin parts already squeezed (848690 from the US USD 2.94bn 2021 -> 0.81bn 2025), Japan's "
    "share rose", item="spares stockpile (judgement)", source_title="Quinn Ennis, judgement on the trade rows (asml_spare_parts_china.md bottom "
    "line 1-2)", depends_on=TRADE + ";" + dep_m, derivation="see the Comtrade and Eurostat rows and the arithmetic rows above",
    notes=NOTE.format(s="bottom line 1-2") + " D. Caveats as the file: 848690 is all wafer-fab machine parts; misses parts inside tools, "
    "from non-NL ASML hubs, or filed under chapter 90. Not found: any inventory, months of cover or warehouse contents at a Chinese fab or "
    "at ASML's China warehouses (pointer FADE-203-15: 15 warehouses)." + CTX.format(p="stock.cover_months / cover_scale"), **BL)
add(None, quantity="Judgement: which scanner parts bind first: (a) laser chambers and line-narrowing / optics modules (7-12 months, US/JP-made); "
    "(b) wafer tables ('after months', ASML Berlin, no domestic source); (c) wafer-stage alignment parts (about 2 years); (d) lens elements "
    "(3-5 years); immersion-hood life not found", item="parts binding order (judgement)",
    source_title="Quinn Ennis, judgement (asml_spare_parts_china.md bottom line 4)", depends_on=st2 + ";" + rs1,
    derivation="ordering of the cited lives: FADE-204-10..12 / FADE-208-01..08 (chambers), W1-171 (tables), the 芯智讯 row (stage "
    "alignment), FADE-203-01 (lens)", notes=NOTE.format(s="bottom line 4") + " D. Pointers: FADE-204-10..12, FADE-208-01..08 (and -f1), "
    "W1-171, B17-058, FADE-203-01." + CTX.format(p=PARTS), **BL)
add(None, quantity="Judgement (helper's run-out): without stockpiles the first laser- and table-driven tool outages come at about 6-12 months; "
    "with the 2025-26 parts build-up, in-China repair and cannibalising idle scanners most of the fleet keeps running about 1-3 years with a "
    "slowly shrinking count of working tools; beyond about 3 years it depends on domestically qualified chambers, tables and lens elements "
    "no source shows exist", item="fleet run-out without OEM parts (judgement)", low=0.5, value=1, high=3,
    source_title="Quinn Ennis (helper), run-out judgement (asml_spare_parts_china.md bottom line 5)",
    derivation="judgement: low 0.5 = first outages without stockpiles (6 months); value 1 = 12 months / start of the "
    "attrition window; high 3 = end of the attrition window, after which domestic parts decide",
    notes=NOTE.format(s="bottom line 5; note 215: grade D") + " D, as main directed. The range is wide because no primary source gives "
    "China spare-stock levels or lead times. Idle-scanner reserve: FT Sep 2026 (CXMT/YMTC hold three years of expansion tools) is cited "
    "by the file as already in the repo; no evidence row found for it (PARTS215_POINTERS.csv)." + CTX.format(p=PARTS), **{**BL, "uncertainty_type": "judgement range", "unit": "year"})

# ---------------------------------------------------------------- D-RS-P215-01b: the capture manifests decide the flag
import glob
import os
from urllib.parse import unquote
import sys
sys.path.insert(0, str(ROOT))
from pipeline.evkit.extract import extract            # noqa: E402
from pipeline.evkit.locate import find_quote          # noqa: E402

MDIR = Path(os.environ.get("P215_MANIFESTS", str(Path.home() / "match_comms/to_mini/captures_2026-12-06")))
norm = lambda u: unquote(u).replace("http://", "https://").replace("://www.", "://").rstrip("/")
MAN = {}
for f in sorted(glob.glob(str(MDIR / "manifest*.csv"))):
    for m in csv.DictReader(open(f, encoding="utf-8")):
        k = norm(m["url"])
        if k not in MAN or (not MAN[k]["file"] and m["file"]):
            MAN[k] = m
flagged = set()
for r in rows:
    pre = r["notes"].startswith("FLAG UNVERIFIED")
    if pre:
        r["notes"] = r["notes"][len(FLAG):]
    if not r["url"]:
        if pre:      # no URL: nothing a manifest can match
            r["notes"] = "FLAG UNVERIFIED (P215-01b): no URL, no capture by this lane and no manifest file. " + r["notes"]
            flagged.add(r["claim_id"])
        continue
    m = MAN.get(norm(r["url"]))
    why = ""
    if m is None:
        why = "URL not in any capture manifest"
    elif not m["file"]:
        why = f"manifest row {m['method']} (http {m['http']}), no file"
    else:
        data = (MDIR / m["file"]).read_bytes()
        hit = find_quote(extract(data, m["content_type"], m["url"]), r["quote"]) if r["quote"] else None
        if hit is not None and hit.status not in ("exact", "normalised", "normalized"):
            why = f"quote not found in the manifest file {m['file']} ({hit.status})"
    if why:
        ev = f" This lane's evkit capture {r['capture_id']} holds the quote (lane-verified), but the rule needs a manifest file." if r["capture_id"] else ""
        r["notes"] = f"FLAG UNVERIFIED (P215-01b): {why}; awaiting sourcing/captures_2026-12-06/manifest.csv.{ev} Cannot move a value or support a suggested action. " + r["notes"]
        flagged.add(r["claim_id"])
    else:
        r["notes"] += f" Manifest capture: sourcing/captures_2026-12-06/{m['file']} sha256 {m['sha256']} (retrieved {m['retrieved']})."
for _ in range(3):   # derived rows inherit the flag
    for r in rows:
        dep = {d for d in r["depends_on"].split(";") if d}
        if r["claim_id"] not in flagged and dep & flagged:
            r["notes"] = ("FLAG UNVERIFIED (P215-01b): depends on flagged rows (" + ";".join(sorted(dep & flagged))[:200] +
                          "). Cannot move a value or support a suggested action. " + r["notes"])
            flagged.add(r["claim_id"])

with open(Path(os.environ.get("P215_OUT", str(ROOT / "research/FADEEV2/claims_215.csv"))), "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, COLS, lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
print(len(rows), "claims;", len(flagged), "flagged")
