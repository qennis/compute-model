#!/usr/bin/env python3
"""R4 arithmetic: per-chip performance table, normalised growth steps, mix-weighted H100e per chip.
Run from research/Q4:  python3 work/scripts/R4_growth.py
Writes work/r4/draft_chip_growth.csv and work/r4/growth_steps.csv. Every input carries cand_ids.
Quarter index: Q1 2026 = 0 (so Q4 2026 = 3, Q1 2027 = 4, Q4 2028 = 11, Q4 2029 = 15).
Dates given as decimal years y.q (mid-quarter = year + (q-0.5)/4) are converted with dec().
Rate per quarter = (v1/v0)**(1/quarters) - 1 (compound). Log rate also shown.
"""
import csv, math, os
os.makedirs("work/r4", exist_ok=True)

def dec(year, q):            # mid-quarter decimal year
    return year + (q - 0.5) / 4
def midyear(year):           # Epoch spreads annual totals evenly over 4 quarters -> mid-year
    return year + 0.5

H100_8BIT = 1979.0           # Epoch H100e denominator: H100 dense FP8 (R4-001, R4-017)

# ------------------------------------------------------------------ chip table
# bf16/fp8/int8/fp4 are DENSE per package (GPU). None = not published/unknown.
# fp8 column holds the max 8-bit-or-higher rating (FP8 for Nvidia & 950+, INT8 for Ascend 910B/C and A100/V100 FP16).
chips = [
 # name, vendor, announce, first_ship, volume(decimal year, basis), bf16, fp8_or_int8, fp4, int8, hbm_gb, hbm_tbps, scaleup_gbps, tdp, node, h100e_epoch, cands, notes
 dict(chip="Tesla V100 SXM2", vendor="Nvidia", announce="2017-05", first_ship="2017-Q3", volume="2018Q1 (assumed; no Epoch rows)", vol_dec=dec(2018,1),
      bf16=125, e8=125, fp4=None, int8=None, hbm=32, bw=0.9, su=300, tdp=300, node="TSMC 12nm", h100e=None, cands="R4-032",
      notes="Tensor 125 TFLOPS is FP16 (no BF16, no 8-bit); 8-bit column uses the FP16 rating per Epoch's max-rate rule; volume date assumed"),
 dict(chip="A100 80GB SXM", vendor="Nvidia", announce="2020-05", first_ship="2020-06", volume="2020Q4 (assumed; no Epoch rows before 2022)", vol_dec=dec(2020,4),
      bf16=312, e8=624, fp4=None, int8=624, hbm=80, bw=2.039, su=None, tdp=400, node="TSMC 7nm", h100e=0.315, cands="R4-001; R4-016; R4-036",
      notes="NVLink bandwidth not captured in R4-016 (left blank); 2022Q1 Epoch 212k units/q"),
 dict(chip="H100 SXM 80GB", vendor="Nvidia", announce="2022-03", first_ship="2022-Q3 (6k Epoch)", volume="2023Q2 (151k/q Epoch)", vol_dec=dec(2023,2),
      bf16=989, e8=1979, fp4=None, int8=1979, hbm=80, bw=3.35, su=900, tdp=700, node="TSMC 4N", h100e=1.0, cands="R4-001; R4-017; R4-036",
      notes="Page prints 1,979 BF16 / 3,958 FP8 WITH sparsity; dense = half"),
 dict(chip="H800", vendor="Nvidia", announce="2023-03", first_ship="2023Q1 (7k)", volume="2023Q3 (56k/q)", vol_dec=dec(2023,3),
      bf16=989, e8=1979, fp4=None, int8=1979, hbm=None, bw=None, su=None, tdp=None, node="TSMC 4N", h100e=1.0, cands="R4-001; R4-036",
      notes="Same compute as H100 per Epoch (1979 8-bit); memory/NVLink cells left blank (no source opened); banned Oct 2023"),
 dict(chip="H20", vendor="Nvidia", announce="2023-11 (reported)", first_ship="2024Q1 (139k)", volume="2024Q1-Q2 (139k, 223k/q)", vol_dec=dec(2024,1),
      bf16=None, e8=296, fp4=None, int8=296, hbm=None, bw=None, su=None, tdp=None, node="TSMC 4N", h100e=0.150, cands="R4-001; R4-036",
      notes="No Nvidia datasheet found; only the 296 8-bit TOPS from Epoch chip_types is sourced; other cells left blank"),
 dict(chip="H200 SXM 141GB", vendor="Nvidia", announce="2023-11", first_ship="2024Q2", volume="2024Q2 (bucketed with H100 by Epoch)", vol_dec=dec(2024,2),
      bf16=989, e8=1979, fp4=None, int8=1979, hbm=141, bw=4.8, su=900, tdp=700, node="TSMC 4N", h100e=1.0, cands="R4-001; R4-018",
      notes="Compute = H100; memory +76% capacity, +43% bandwidth"),
 dict(chip="B200 (HGX, per GPU)", vendor="Nvidia", announce="2024-03", first_ship="2024Q4 (201k)", volume="2025Q1 (520k/q)", vol_dec=dec(2025,1),
      bf16=2250, e8=4500, fp4=9000, int8=4500, hbm=180, bw=8.0, su=1800, tdp=None, node="TSMC 4NP", h100e=2.527, cands="R4-001; R4-019; R4-034; R4-036",
      notes="CONFLICT: Epoch 8-bit 5,000 TOPS (H100e 2.527; GB200 rated +10% per Epoch methodology) vs HGX/DGX dense 4,500 (2.27)"),
 dict(chip="B300 (HGX, per GPU)", vendor="Nvidia", announce="2024-12", first_ship="2025Q2 (215k)", volume="2025Q3 (542k/q)", vol_dec=dec(2025,3),
      bf16=2250, e8=4500, fp4=13500, int8=None, hbm=None, bw=None, su=None, tdp=None, node="TSMC 4NP", h100e=2.527, cands="R4-001; R4-019; R4-036",
      notes="FP4 dense 13.5 PF (HGX 108 per 8); BF16/FP8 listed same as B200 (Epoch rates them equal at 8-bit); memory cells blank (not opened)"),
 dict(chip="Rubin (Vera Rubin NVL72, per GPU)", vendor="Nvidia", announce="2025-03", first_ship="2026H2", volume="2026Q4 (assumed)", vol_dec=dec(2026,4),
      bf16=4000, e8=17500, fp4=35000, int8=None, hbm=288, bw=19.2, su=3000, tdp=None, node="TSMC N3", h100e=8.843, cands="R4-001; R4-033",
      notes="Dense per NVIDIA footnote 3. FP8 17.5 PF is 3.9x B200 FP8 but BF16 only 1.78x; FP8/FP6 'training' rating, check footnote scope"),
 dict(chip="Ascend 910 (2019)", vendor="Huawei", announce="2019-08", first_ship="2019-Q3/Q4", volume="not at volume (2019-20)", vol_dec=dec(2019,4),
      bf16=256, e8=512, fp4=None, int8=512, hbm=None, bw=None, su=None, tdp=310, node="TSMC 7nm+ EUV", h100e=None, cands="R4-020",
      notes="R4-020 has FP16/INT8/TDP only"),
 dict(chip="Ascend 910B (B3/B4 mainstream)", vendor="Huawei", announce="none (never published)", first_ship="2022-23 samples", volume="2024 (Epoch: 100k/q flat across 2024)", vol_dec=midyear(2024),
      bf16=336, e8=672, fp4=None, int8=672, hbm=64, bw=1.6, su=None, tdp=400, node="SMIC N+1/N+2 (7nm class)", h100e=0.34, cands="R4-028; R4-031; R4-001; R4-002; R4-035",
      notes="CENTRAL 336 = Epoch 0.34 x1979/2; variants 280-400 BF16 (256 for 910B1/32GB). Epoch chip_types 0.190 uses 16-bit 376 and is the odd one out"),
 dict(chip="Ascend 910C (package of 2 dies)", vendor="Huawei", announce="2025-03 (Atlas 900 A3; slide says released Q1 2025)", first_ship="2024 (13k/q)", volume="2025 (Epoch: 150k/q from Q1 2025)", vol_dec=midyear(2025),
      bf16=752, e8=1504, fp4=None, int8=1504, hbm=128, bw=3.2, su=784, tdp=None, node="SMIC N+2 (7nm class); some TSMC dies pre-2025", h100e=0.77, cands="R4-006; R4-012; R4-029; R4-030; R4-001; R4-035",
      notes="BF16 750 (Atlas 800T A3) / 752 (paper-implied) / 780-800 (slide, SemiAnalysis); INT8 1504 back-solved from paper (first-party), Epoch assumes 2x FP16. Two compute dies + 8 HBM stacks"),
 dict(chip="Ascend 950PR", vendor="Huawei", announce="2025-09 (HC2025)", first_ship="2026Q1 per Huawei", volume="2026Q2 (Epoch 138k)", vol_dec=dec(2026,2),
      bf16=486, e8=1000, fp4=2000, int8=None, hbm=128, bw=1.6, su=2000, tdp=None, node="SMIC N+3", h100e=0.505, cands="R4-003; R4-011; R4-022; R4-001; R4-035",
      notes="FP8/FP4 from keynote (1 / 2 PFLOPS); BF16 486 is the 950DT figure on hiascend pages, assumed same compute die; no INT8 rating published"),
 dict(chip="Ascend 950DT", vendor="Huawei", announce="2025-09", first_ship="2026Q4", volume="2026Q4 (Huawei date; no Epoch rows)", vol_dec=dec(2026,4),
      bf16=486, e8=919, fp4=1780, int8=None, hbm=144, bw=4.0, su=2000, tdp=None, node="SMIC N+3", h100e=None, cands="R4-003; R4-004; R4-021; R4-022; R4-023",
      notes="CONFLICT: keynote 144 GB / 4 TB/s vs hiascend product pages 96 GB per NPU / 4.0 TB/s; FP8 1,000 (keynote) vs 919 (Atlas 950 SuperPoD page) vs 803 (Atlas 650E) per NPU; FP4 2,000 vs 1,780 vs 1,560"),
 dict(chip="Ascend 960DT", vendor="Huawei", announce="2025-09; accelerated 2026-09", first_ship="2027Q1", volume="2027Q1 (Huawei 'ready')", vol_dec=dec(2027,1),
      bf16=None, e8=2000, fp4=4000, int8=None, hbm=288, bw=9.6, su=None, tdp=None, node="SMIC N+3 (per Epoch)", h100e=None, cands="R4-039; R4-008",
      notes="Pulled forward 3 quarters from Q4 2027 at HC2026. 960PR: 2 PF FP8 / 8 PF FP4, ready 2027Q3"),
 dict(chip="Ascend 970", vendor="Huawei", announce="2025-09", first_ship="2028", volume="2028Q4 (HC2025 date; HC2026 says 'in 2028')", vol_dec=dec(2028,4),
      bf16=None, e8=4000, fp4=14000, int8=None, hbm=None, bw=None, su=4000, tdp=None, node="SMIC N+4 (per Epoch)", h100e=None, cands="R4-003; R4-010; R4-039",
      notes="CONFLICT: FP8 4 PF / FP4 8 PF (HC2025 keynote) vs FP4 14 PF (Epoch Sep 2026, source unseen); 14 PF FP4 would imply FP8 ~7 PF if the 1:2 ratio holds; Huawei HC2026: 'continue to double'"),
 dict(chip="Ascend 980", vendor="Huawei", announce="2026-09", first_ship="2029", volume="2029 (HC2026; quarter unknown, Q4 assumed)", vol_dec=dec(2029,4),
      bf16=None, e8=None, fp4=28000, int8=None, hbm=384, bw=None, su=None, tdp=None, node="unknown", h100e=None, cands="R4-010; R4-039",
      notes="28 PF FP4, 384 GB HBM are Epoch's report; Huawei HC2026 text only says specs continue to double"),
 dict(chip="Cambricon MLU370 (X8)", vendor="Cambricon", announce="2021-11", first_ship="2021-22", volume="n/a", vol_dec=dec(2021,4),
      bf16=None, e8=256, fp4=None, int8=256, hbm=None, bw=None, su=None, tdp=None, node="TSMC 7nm", h100e=None, cands="R4-037; R4-038",
      notes="256 TOPS INT8; FP16 96 TFLOPS (Aijian, D); LPDDR5"),
 dict(chip="Cambricon Siyuan 590", vendor="Cambricon", announce="2023", first_ship="2024Q1 (1k)", volume="2024Q4 (21k) -> 2026 (48k/q)", vol_dec=dec(2024,4),
      bf16=None, e8=512, fp4=None, int8=512, hbm=None, bw=None, su=None, tdp=None, node="SMIC 7nm", h100e=0.259, cands="R4-001; R4-035",
      notes="No Cambricon datasheet; 512 TOPS INT8 is Epoch's only"),
 dict(chip="MetaX C500", vendor="MetaX", announce="2023", first_ship="2023-24", volume="2024-25", vol_dec=None,
      bf16=280, e8=560, fp4=None, int8=560, hbm=64, bw=None, su=None, tdp=350, node="SMIC 7nm", h100e=None, cands="R4-043",
      notes="Vendor-claimed via aggregator; bandwidth unpublished"),
 dict(chip="Moore Threads MTT S5000", vendor="Moore Threads", announce="2026-02", first_ship="2026", volume="2026", vol_dec=None,
      bf16=None, e8=1000, fp4=None, int8=None, hbm=80, bw=1.6, su=784, tdp=None, node="unknown", h100e=None, cands="R4-027",
      notes="FP8 1,000 TFLOPS (dense/sparse not stated); H100e on paper 0.505"),
 dict(chip="Biren BR100", vendor="Biren", announce="2022-08", first_ship="2023 (tiny)", volume="n/a", vol_dec=None,
      bf16=1024, e8=2048, fp4=None, int8=2048, hbm=64, bw=None, su=2300, tdp=None, node="TSMC 7nm", h100e=None, cands="R4-044",
      notes="Launch claims; never benchmarked; not at volume"),
 dict(chip="Kunlunxin P800 / M100 / M300", vendor="Kunlunxin", announce="2025-11 (M100/M300)", first_ship="P800 2024; M100 early 2026; M300 early 2027", volume="unknown", vol_dec=None,
      bf16=None, e8=None, fp4=None, int8=None, hbm=None, bw=None, su=None, tdp=None, node="unknown", h100e=None, cands="R4-045",
      notes="Per-chip FLOPS not found in a primary source"),
 dict(chip="T-Head Zhenwu 810E", vendor="T-Head (Alibaba)", announce="2026-01", first_ship="2025-26", volume="unknown (IDC 265k cards 2025)", vol_dec=None,
      bf16=None, e8=None, fp4=None, int8=None, hbm=96, bw=None, su=700, tdp=None, node="unknown", h100e=None, cands="R4-046",
      notes="96 GB HBM2e, 700 GB/s interconnect; FLOPS not published"),
]

def tpp(c):
    """BIS 3A090 TPP = TOPS x bit length, max over formats, dense. Derived by me, not vendor-stated."""
    vals = []
    if c["bf16"]: vals.append(c["bf16"] * 16)
    if c["e8"]:   vals.append(c["e8"] * 8)
    if c["fp4"]:  vals.append(c["fp4"] * 4)
    return round(max(vals)) if vals else None

rows = []
for c in chips:
    h = c["h100e"] if c["h100e"] is not None else (round(c["e8"] / H100_8BIT, 3) if c["e8"] else None)
    rows.append([c["chip"], c["vendor"], c["announce"], c["first_ship"], c["volume"], c["bf16"] or "", c["e8"] or "", c["fp4"] or "",
                 c["int8"] or "", c["hbm"] or "", c["bw"] or "", c["su"] or "", c["tdp"] or "", tpp(c) or "", h if h is not None else "",
                 c["node"], c["cands"], c["notes"] + ("" if c["h100e"] is not None else " | h100e computed = 8-bit/1979 by me") ])
hdr = ["chip","vendor","announce_date","first_ship_date","volume_date","bf16_dense_tflops","fp8_dense_tflops (max 8-bit: INT8 for Ascend 910B/C, A100)","fp4_dense_tflops","int8_tops","hbm_gb","hbm_tbps","scaleup_gbps","tdp_w","tpp (derived max over formats)","h100e","foundry_node","cand_ids","notes"]
with open("work/r4/draft_chip_growth.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(hdr); w.writerows(rows)

# ------------------------------------------------------------------ growth steps
C = {c["chip"].split(" (")[0] if False else c["chip"]: c for c in chips}
def byname(prefix):
    for c in chips:
        if c["chip"].startswith(prefix): return c
    raise KeyError(prefix)

steps = []
def step(label, metric, a_name, b_name, a_val, b_val, a_dec, b_dec, cands, note=""):
    q = (b_dec - a_dec) * 4.0
    ratio = b_val / a_val
    rate = ratio ** (1.0 / q) - 1 if q > 0 and ratio > 0 else float("nan")
    lg = math.log(ratio) / q if q > 0 and ratio > 0 else float("nan")
    steps.append([label, metric, a_name, b_name, a_val, b_val, round(a_dec, 3), round(b_dec, 3), round(q, 2), round(ratio, 3), round(rate, 4), round(lg, 4), cands, note])

def get(prefix, key): return byname(prefix)[key]
def vd(prefix): return byname(prefix)["vol_dec"]

# --- Nvidia, dense BF16/FP16 per GPU, between volume dates
nv = [("Tesla V100","A100"),("A100","H100 SXM"),("H100 SXM","B200"),("B200","Rubin")]
for a, b in nv:
    step("Nvidia generation step", "dense BF16/FP16 per GPU", byname(a)["chip"], byname(b)["chip"], get(a,"bf16"), get(b,"bf16"), vd(a), vd(b), byname(a)["cands"]+"; "+byname(b)["cands"],
         "volume dates for V100, A100, Rubin are assumptions (see chip table)")
# --- Nvidia, max 8-bit (Epoch rule: A100/V100 use 8-bit INT8 or FP16 as listed)
for a, b in [("A100","H100 SXM"),("H100 SXM","B200"),("B200","Rubin")]:
    step("Nvidia generation step", "max 8-bit dense per GPU (FP8; INT8 for A100)", byname(a)["chip"], byname(b)["chip"], get(a,"e8"), get(b,"e8"), vd(a), vd(b), byname(a)["cands"]+"; "+byname(b)["cands"], "")
step("Nvidia generation step", "max 8-bit, Epoch rating for B200 (5,000)", "H100 SXM", "B200 (Epoch 5,000)", 1979, 5000, vd("H100 SXM"), vd("B200"), "R4-001", "Epoch counts GB200-rated 5,000 TOPS")
step("Nvidia long run", "dense BF16/FP16 per GPU", "Tesla V100", "Rubin", 125, 4000, vd("Tesla"), vd("Rubin"), "R4-032; R4-033", "32x over ~35 quarters")
step("Nvidia measured", "MLPerf Training per-accelerator, max over workloads (A100 v2.1 -> H100 v3.0)", "A100", "H100 SXM", 1.0, 3.1, vd("A100"), vd("H100 SXM"), "R4-042", "dates = volume dates of the chips (A100 assumed 2020Q4), not the MLPerf rounds; includes <=17% software gain")
# MLPerf H100 -> Blackwell: 2.22x per GPU over H100 volume (2023Q2) -> B200 volume (2025Q1)
step("Nvidia measured", "MLPerf Training v5.0 Llama 3.1 405B @512 GPUs (inverse of time)", "H100/Hopper", "Blackwell", 1.0, 269.12/121.09, vd("H100 SXM"), vd("B200"), "R4-026", "dates = volume dates of H100 and B200, not the MLPerf rounds")

# --- Ascend history (package level)
# BF16 dense
step("Ascend history", "dense BF16/FP16 per package", "910 (2019, 256)", "910B (central 336)", 256, 336, 2019.875, vd("Ascend 910B"), "R4-020; R4-028; R4-031", "910 never at volume: date = launch")
step("Ascend history", "dense BF16/FP16 per package", "910B (336)", "910C (752)", 336, 752, vd("Ascend 910B"), vd("Ascend 910C"), "R4-028; R4-029; R4-030",
     "package-level; 910C = 2 dies + 8 HBM stacks, so per-die/per-wafer growth ~0 (see per-die step)")
step("Ascend history", "dense BF16/FP16 per package: 910B low (280) to 910C high (800)", "910B (280)", "910C (800)", 280, 800, vd("Ascend 910B"), vd("Ascend 910C"), "R4-028", "upper envelope of spec ranges")
step("Ascend history", "dense BF16/FP16 per package: 910B high (400) to 910C low (750)", "910B (400)", "910C (750)", 400, 750, vd("Ascend 910B"), vd("Ascend 910C"), "R4-031; R4-030", "lower envelope")
step("Ascend history", "dense BF16/FP16 PER DIE (910C = 2 dies)", "910B (336, 1 die)", "910C (376 per die)", 336, 376, vd("Ascend 910B"), vd("Ascend 910C"), "R4-029; R4-028", "closest to 'per litho input'; assumes 910B die = 910C die (not verified in a source)")
step("Ascend history", "8-bit dense (INT8) per package = Epoch H100e", "910B (0.34)", "910C (0.77)", 0.34, 0.77, vd("Ascend 910B"), vd("Ascend 910C"), "R4-001; R4-035", "same as Epoch timelines ratio")
step("Ascend history", "dense BF16 per package", "910C (752)", "950DT/PR (486)", 752, 486, vd("Ascend 910C"), vd("Ascend 950PR"), "R4-022; R4-023; R4-029", "BF16 per package FALLS; 950 is a low-precision part")
step("Ascend history", "max 8-bit dense per package (INT8 910C -> FP8 950PR)", "910C (1504 INT8)", "950PR (1000 FP8)", 1504, 1000, vd("Ascend 910C"), vd("Ascend 950PR"), "R4-029; R4-003; R4-001", "Epoch H100e 0.77 -> 0.505; falls unless 950 also runs INT8 at ~2x FP8 (unpublished)")
step("Ascend history", "per package, any format Huawei markets (910C FP16 752 -> 950PR FP4 2000)", "910C", "950PR", 752, 2000, vd("Ascend 910C"), vd("Ascend 950PR"), "R4-029; R4-003", "NOT like for like (FP4 vs FP16); shown to bound what a headline-format comparison gives")

# --- Ascend roadmap (Huawei-stated FP8 per chip, doubling per generation)
q0 = dec(2026,1); 
step("Ascend roadmap (HC2025 dates)", "FP8 per chip", "950PR (Q1 2026)", "960 (Q4 2027)", 1000, 2000, dec(2026,1), dec(2027,4), "R4-003", "")
step("Ascend roadmap (HC2025 dates)", "FP8 per chip", "960 (Q4 2027)", "970 (Q4 2028)", 2000, 4000, dec(2027,4), dec(2028,4), "R4-003", "")
step("Ascend roadmap (HC2025 dates)", "FP8 per chip", "950PR (Q1 2026)", "970 (Q4 2028)", 1000, 4000, dec(2026,1), dec(2028,4), "R4-003", "")
step("Ascend roadmap (HC2026 dates)", "FP8 per chip", "950PR (Q1 2026)", "960DT (Q1 2027)", 1000, 2000, dec(2026,1), dec(2027,1), "R4-039; R4-003", "960DT pulled forward 3 quarters")
step("Ascend roadmap (HC2026 dates)", "FP8 per chip", "960DT (Q1 2027)", "970 (Q4 2028)", 2000, 4000, dec(2027,1), dec(2028,4), "R4-039; R4-003", "970 quarter assumed Q4 2028")
step("Ascend roadmap (HC2026 dates)", "FP8 per chip, if 'doubling' holds to 980", "950PR (Q1 2026)", "980 (Q4 2029, 8 PF assumed)", 1000, 8000, dec(2026,1), dec(2029,4), "R4-039", "980 FP8 is my extrapolation, not a Huawei number")
step("Ascend roadmap (Epoch FP4)", "FP4 per chip", "950 (2 PF, Q1 2026)", "970 (14 PF, Q4 2028)", 2000, 14000, dec(2026,1), dec(2028,4), "R4-010", "Epoch Sep 2026 revision")
step("Ascend roadmap (Epoch FP4)", "FP4 per chip", "950 (2 PF, Q1 2026)", "980 (28 PF, Q4 2029)", 2000, 28000, dec(2026,1), dec(2029,4), "R4-010", "start 950PR Q1 2026")
step("Ascend roadmap (Epoch FP4)", "FP4 per chip", "950DT (2 PF, Q4 2026)", "980 (28 PF, Q4 2029)", 2000, 28000, dec(2026,4), dec(2029,4), "R4-010", "start 950DT Q4 2026: reproduces conv.chip_growth_q note's ~0.25")
step("Ascend roadmap (Epoch FP4)", "FP4 per chip", "950PR (2 PF, Epoch volume Q2 2026)", "980 (28 PF, mid-2029)", 2000, 28000, dec(2026,2), dec(2029,2), "R4-010; R4-035", "alternative dates")
# 8-bit H100e, full path 910B -> 970 (FP8 4 PF)
step("Ascend 910B to roadmap", "max 8-bit per package (H100e)", "910B (0.34, 2024 vol.)", "960DT (1.01, Q1 2027)", 0.34, 2000/1979, vd("Ascend 910B"), dec(2027,1), "R4-028; R4-039", "")
step("Ascend 910B to roadmap", "max 8-bit per package (H100e)", "910B (0.34, 2024 vol.)", "970 (2.02, Q4 2028)", 0.34, 4000/1979, vd("Ascend 910B"), dec(2028,4), "R4-028; R4-003", "")
step("Ascend 910B to roadmap", "max 8-bit per package (H100e)", "910C (0.76, 2025 vol.)", "970 (2.02, Q4 2028)", 0.76, 4000/1979, vd("Ascend 910C"), dec(2028,4), "R4-029; R4-003", "")

# --- mix-weighted H100e per chip shipped (R4-047; computed from Epoch rows)
mix = {"Huawei": {2024:(450e3,180e3), 2025:(800e3,528e3), 2026:(566e3,407e3)},
       "Nvidia all": {2022:(835e3,290e3), 2023:(1294e3,1098e3), 2024:(3838e3,3329e3), 2025:(4458e3,8920e3), 2026:(3387e3,8515e3)},
       "Nvidia China-spec": {2022:(28e3,8.82e3), 2023:(209e3,145e3), 2024:(958e3,143e3), 2025:(531e3,79e3)}}
center = {2022:2022.5, 2023:2023.5, 2024:2024.5, 2025:2025.5}   # Epoch rows spread evenly: calendar-year centre
centre_2026 = {"Huawei": 2026.25, "Nvidia all": 2026.375}      # Huawei rows end 2026Q2 (H1 centre); Nvidia rows end 2026Q3 (Q1-Q3 centre)
print("\nMix-weighted H100e per chip shipped (units, H100e from Epoch rows, R4-047):")
for k, d in mix.items():
    prev = None
    for y in sorted(d):
        u, h = d[y]; per = h / u
        dc = center.get(y, centre_2026.get(k))
        print(f"  {k} {y}: {u/1e3:.0f}k units, {h/1e3:.0f}k H100e -> {per:.3f} per chip (centre {dc})")
        if prev:
            step("Mix-weighted H100e per chip shipped", f"{k} (Epoch rows)", f"{k} {prev[0]}", f"{k} {y}", round(prev[1],3), round(per,3), prev[2], dc, "R4-047; R4-035; R4-036", "")
        prev = (y, per, dc)
step("Mix-weighted H100e per chip shipped", "Nvidia all (Epoch rows)", "Nvidia all 2022", "Nvidia all 2025", round(290/835,3), round(8920/4458,3), 2022.5, 2025.5, "R4-047", "mix shift A100->H100->Blackwell")
# Bernstein-split sensitivity for Huawei 2025 (Epoch methodology text: Bernstein 350k+350k)
alt25 = (350*0.34 + 350*0.77) / 700
step("Mix-weighted H100e per chip shipped", "Huawei 2025 with Bernstein 350k/350k split", "Huawei 2024", "Huawei 2025 (Bernstein split)", round(180/450,3), round(alt25,3), 2024.5, 2025.5, "R4-047; R4-028", "sensitivity to unit split")
alt25b = (152*0.34 + 653*0.77) / 805
step("Mix-weighted H100e per chip shipped", "Huawei 2025 with SemiAnalysis 152k/653k split", "Huawei 2024", "Huawei 2025 (SemiAnalysis split)", round(180/450,3), round(alt25b,3), 2024.5, 2025.5, "R4-047; R4-028", "sensitivity to unit split")

# --- measured effective performance ratios
print("\nMeasured effective performance (R4-012, R4-013, R4-015, R4-040, R4-041):")
dec_910c, dec_h100 = 1943, 2172
pre_910c, pre_h100 = 5655, 6288
pre_910c_p, pre_h100_p = 6688, 7417
print(f"  CloudMatrix-Infer decode per NPU / SGLang H100 per GPU = {dec_910c/dec_h100:.3f}")
print(f"  prefill default = {pre_910c/pre_h100:.3f}; perfect-EPLB = {pre_910c_p/pre_h100_p:.3f}")
print(f"  peak 8-bit ratio 910C/H100 = {1504/1979:.3f} -> measured/peak = {(dec_910c/dec_h100)/(1504/1979):.2f}x")
for nm, mfu, peaks in [("Pangu Ultra 52% on 8,192 NPU (910B-class, BF16 peak 313-400, central 336)", 0.52, (313,336,400)),
                       ("Pangu Ultra MoE 30% on 6K NPU", 0.30, (313,336,400))]:
    eff = [mfu*p for p in peaks]
    llama = 0.43*989
    print(f"  {nm}: effective {eff[0]:.0f}/{eff[1]:.0f}/{eff[2]:.0f} TFLOPS per NPU vs Llama-3 H100 {llama:.0f} -> ratio {eff[0]/llama:.2f}/{eff[1]/llama:.2f}/{eff[2]/llama:.2f}")
print(f"  vs reported 60% of H100 inference (DeepSeek via TrendForce, R4-024, grade D): CloudMatrix self-measure {dec_910c/dec_h100:.2f}")
print(f"  Atlas 900 A3 SuperPoD 300 PFLOPS/384 = {300e3/384:.0f} TFLOPS per package (precision unstated, R4-005)")

with open("work/r4/growth_steps.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["family","metric","from","to","from_value","to_value","from_date_decimal_year","to_date_decimal_year","quarters","ratio","rate_per_quarter_compound","log_rate_per_quarter","cand_ids","note"])
    w.writerows(steps)

print("\nGrowth steps (compound rate per quarter):")
for s in steps:
    print(f"  {s[0][:34]:34s} | {s[1][:52]:52s} | {s[2][:26]:26s} -> {s[3][:28]:28s} | q={s[8]:5.2f} ratio={s[9]:6.2f} rate={s[10]*100:6.1f}%")
