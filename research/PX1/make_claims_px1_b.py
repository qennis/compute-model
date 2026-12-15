"""Writes research/PX1/claims_px1_b.csv (lane PX1, D-RS-PX1-03): the die and wafer facts behind west_core.b300e_per_wafer.<node>
(NVIDIA's Blackwell page, ASML's exposure field, NVIDIA's Rubin die disclosure as relayed), read from evkit captures.
Run from the repository root: python research/PX1/make_claims_px1_b.py
"""
import csv
from pathlib import Path

OUT = Path(__file__).resolve().parent
COLS = ["claim_id", "quantity", "item", "value", "low", "high", "unit", "uncertainty_type", "as_of", "source_title", "url", "date",
        "page_or_figure", "quote", "quote_en", "source_type", "provenance", "grade", "derivation", "depends_on", "verifier_status",
        "verifier_notes", "supersedes", "notes", "capture_id"]
rows = []


def r(cid, base, item, quantity, value, unit, as_of, page, quote, notes):
    rows.append(dict(claim_id=cid, item=item, quantity=quantity, value=value, unit=unit, uncertainty_type="point", as_of=as_of,
                     page_or_figure=page, quote=quote, notes=notes, verifier_status="unverified", **base))


def src(title, url, date, stype, grade, cap):
    return dict(source_title=title, url=url, date=date, source_type=stype, provenance="independent", grade=grade, capture_id=cap)


NVB = src("NVIDIA, Blackwell architecture (product page, read 2026-12-05)",
          "https://www.nvidia.com/en-us/data-center/technologies/blackwell-architecture/", "2026-12", "company product specification", "A",
          "C-bc50feac6689146b")
ASML = src("ASML, TWINSCAN NXE:3600D (product page, read 2026-12-05)",
           "https://www.asml.com/products/euv-lithography-systems/twinscan-nxe-3600d", "2026-12", "company product specification", "A",
           "C-704d30811ed14033")
TPU = src("TechPowerUp, NVIDIA Shares Rubin GPU Deep Dive and Die Annotation (21 Jul 2026)",
          "https://www.techpowerup.com/350947/nvidia-shares-rubin-gpu-deep-dive-and-die-annotation", "2026-07-21",
          "trade press (relaying NVIDIA's disclosure)", "B", "C-24ef2fb0b0b767c8")

r("PX1-P-101", NVB, "nvidia.blackwell.dies_per_gpu", "Compute dies per Blackwell GPU (reticle-limited)", 2, "dies", "2026",
  "Look Inside the Technological Breakthroughs",
  "All NVIDIA Blackwell products feature two reticle-limited dies connected by a 10 terabytes per second (TB/s) chip-to-chip "
  "interconnect in a unified single GPU.", "Made on TSMC 4NP (a 4nm-class node), 208 billion transistors (the same page). "
  "Reticle-limited: each die is about the scanner's full field, 26 x 33 mm (PX1-P-102).")
r("PX1-P-102", ASML, "lithography.max_exposure_field", "Maximum exposure field of an ASML scanner (mm x mm)", 26, "mm", "2026",
  "product page", "to expose 300 mm wafers with a max exposure field size of 26 mm x 33 mm.",
  "26 x 33 = 858 mm2, the reticle limit (the same field on ASML's DUV immersion tools); 300 mm wafers.")
r("PX1-P-103", TPU, "nvidia.rubin.dies_per_gpu", "Compute dies per Rubin GPU (reticle-limited, TSMC N3P)", 2, "dies", "2026-07",
  "article", "In its full configuration, \"Rubin\" combines two compute dies in a single package, linked with a high-speed connection "
  "that NVIDIA calls NV-HBI.", "The same article: CoWoS-L 'chosen because each die is already as large as the chip factory can print "
  "in one go, reaching the reticle limit'; 336 billion transistors; NVIDIA's annotated die shot. Relays NVIDIA's own disclosure "
  "(grade B as a relay).")

NVU = src("NVIDIA Technical Blog, Inside NVIDIA Blackwell Ultra: The Chip Powering the AI Factory Era (Aubrey and Stam, 22 Aug 2025)",
          "https://developer.nvidia.com/blog/inside-nvidia-blackwell-ultra-the-chip-powering-the-ai-factory-era/", "2025-08-22",
          "company technical publication", "A", "C-d8c1ee6350c02d0e")
r("PX1-P-104", NVU, "nvidia.fp8_dense.blackwell_ultra", "Dense FP8 throughput of one Blackwell Ultra (B300) GPU (petaFLOPS)", 5, "PFLOP/s",
  "2025-08", "Table 2, NVIDIA GPU chip comparison",
  "FP8 dense | sparse performance 2 | 4 PetaFLOPS 5 | 10 PetaFLOPS 5 | 10 PetaFLOPS",
  "Columns Hopper | Blackwell | Blackwell Ultra: FP8 dense 2 | 5 | 5 petaFLOPS, sparse 4 | 10 | 10. Hopper's 2 is rounded: the H100 SXM "
  "page gives 3,958 teraFLOPS with sparsity (PT-P-002), so 1,979 dense. The same table: max power (TGP) up to 700 W (Hopper), "
  "1,200 W (Blackwell), 1,400 W (Blackwell Ultra); two dies per Blackwell GPU, one per Hopper.")

NVR = src("NVIDIA, Vera Rubin NVL72 (product page, specifications, read 2026-12-05)", "https://www.nvidia.com/en-us/data-center/vera-rubin-nvl72/",
          "2026-12", "company product specification", "A", "C-a27d8575e79d20c5")
LVR = src("Lenovo Press, Lenovo NVIDIA Vera Rubin NVL72 (product guide LP2527, read 2026-12-05)", "https://lenovopress.lenovo.com/lp2527.pdf",
          "2026", "OEM product guide", "A", "C-53866af26b724bc3")
LGB = src("Lenovo Press, Lenovo NVIDIA GB300 NVL72 Rack Scale AI (product guide LP2357, read 2026-12-05)", "https://lenovopress.lenovo.com/lp2357.pdf",
          "2026", "OEM product guide", "A", "C-49f76910703451db")
r("PX1-P-105", NVR, "nvidia.fp8.rubin_gpu", "FP8 / FP6 training throughput of one Rubin GPU (petaFLOPS)", 17.5, "PFLOP/s", "2026",
  "Specifications table (rack | tray | GPU)", "FP8/FP6 Training³ 1,260 PFLOPS 35 PFLOPS 17.5 PFLOPS",
  "Columns Vera Rubin NVL72 rack (72 GPUs) | tray | one Rubin GPU. Against Blackwell Ultra's 5 dense FP8 petaFLOPS (PX1-P-104): 3.5 "
  "B300e a Rubin, as Epoch's R200 rows (PT-P-018). Footnote 3 (training figures) read as dense, as NVIDIA's training figures for "
  "Blackwell are.")
r("PX1-P-106", LVR, "rack_power.vera_rubin_nvl72", "Rack TDP of a Vera Rubin NVL72 (kW), MaxP", 227, "kW", "2026", "product guide",
  "Rack TDP is up to 227 kW at MaxP and 187 kW at MaxQ.", "MaxQ: 187 kW. Power from four 110 kW shelves.")
r("PX1-P-107", LGB, "rack_power.gb300_nvl72", "Rack TDP of a GB300 NVL72 (kW)", 135, "kW", "2026", "product guide",
  "Each rack consumes 135 kW TDP; up to 155 kW peak depending on workload and EDP behavior.", "Peak 155 kW.")

AVQ = src("Broadcom Inc., press release on third quarter fiscal 2026 results (Form 8-K exhibit 99.1, 2 Sep 2026)",
          "https://www.sec.gov/Archives/edgar/data/1730168/000173016826000076/avgo-08022026x8kxex99.htm", "2026-09-02",
          "company filing (SEC 8-K exhibit)", "A", "C-880de79e7049b60b")
r("PX1-P-108", AVQ, "broadcom.ai_semiconductor_revenue.q3fy2026", "Broadcom AI semiconductor revenue, Q3 fiscal 2026 (May - Jul 2026)", 16.7,
  "USD billion", "Q3 FY2026", "press release", "Q3 AI semiconductor revenue of $16.7 billion grew 221% year-over-year, and 54% "
  "quarter-over-quarter", "Custom AI accelerators (XPUs: Google's TPU and other customers) and AI networking. A cross-check on the "
  "non-NVIDIA designers in west_core.sales.2026: at the 65-70% XPU share Broadcom's management has stated (as Epoch relays) and "
  "Epoch's 11.7k a TPU v7 (0.92 B300e), about 0.9M B300e of XPUs in the quarter, against Epoch's Google TPU rows of about 0.64M "
  "B300e in Q2 2026: Broadcom's volume includes customers beyond Google (the coverage gap), so the H2 2026 imputation is, if anything, low.")

with open(OUT / "claims_px1_b.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=COLS)
    w.writeheader()
    for x in rows:
        w.writerow({k: x.get(k, "") for k in COLS})
print(len(rows), "rows")
