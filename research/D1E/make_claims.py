"""Writes research/D1E/claims.csv (lane D1e, D-RS-D1E-01): one row per claim, each read from an evkit capture of its URL.
The numbers are typed from the captured pages (the quote column holds the page text); ingest checks every quote against the capture."""
import csv
from pathlib import Path

COLS = ["claim_id", "quantity", "item", "value", "low", "high", "unit", "uncertainty_type", "as_of", "source_title", "url", "date",
        "page_or_figure", "quote", "quote_en", "source_type", "provenance", "grade", "derivation", "depends_on", "verifier_status",
        "verifier_notes", "supersedes", "notes", "capture_id"]
CTS = dict(source_title="Center for Technology & Statecraft, A US-China Net Assessment in AI Compute (web report, read 2026-12-04)",
           url="https://techstatecraft.org/compute", date="2026-12", source_type="think tank report", provenance="independent", grade="B",
           capture_id="C-0cb1973876a911b4")
IFP = dict(source_title="Institute for Progress (Fist, Adamson, Pilz), How to Increase America's AI Lead Over China (web report, Oct 2026, read 2026-12-04)",
           url="https://ifp.org/how-to-increase-americas-ai-lead-over-china/", date="2026-10", source_type="think tank report",
           provenance="independent", grade="B", capture_id="C-e2a10a8b2d70e454")
EPO = dict(source_title="Epoch AI, How much AI compute has been smuggled into China? (chip smuggling publication, Apr 2026, read 2026-12-04)",
           url="https://epoch.ai/publications/chip-smuggling", date="2026-04", source_type="research organisation report",
           provenance="independent", grade="B", capture_id="C-fc849e566f296bf7")
SA = dict(source_title="AI Weekly, SemiAnalysis: 1.5GW of banned Nvidia GPUs tracked into China (relaying Tom's Hardware relaying SemiAnalysis, Nov 2026, read 2026-12-04)",
          url="https://aiweekly.co/alerts/semianalysis-15gw-of-banned-nvidia-gpus-tracked-into-china", date="2026-11",
          source_type="news relay", provenance="independent", grade="C", capture_id="C-04c73ddd5e689ca1")
CN = "China's in-China installed AI compute, end-2026, by source (8-bit B300e; CTS installed basis: 65% of a year's sales count at that year-end)"
rows = []


def r(cid, base, item, quantity, value, low, high, unit, ut, as_of, page, quote, notes, depends=""):
    rows.append(dict(claim_id=cid, item=item, quantity=quantity, value=value, low=low, high=high, unit=unit, uncertainty_type=ut,
                     as_of=as_of, page_or_figure=page, quote=quote, notes=notes, depends_on=depends, verifier_status="unverified", **base))


A23 = "Appendix A, Table A23 (China's installed AI compute by source at each year-end)"
cts_inst = ("Median with 80% interval (p10-p90), not 5-95; shares' medians are scaled to add to China's total, ranges are not. Installed basis "
            "(65% of a year's sales count at that year-end, 35% the next; USC1-CTS-019), so chips sold late in 2026 are not in it. CTS is a projection "
            "made in late 2026.")
r("D1E-CTS-001", CTS, "china.installed.cn_designed_made_in_china.b300e.end2026", "China installed AI compute, Chinese-designed chips made in China, end-2026",
  300000, 190000, 420000, "B300e", "range stated", "end-2026", A23, "2026 Chinese-designed, made in China 190,000 300,000 420,000 13% 20% 29%", cts_inst)
r("D1E-CTS-002", CTS, "china.installed.cn_designed_made_abroad.b300e.end2026", "China installed AI compute, Chinese-designed chips made abroad (mostly TSMC dies), end-2026",
  330000, 210000, 460000, "B300e", "range stated", "end-2026", A23, "2026 Chinese-designed, made abroad 210,000 330,000 460,000 14% 23% 32%", cts_inst)
r("D1E-CTS-003", CTS, "china.installed.legal_western.b300e.end2026", "China installed AI compute, legally imported Western chips (incl. RTX GPUs), end-2026",
  280000, 190000, 370000, "B300e", "range stated", "end-2026", A23, "2026 Legal Western chips 190,000 280,000 370,000 12% 19% 28%",
  cts_inst + " Includes legal RTX gaming / workstation GPUs, which the model carries apart as conv.compliant_stock0.")
r("D1E-CTS-004", CTS, "china.installed.smuggled.b300e.end2026", "China installed AI compute, smuggled Western chips (incl. gray-market RTX 5090s), end-2026",
  550000, 230000, 1060000, "B300e", "range stated", "end-2026", A23, "2026 Smuggled chips 230,000 550,000 1,060,000 20% 38% 55%", cts_inst)
r("D1E-CTS-005", CTS, "china.installed.share_smuggled.end2026", "Smuggled chips' share of China's installed AI compute, end-2026 (8-bit)",
  0.38, 0.20, 0.55, "share", "range stated", "end-2026", A23, "2026 Smuggled chips 230,000 550,000 1,060,000 20% 38% 55%", cts_inst)
r("D1E-CTS-006", CTS, "china.installed.share_legal.end2026", "Legal Western chips' share of China's installed AI compute, end-2026 (8-bit, incl. RTX)",
  0.19, 0.12, 0.28, "share", "range stated", "end-2026", A23, "2026 Legal Western chips 190,000 280,000 370,000 12% 19% 28%", cts_inst)
r("D1E-CTS-007", CTS, "china.installed.share_us_chips.end2026", "Share of China's installed AI compute from US companies' chips (legal and smuggled), end-2026",
  0.57, "", "", "share", "point", "end-2026", "Executive summary",
  "Legal and illegal imports of US AI chips into China will account for about 57% of all Chinese installed capacity by end-2026.", cts_inst)
r("D1E-CTS-008", CTS, "china.installed.total.b300e.end2026", "China installed AI compute, all sources, end-2026", 1500000, 1000000, 2100000,
  "B300e", "range stated", "end-2026", A23, "2026 Total 1,000,000 1,500,000 2,100,000 100% 100% 100%", cts_inst)
r("D1E-CTS-009", CTS, "cn_designed.sold_to_date.b300e.end2026", "AI chips sold to date by Chinese designers at end-2026, all sales counted in the year made (shipped basis)",
  770000, 550000, 1060000, "B300e", "range stated", "end-2026", "Appendix A, Table A40",
  "End-2026 27,000,000 770,000 550,000–1,060,000 2.8% 1.9–4.3% 34",
  "Median with 80% interval. Shipped basis (no installation lag). Chinese designers' sales worldwide; CTS treats them as China's (Table A2).")
A26 = "Appendix A, Table A26 (legal Western chip sales to China by year)"
leg = "Central with p10-p90 inputs. Sales year (shipped basis)."
r("D1E-CTS-010", CTS, "china.legal_sales.a800.b300e.2022q4", "Legal Western chip sales to China, A800, Q4 2022", 3510, 2840, 4300, "B300e", "range stated", "2022Q4", A26,
  "Sales year Chip family Chips, low (p10) Chips, central Chips, high (p90) B300e, low (p10) B300e, central B300e, high (p90) Q4 2022 A800 22,800 28,132 34,500 2,840 3,510 4,300", leg)
r("D1E-CTS-011", CTS, "china.legal_sales.total.b300e.2023", "Legal Western chip sales to China, total (A800, H800), 2023", 57300, 48100, 84800, "B300e", "range stated", "2023", A26,
  "2023 Total – – – 48,100 57,300 84,800", leg)
r("D1E-CTS-012", CTS, "china.legal_sales.total.b300e.2024", "Legal Western chip sales to China, total (H20, MI308X), 2024", 62000, 36400, 78400, "B300e", "range stated", "2024", A26,
  "2024 Total – – – 36,400 62,000 78,400", leg)
r("D1E-CTS-013", CTS, "china.legal_sales.total.b300e.2025", "Legal Western chip sales to China, total (H20, MI308X, RTX GPUs), 2025", 49000, 34000, 86000, "B300e", "range stated", "2025", A26,
  "2025 Total – – – 34,000 49,000 86,000", leg + " The low and high are the model's p10 / p90 of the total.")
r("D1E-CTS-014", CTS, "china.legal_sales.rtx.b300e.2025", "Legal Western chip sales to China, RTX GPUs, 2025", 12400, 1460, 46600, "B300e", "range stated", "2025", A26,
  "2025 RTX GPUs 20,000 150,000 500,000 1,460 12,400 46,600", leg + " The model carries these licence-free cards as conv.compliant_stock0, not licensed.")
r("D1E-CTS-015", CTS, "china.legal_sales.total.b300e.2026", "Legal Western chip sales to China, total (H200, RTX GPUs), 2026", 126200, 70000, 220000, "B300e", "forecast", "2026", A26,
  "2026 Total – – – 70,000 126,200 220,000", leg + " The low and high are the model's p10 / p90 of the total.")
r("D1E-CTS-016", CTS, "china.legal_sales.rtx.b300e.2026", "Legal Western chip sales to China, RTX GPUs, 2026", 94500, 48300, 176000, "B300e", "forecast", "2026", A26,
  "2026 RTX GPUs 660,000 1,145,500 1,890,000 48,300 94,500 176,000", leg + " Licence-free cards (model: conv.compliant_stock0).")
r("D1E-CTS-017", CTS, "china.legal_sales.h200.units.2026", "Licensed H200s sold to China, 2026", 80000, 40000, 150000, "chips", "forecast", "2026", A26,
  "Chinese companies will have legally bought about 1.9 million AI chips designed to stay below export control thresholds: about 120,000 A800s, 115,000 H800s, 1.4 million H20s, 150,000 AMD MI308Xs, and about 80,000 licensed H200s in 2026", leg + " Range and B300e from Table A26 (2026 H200 40,000 80,000 150,000 chips; 15,800 31,700 59,400 B300e).")
A27 = "Appendix A, Table A27 (Western chips smuggled into China per year)"
smg = "Central with p10-p90 inputs; arrivals by year (shipped basis). 2024 and 2025 rest on Epoch's smuggling estimates (CTS text), 2026 on Epoch's chip imports data x 2."
r("D1E-CTS-018", CTS, "china.smuggled.all.b300e.2023", "Western chips smuggled into China, 2023", 23000, 5000, 70000, "B300e", "range stated", "2023", A27, "2023 All smuggled chips 5,000 23,000 70,000", smg)
r("D1E-CTS-019", CTS, "china.smuggled.all.b300e.2024", "Western chips smuggled into China, 2024", 63000, 30000, 180000, "B300e", "range stated", "2024", A27, "2024 All smuggled chips 30,000 63,000 180,000", smg)
r("D1E-CTS-020", CTS, "china.smuggled.datacenter.b300e.2025", "Data-centre chips smuggled into China, 2025", 190000, 92000, 410000, "B300e", "range stated", "2025", A27, "2025 Data center chips 92,000 190,000 410,000", smg)
r("D1E-CTS-021", CTS, "china.smuggled.rtx5090.b300e.2025", "RTX 5090s smuggled into China, 2025", 13100, 1900, 53000, "B300e", "range stated", "2025", A27, "2025 RTX 5090s 1,900 13,100 53,000", smg)
r("D1E-CTS-022", CTS, "china.smuggled.datacenter.b300e.2026", "Data-centre chips smuggled into China, 2026", 180000, 70000, 450000, "B300e", "forecast", "2026", A27, "2026 Data center chips 70,000 180,000 450,000", smg)
r("D1E-CTS-023", CTS, "china.smuggled.rtx5090.b300e.2026", "RTX 5090s smuggled into China, 2026", 40000, 13000, 120000, "B300e", "forecast", "2026", A27, "2026 RTX 5090s 13,000 40,000 120,000", smg)
ifpn = "IFP central with its range (a simulation's range; IFP does not say which percentiles). H100-eq = dense 8-bit throughput relative to the H100's 1,979 TFLOP/s (Epoch's metric). Stock = shipped / produced to date, no installation lag."
r("D1E-IFP-001", IFP, "china.domestic_stock.h100e.end2026", "China's stock of domestically designed AI chips (all foundries), end-2026", 1729000, 1400000, 2200000, "H100e", "range stated", "end-2026",
  "Appendix 4, China's total access to domestically produced AI chips", "End of 2026: 743,000 + 986,000 = 1.7 million H100-eq (1.4 million to 2.2 million)",
  ifpn + " Value 743,000 + 986,000 as the page sums it (it rounds to 1.7 million). End-2025 stock from Epoch's AI chip sales data; 2026 IFP's production model (Huawei by memory channel, Cambricon, other designers).")
r("D1E-IFP-002", IFP, "china.domestic_production.h100e.2026", "China's domestic AI chip production, 2026", 986000, 662000, 1400000, "H100e", "forecast", "2026", "Domestic production",
  "we estimate China will produce around 986,000 H100-eq in 2026,17 and 1.3 million H100-eq in 2027,18 on top of its existing end-of-2025 stock of 743,000 H100-eq.", ifpn)
r("D1E-IFP-003", IFP, "china.legal_stock.h100e.end2026", "China's cumulative stock of legally imported US AI chips (incl. export-compliant RTX cards), end-2026", 846000, 674000, 1020000, "H100e", "range stated", "end-2026",
  "Legal imports", "we estimate China will hold a cumulative stock of roughly 846,000 H100-eq from legal US AI chip imports in 2026 (range: 674,000 to 1.02 million).",
  ifpn + " Includes the 2026 RTX cards (D1E-IFP-005), which the model carries apart (conv.compliant_stock0).")
r("D1E-IFP-004", IFP, "china.legal_stock.h100e.end2025", "US AI chips legally sold to China 2022 to end-2025 (A100, A800, H800, H20, MI308X)", 402000, 309000, 523000, "H100e", "range stated", "end-2025",
  "Appendix 5, Imports up to 2025", "In total, legal imports through 2025 come to about 402,000 H100-eq. Our range (309,000 to 523,000) adds Epoch’s 5th- and 95th-percentile estimates for each chip",
  ifpn + " From Epoch's AI chip owners data, H20 adjusted for NVIDIA's non-China sale and licensed sales.")
r("D1E-IFP-005", IFP, "china.compliant_cards.h100e.2026", "Export-compliant NVIDIA gaming / workstation cards bought by Chinese firms in 2026 (RTX Pro 6000D, RTX Pro 5000, RTX 5090D)", 344000, 220000, 424000, "H100e", "forecast", "2026",
  "Legal imports, Gaming and workstation chips", "at this scale add an estimated 344,000 H100-eq (range: 220,000 to 424,000), more than the H200s.", ifpn)
r("D1E-IFP-006", IFP, "china.h200_licensed.units.2026", "Licensed H200s shipped to China by end-2026", 100000, 20000, 200000, "chips", "forecast", "2026",
  "Legal imports, Dedicated AI chips", "By the end of 2026, we estimate the total quantity could reach around 100,000 (range: 20,000 to 200,000).",
  ifpn + " About 20,000 shipped at the time of writing (ByteDance and Tencent 10,000 each). H200 = 1.0 H100-eq.")
r("D1E-IFP-008", IFP, "china.smuggled.h100e.2026", "US AI chips smuggled into China in 2026", 341000, 87000, 1300000, "H100e", "forecast", "2026", "Smuggling",
  "2026: 341,000 H100-eq (range: 87,000 to 1.3 million), as per the methodology above, and taking the geometric mean for our central estimate.", ifpn)
r("D1E-IFP-009", IFP, "china.ai_compute_access.h100e.end2026", "China's total access to AI compute, end-2026 (domestic, legal, smuggled and rented abroad)", 4600000, "", "", "H100e", "point", "end-2026",
  "Key findings", "We estimate China will have access to around 4.6 million H100-equivalents (H100-eq)1 of AI compute by the end of 2026, and 8.8 million H100-eq by the end of 2027.",
  ifpn + " Includes about 1 million H100-eq rented abroad (remote access), which the model carries apart (rented_abroad).")
r("D1E-EPO-001", EPO, "china.smuggled_cum.h100e.end2025", "AI compute smuggled into China, cumulative through end-2025", 660000, 290000, 1600000, "H100e", "range stated", "end-2025",
  "Key takeaways", "We estimate, with 90% confidence, that between 290,000 and 1.6 million H100-equivalents of compute were smuggled through the end of 2025. Our median estimate of 660,000",
  "Median with a 90% interval (5-95). Monte Carlo blend of a diversion estimate (indictments, reporting) and a resale estimate (gray-market vendors). Q4's smuggled rows for 2024-25 and IFP's and CTS's rest on Epoch's estimates.")
r("D1E-SA-001", SA, "china.restricted_nvidia_in_china.gw", "Restricted (non-China-specific) Nvidia GPUs tracked reaching China, SemiAnalysis Accelerator Model", 1.5, 1.5, "", "GW", "lower bound", "2026-11",
  "Summary bullets", "SemiAnalysis says its Accelerator Model has tracked more than 1.5GW of restricted Nvidia GPUs reaching China, excluding China-specific H20 and H800 parts.",
  "Relay of a relay (AI Weekly via Tom's Hardware of a SemiAnalysis newsletter): grade C. 'More than' 1.5 GW (chip power): the relay maps it to about 1.5M B200-class GPUs at 1,000 W or 2.142M H200-class at 700 W, i.e. roughly 2.1-3.4M H100e; no product split or date is stated. Cumulative, not dated to end-2026.")
r("D1E-SA-002", SA, "china.restricted_nvidia_in_china.units", "Restricted Nvidia GPUs in China implied by SemiAnalysis's 1.5 GW (relay's arithmetic)", 2142000, 1500000, 2142000, "chips", "derived", "2026-11",
  "Summary bullets", "That power budget maps to roughly 1.5 million B200-class GPUs at 1,000W, or about 2.1 million H200-class units at 700W.",
  "The relay's own arithmetic on SemiAnalysis's 1.5 GW, not SemiAnalysis's count. In H100e: 2.1M H200-class x 1.0 = 2.1M; 1.5M B200-class x 2.27 (4,500 / 1,979 dense FP8) = 3.4M.",
  depends="D1E-SA-001")
r("D1E-IFP-007", IFP, "china.smuggled_stock.h100e.end2026", "China's cumulative stock of smuggled US AI chips, end-2026", 1004000, 381000, 2900000, "H100e", "range stated", "end-2026",
  "Smuggling", "End of 2026: 1 million H100-eq (range: 381,000 to 2.9 million)",
  ifpn + " 663,000 through 2025 (Epoch) + 341,000 in 2026 (IFP: geometric mean of an 82% fall seen in Malaysia / Singapore server imports and 2.97% of US production).",
  depends="D1E-IFP-008;D1E-EPO-001")
out = Path(__file__).with_name("claims.csv")
with out.open("w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=COLS, quoting=csv.QUOTE_MINIMAL)
    w.writeheader()
    for x in rows:
        w.writerow({c: x.get(c, "") for c in COLS})
print(len(rows), "claims ->", out)
