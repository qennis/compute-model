"""Lane PX3b (D-RS-PX3b-01): writes research/PX3/claims_px3b.csv, the claims read for the five PX3 rows still cts_only, from evkit
captures; the derived rows are computed here from the read values (no number typed twice). Run from the repository root."""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
COLS = ["claim_id", "quantity", "item", "value", "low", "high", "unit", "uncertainty_type", "as_of", "source_title", "url", "date",
        "page_or_figure", "quote", "quote_en", "source_type", "provenance", "grade", "derivation", "depends_on", "verifier_status",
        "verifier_notes", "supersedes", "notes", "capture_id"]
SC_URL = ("https://chinaselectcommittee.house.gov/sites/evo-subsites/selectcommitteeontheccp.house.gov/files/evo-media-document/"
          "selling-the-forges-of-the-future.pdf")
SC_T = "House Select Committee on the CCP, Selling the Forges of the Future (7 Oct 2025)"
ASML_URL = "https://www.sec.gov/Archives/edgar/data/937966/000093796625000009/asml-20241231.htm"
ASML_T = "ASML Holding N.V., Annual Report on Form 20-F for 2024 (SEC EDGAR)"
METI_URL = "https://web.archive.org/web/2025id_/https://www.meti.go.jp/policy/anpo/qanda25.html"
METI_T = "METI, 安全保障貿易管理 Q&A (役務取引), qanda25 (Wayback Machine copy, 2025)"
CXMT_URL = "https://pdf.dfcfw.com/pdf/H2_AN202512301811513791_1.pdf"
CXMT_T = "CXMT (长鑫科技集团), 首次公开发行股票并在科创板上市招股说明书 (prospectus, data at 30 Jun 2025)"
SMSC_URL = "https://pdf.dfcfw.com/pdf/H2_AN202512291810807756_1.pdf"
SMSC_T = "SMIC (中芯国际), 关于订立中芯南方新合资合同及新增资扩股协议暨关联交易的公告 (2025-038, 29 Dec 2025)"
NOTE = "Lane PX3b, D-RS-PX3b-02."

rows = []
def add(**k):
    r = {c: "" for c in COLS}
    r.update(verifier_status="unverified", notes=NOTE, provenance="independent")
    r.update({a: str(b) for a, b in k.items()})
    rows.append(r)

# Select Committee Table 8 (PRC share of ASML immersion units) and ASML's 20-F immersion units; their product = units to China.
pct = {2022: 0.26, 2023: 0.45, 2024: 0.70}
units = {2022: 81, 2023: 125, 2024: 129}
for i, y in enumerate(pct):
    add(claim_id=f"PX3-R-1{i + 1:02d}", quantity=f"PRC share of ASML's DUV immersion lithography system sales by unit volume, FY{y}",
        item="ASML immersion sales to the PRC, share of units", value=pct[y], unit="share", uncertainty_type="point", as_of=f"{y}",
        source_title=SC_T, url=SC_URL, date="2025-10-07", page_or_figure="p. 29, Table 8 and note 113",
        quote="DUV immersion 26% 45% 70%", source_type="government report", grade="A", capture_id="C-106460ea05374484",
        notes=NOTE + " Note 113: the denominator is ASML's own units (2024 Annual Report, p. 67); 'The sales specific to China (the "
        "numerator) were available in data reviewed by the Select Committee.' The table says 'Sales to the PRC'; it does not say "
        "whether sales to foreign-owned fabs in China are excluded.")
    add(claim_id=f"PX3-R-1{i + 4:02d}", quantity=f"ASML ArF immersion systems sold worldwide, {y}, units",
        item="ASML ArF immersion units sold", value=units[y], unit="count", uncertainty_type="point", as_of=f"{y}",
        source_title=ASML_T, url=ASML_URL, date="2025-02-12", page_or_figure="Note on revenue: net system sales per technology",
        quote="ArF immersion 81 5,236.5 125 9,017.4 129 9,667.0", source_type="company filing", grade="A",
        capture_id="C-a34511da69a3c63e")
for i, y in enumerate(pct):
    v = round(pct[y] * units[y], 1)
    add(claim_id=f"PX3-R-1{i + 7:02d}", quantity=f"ASML ArF immersion systems sold to the PRC in {y} (Table 8 share x ASML units)",
        item="ASML immersion units to the PRC (derived)", value=v, low=round((pct[y] - 0.005) * units[y], 1),
        high=round((pct[y] + 0.005) * units[y], 1), unit="count", uncertainty_type="derived bound (percent rounding)", as_of=f"{y}",
        source_title="Lane PX3b derivation on PX3-R-101..106", date="2026-12-06", source_type="derivation", grade="B",
        derivation=f"{pct[y]} x {units[y]} = {v}; low/high at the share +/- 0.5 point (Table 8 rounds to whole percent)",
        depends_on=f"PX3-R-1{i + 1:02d};PX3-R-1{i + 4:02d}",
        notes=NOTE + " Equals CTS Table 38's 'DUVi sales to Chinese-owned fabs' (21 / 57 / 90): CTS reads the Select Committee's "
        "PRC numbers as Chinese-owned (its note 144: 'The data appears to exclude DUVi sales to multinational fabs in China'); "
        "that reading is CTS's inference, not the report's words.")
# cn_owned_share if Table 8's PRC numbers include foreign-owned fabs: CTS's own customs-model multinational imports 2022-24
# (Table 28: Jiangsu 2023 2/3/4, 2024 1/2/3, 2022 0; Shaanxi and Liaoning 0 in 2022-24) times CTS's Jiangsu share j.
m = {"low": (2 + 1) * 0.70, "central": (3 + 2) * 0.85, "high": (4 + 3) * 1.00}
own, tot = 343, 396
sh = {k: round((own - v) / tot, 3) for k, v in m.items()}
add(claim_id="PX3-R-110", quantity="Chinese-owned share of China's ASML immersion stock if the Select Committee's 2022-24 PRC sales include "
    "foreign-owned fabs (CTS's 343 of 396 less CTS's own multinational 2022-24 immersion imports)", item="China immersion stock, "
    "Chinese-owned share (alternative reading)", value=sh["central"], low=sh["high"], high=sh["low"], unit="share",
    uncertainty_type="derived bound", as_of="2026Q1", source_title="Lane PX3b derivation on CTS Tables 24 / 28 and PX3-R-107..109",
    date="2026-12-06", source_type="derivation", grade="C",
    derivation=f"(343 - m) / 396 with m = {m['high']:.2f} / {m['central']:.2f} / {m['low']:.2f} (Jiangsu immersion-priced 2023 + 2024, "
    "CTS Table 28 P10/P50/P90, times j = 1.00 / 0.85 / 0.70); Shaanxi and Liaoning 0 in 2022-24",
    depends_on="PX3-R-107;PX3-R-108;PX3-R-109;B14-007",
    notes=NOTE + " Inputs other than the Select Committee's are CTS's (C). Inside the row's 0.75|0.86|0.94 either way.")
# METI's Q&A on servicing (FEFTA service transactions), read from an archived copy (METI's own server refuses: 403).
for cid, (q, qen) in zip(["PX3-R-111", "PX3-R-112", "PX3-R-113", "PX3-R-114"], [
        ("据付、操作、保守、修理のための必要最小限のもので、貨物の許可を受けた日又は貨物の輸出契約の発効した日のいずれか遅い日以降に提供するのであれば、許可は不要です。",
         "A35: the minimum technology for installation, operation, maintenance and repair, supplied after the goods' licence or export contract, needs no licence; performance-improving technology and repair technology equivalent to design / manufacturing technology may need one."),
        ("当該貨物の据付、操作、保守、修理のために必要最小限のものであれば、技術の提供者が当該貨物の輸出者でなくとも許可が不要となります。",
         "A36: the exemption holds even when the provider of the technology is not the exporter of the goods."),
        ("その貨物の使用のために特別設計されたプログラムであって、いかなる形でもソースコードが提供されないものであれば許可は不要です。",
         "A38: object-code programs specially designed for use of the goods, with no source code in any form, need no licence."),
        ("もとの相手方に提供されるのであって、機能向上・追加を含まない修理であれば、輸出許可・役務取引許可は共に不要です。",
         "A40: repair without function upgrade, returned to the original party, needs neither an export nor a service licence.")]):
    add(claim_id=cid, quantity="Japan FEFTA servicing rule (METI Q&A): " + qen.split(":")[0], item="Japan servicing control (qualitative)",
        unit="", uncertainty_type="qualitative", as_of="2025", source_title=METI_T, url=METI_URL, date="2013-02-01",
        page_or_figure=qen.split(":")[0], quote=q, quote_en=qen, source_type="government guidance", grade="A",
        capture_id="C-e6ea09e4f64a5d80",
        notes=NOTE + " Re-reads W2-157 / W2-158 against a capture (METI's server refused, 403: C-134e32ee0e01f963; the unblock tier "
        "returned 502: C-55dba05487a57bb4). The premise of allyfold.JP.follow_relief_service, not its share.")
# CXMT's machinery and SMIC South's net assets: a capital-weight check on fleet.logic.ai_hbm_share (money, not scanners).
cg, cn = 20301016.02 / 1e4, 15915122.50 / 1e4        # 万元 (RMB 10k) -> 亿元 (RMB 100m)
add(claim_id="PX3-R-115", quantity="CXMT machinery and equipment, gross book value at 30 Jun 2025", item="CXMT machinery (gross)",
    value=round(cg, 1), low=round(cn, 1), high="", unit="RMB 100m", uncertainty_type="point (low: net book value)", as_of="2025-06-30",
    source_title=CXMT_T, url=CXMT_URL, date="2025-12-30", page_or_figure="六、发行人主要固定资产: 机器设备",
    quote="机器设备 20,301,016.02 4,271,720.17 114,173.35 15,915,122.50", source_type="company filing", grade="A",
    capture_id="C-733a484370f19861", notes=NOTE + " 万元: gross 20,301,016.02, accumulated depreciation 4,271,720.17, impairment "
    "114,173.35, net 15,915,122.50.")
sm = 574.620
add(claim_id="PX3-R-116", quantity="SMIC South (中芯南方, SMIC's FinFET / advanced-node subsidiary) net assets at 30 Sep 2025 (unaudited)",
    item="SMIC South net assets", value=sm, unit="RMB 100m", uncertainty_type="point", as_of="2025-09-30", source_title=SMSC_T,
    url=SMSC_URL, date="2025-12-29", page_or_figure="四、中芯南方的资料", quote="中芯南方的净资产为人民币574.620亿元",
    source_type="company filing", grade="A", capture_id="C-1d64051982e20b70",
    notes=NOTE + " Net assets (equity), not machinery; the same notice raises registered capital from USD 6.5bn to 10.0773bn.")
r_lo, r_hi = round(cn / (cn + sm), 2), round(cg / (cg + sm), 2)
add(claim_id="PX3-R-117", quantity="CXMT's share of the CXMT + SMIC South capital pool (machinery over machinery plus SMIC South net assets)",
    item="CXMT capital weight in the AI-fab pool (derived)", value=round((r_lo + r_hi) / 2, 2), low=r_lo, high=r_hi, unit="share",
    uncertainty_type="derived bound", as_of="2025", source_title="Lane PX3b derivation on PX3-R-115 / -116", date="2026-12-06",
    source_type="derivation", grade="C", depends_on="PX3-R-115;PX3-R-116",
    derivation=f"net {cn:.1f} / ({cn:.1f} + {sm}) = {r_lo}; gross {cg:.1f} / ({cg:.1f} + {sm}) = {r_hi}",
    notes=NOTE + " Money, not scanners: SMIC South's machinery is not disclosed (net assets stand in), SMIC's other advanced lines and "
    "the Huawei-linked fabs are left out (both lower the share), and DRAM and logic differ in lithography per yuan. A check on "
    "fleet.logic.ai_hbm_share, not a reading of it.")

with open(ROOT / "research/PX3/claims_px3b.csv", "w", newline="") as f:
    w = csv.DictWriter(f, COLS)
    w.writeheader()
    w.writerows(rows)
print(len(rows), "claims;", "R-110", sh, "; R-117", r_lo, r_hi)
