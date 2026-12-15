#!/usr/bin/env python3
"""Q4 verifier: vintage_stock.csv, stock totals, frontier-usable split, N_Z0. Run from research/Q4.
Every input row cites claim_ids (claims.csv) or B-files; assumptions are labelled ASSUMPTION with grade D."""
import csv, json, random, statistics as st
random.seed(20261015)
N = 20000
def tri(l, c, h):
    if h <= l: return c
    c = min(max(c, l), h)
    return random.triangular(l, h, c)

# (period, end_date, chip, vendor, stream, location, units l/c/h, h100e per unit l/c/h, claim_ids, grade, note, kind)
# kind: stock = installed by end of period (shipments, no retirement); proj = projection to 2026-12-31; memo = not additive
V = [
 ("pre-2022","2021-12-31","A100/V100/T4 (pre-2022 data-centre GPUs, unsplit)","Nvidia","licensed","China", 10000,100000,220000, 0.063,0.25,0.315,
  "Q4-1-017; Q4-2-002","D","ASSUMPTION: FY2021-22 China revenue $11.0bn all products (A); 0-20% data-centre GPUs at ~$10k gives 0-220k cards; floor = Fire-Flyer 2's 10,000 A100 (A). Epoch's China rows start 2022-01.","stock"),
 ("2022","2022-12-31","A100 (sold to China in 2022 before the Oct rule)","Nvidia","licensed","China", 51484,73058,107489, 0.315,0.315,0.315,
  "Q4-1-027; Q4-4-036; Q4-4-001","B","Epoch owners cumulative 2022 (101,190; 73,001-143,981) minus A800 Q4 2022 (28,132; 21,517-36,492).","stock"),
 ("2022Q4","2022-12-31","A800 80GB","Nvidia","licensed","China", 21517,28132,36492, 0.315,0.315,0.315, "Q4-4-036; Q4-4-001","B","Epoch timelines row (re-fetched).","stock"),
 ("2023","2023-12-31","A800 80GB","Nvidia","licensed","China", 71351,93286,121010, 0.315,0.315,0.315, "Q4-4-036; Q4-1-026","B","Sum of Epoch quarters (re-fetched); FT: ~100k A800 ordered for 2023 (C).","stock"),
 ("2023","2023-12-31","H800","Nvidia","licensed","China", 93120,115429,143647, 1.0,1.0,1.0, "Q4-4-036; Q4-4-001","B","Sum of Epoch quarters (re-fetched).","stock"),
 ("2024","2024-12-31","H20 96GB","Nvidia","licensed","China", 737395,958410,1246802, 0.15,0.15,0.15, "Q4-4-036; Q4-1-033","B","Epoch quarters; Bloomberg ~1M (C). H100e understates its memory bandwidth (4.0 TB/s).","stock"),
 ("2025","2025-12-31","H20 96GB","Nvidia","licensed","China", 408922,531486,691414, 0.15,0.15,0.15, "Q4-4-036","B","Epoch Q1-Q3 2025; zero after the April 2025 licence rule.","stock"),
 ("2025","2025-12-31","Instinct MI308X","AMD","licensed","China", 26053,31859,38862, 0.33,0.33,0.33, "Q4-1-030","B","Epoch owners cumulative.","stock"),
 ("2026 to Aug","2026-08-31","H200 141GB","Nvidia","licensed","mainland China (arrivals)", 10000,20000,36000, 1.0,1.0,1.0, "Q6-2-003; B9b §1.5","C","FT via TNW ~20k; high = 10-Q ceiling. Q6 owns forward flows.","stock"),
 ("2026 Sep-Dec","2026-12-31","H200 141GB (further batches)","Nvidia","licensed","mainland China (arrivals)", 0,10000,60000, 1.0,1.0,1.0, "Q6-2-001; Q3S-031","D","PROJECTION, arrivals in mainland China (night3 q3block, 20 Nov 2026). Values unchanged. Stale guide replaced: Nvidia billed $2.4bn licensed Hopper to China in Aug-Oct 2026 (Q3 FY27, A) and ships none from Q4. Most of it is held in Hong Kong pending Beijing's approval (Reuters 5 Nov, C). The 60k high is a judgement that Beijing releases little of the HK stock before year-end.","proj"),
 ("2026Q3 memo","2026-10-25","H200 shipped by Nvidia, not arrived in the mainland (memo)","Nvidia","licensed","Hong Kong (shipped, not arrived)", 75000,85000,90000, 1.0,1.0,1.0, "Q3S-031; RDR-033","C","NOT ADDITIVE: $2.4bn at about $27-32k per chip (RDR-033, B) = ~75-89k H200 shipped in Aug-Oct 2026, of which few had arrived. Released stock would enter the arrival rows; see the H200 fold states.","memo"),
 ("2023","2023-12-31","Ascend 910B","Huawei","domestic","China", 1600,20000,100000, 0.28,0.34,0.40, "Q4-4-048","D","Floor = Baidu's 1,600-chip order (C). Central/high are ASSUMPTIONS: no 2023 volume source; Epoch rows start 2024. Immaterial (<0.03M H100e).","stock"),
 ("2024","2024-12-31","Ascend 910B","Huawei","domestic","China", 350000,400000,500000, 0.28,0.354,0.40, "Q4-1-001; Q4-1-008; Q4-4-028","B","Epoch synthesis; mixed SMIC and TSMC dies.","stock"),
 ("2024","2024-12-31","Ascend 910C","Huawei","domestic","China", 25000,50000,100000, 0.76,0.772,0.79, "Q4-1-002","C","Single analyst (SemiAnalysis) per Epoch.","stock"),
 ("2025","2025-12-31","Ascend 910B","Huawei","domestic","China", 150000,200000,266000, 0.28,0.336,0.40, "Q4-1-003; Q4-1-008","B","Epoch.","stock"),
 ("2025","2025-12-31","Ascend 910C","Huawei","domestic","China", 300000,600000,700000, 0.76,0.768,0.79, "Q4-1-004; Q4-1-008; Q4-1-023; Q4-1-025; Q4-1-019","C","Epoch 600k (SemiAnalysis 653k, Bernstein 350k); low widened to Bloomberg-implied ~300k. IDC: Huawei 812k all models (consistent with Epoch 800k).","stock"),
 ("2026H1","2026-06-30","Ascend 910C","Huawei","domestic","China", 138000,427971,778000, 0.76,0.788,0.79, "Q4-1-005; Q4-1-035","C","Epoch H1 2026 update; IDC Huawei H1 2026 572k all models.","stock"),
 ("2026Q2","2026-06-30","Ascend 950PR","Huawei","domestic","China", 108000,138000,168000, 0.46,0.505,0.505, "Q4-1-006; Q4-4-001; Q4-4-021","C","First volume quarter. Low per-unit from 950DT product pages (0.92 PF FP8).","stock"),
 ("2026H2","2026-12-31","Ascend 910C/950PR/950DT (mix)","Huawei","domestic","China", 500000,934000,1200000, 0.46,0.6,0.79, "Q4-1-038; Q4-1-023","D","PROJECTION: Epoch median 1.5M Ascend units in 2026 minus H1 566k = 934k; low = H1 pace less; high = Bloomberg plan (600k 910C + 950). Per-unit is a mix assumption.","proj"),
 ("2024","2024-12-31","Siyuan 590","Cambricon","domestic","China", 24000,25000,27000, 0.259,0.259,0.259, "Q4-1-007; Q4-1-030","B","Epoch, anchored on the annual report.","stock"),
 ("2025","2025-12-31","Siyuan 590 (chips and boards, all product lines)","Cambricon","domestic","China", 100000,110232,117436, 0.259,0.259,0.259, "Q4-1-009; Q4-1-007; Q4-1-020","A","Filing: 117,436 sold all lines (A); Epoch edge-adjusted 110,232; IDC 116k.","stock"),
 ("2026H1","2026-06-30","Siyuan 590","Cambricon","domestic","China", 85400,95717,106200, 0.259,0.259,0.259, "Q4-1-007; Q4-1-012","C","Epoch H1 2026 rows; revenue +108% y/y.","stock"),
 ("2026H2","2026-12-31","Siyuan 590/690","Cambricon","domestic","China", 90000,150000,400000, 0.259,0.3,0.5, "Q4-1-007","D","PROJECTION: Bloomberg via Epoch, 500k 2026 target incl. up to 300k 590/690 (C); low = H1 pace.","proj"),
 ("2024","2024-12-31","Other domestic (T-Head, Kunlunxin, Hygon, MetaX, Enflame, Iluvatar, others)","various","domestic","China", 200000,345000,450000, 0.13,0.25,0.5, "Q4-2-022; Q4-1-022; Q4-1-043","C (units) / D (per unit)","IDC 2024: domestic brands >820k cards (B) less Epoch Huawei 450k and Cambricon 25k = ~345k. Per-unit is an ASSUMPTION spanning MetaX C500 0.28, Siyuan 590 0.26, MLU370 0.13, Kunlun P800 ~0.35.","stock"),
 ("2025","2025-12-31","T-Head PPU (Zhenwu)","Alibaba","domestic","China", 200000,265000,265000, 0.15,0.3,0.5, "Q4-1-020; Q4-1-042; Q4-4-046","C (units) / D (per unit)","IDC via Reuters; captive to Alibaba Cloud. No FLOPS published (ASSUMPTION per unit).","stock"),
 ("2025","2025-12-31","Kunlunxin P800","Baidu","domestic","China", 80000,116000,116000, 0.17,0.35,0.35, "Q4-1-020; Q4-2-012","C (units) / D (per unit)","IDC; 32k-card P800 cluster lit Apr 2025. Per unit from FP16 345 TFLOPS (ifeng, C) x2 for 8-bit.","stock"),
 ("2025","2025-12-31","Other domestic (Hygon, MetaX, Enflame, Iluvatar, Moore Threads, Biren)","various","domestic","China", 160000,341000,341000, 0.13,0.25,0.5, "Q4-1-042; Q4-1-015; Q4-1-022; Q4-1-043","C (units) / D (per unit)","IDC domestic 1.65M less Huawei 812k, T-Head 265k, Kunlunxin 116k, Cambricon 116k = 341k; low = sum of filings/prospectus relays (MetaX 38.6k A, Enflame 64.9k C, Iluvatar ~31k C) plus Hygon ~25k (ASSUMPTION).","stock"),
 ("2026H1","2026-06-30","Other domestic (T-Head, Kunlunxin, Hygon, others)","various","domestic","China", 280000,430000,660000, 0.13,0.28,0.5, "Q4-1-034","C (units) / D (per unit)","IDC H1 2026 shares: T-Head 7%, Kunlunxin 4%, Hygon 3% of 2.008M = 281k; plus 0-377k remainder after Nvidia, Huawei, Cambricon (includes AMD and others).","stock"),
 ("2026H2","2026-12-31","Other domestic (projection)","various","domestic","China", 280000,430000,800000, 0.13,0.3,0.5, "Q4-1-034","D","PROJECTION: H1 pace repeated; high allows growth.","proj"),
 ("2024","2024-12-31","Nvidia Hopper/Blackwell (smuggled)","Nvidia","smuggled","China", 69044,170895,450858, 0.925,0.928,0.93, "Q4-1-029","B","Epoch owners cumulative 2024: 158,675 H100e (63,917-416,836).","stock"),
 ("2025","2025-12-31","Nvidia Hopper/Blackwell (smuggled)","Nvidia","smuggled","China", 110000,294867,751000, 1.7,1.71,1.72, "Q4-1-029; Q6-3-010","B","Epoch cumulative difference 2025: 503,373 H100e; Epoch 2025 estimate 480k (189k-1,289k) H100e, 280k chips (110k-751k).","stock"),
 ("2026","2026-12-31","Nvidia (mostly Blackwell, smuggled)","Nvidia","smuggled","China", 60000,140000,320000, 2.5,2.5,2.5, "Q6-3-011; Q6 flows.csv","D","PROJECTION/ASSUMPTION: no 2026 estimate exists. Epoch 2025Q4 96k H100e/q; Q6 reads 2026 signals as mostly down: 0.15/0.35/0.80M H100e for 2026 at 2.5 H100e per chip.","proj"),
 ("2024-10","2024-10-31","TSMC-made Ascend dies (memo)","Huawei via intermediaries","foreign_die","China", 2900000,2900000,2900000, 0,0,0, "Q4-1-039","C","NOT ADDITIVE: inside the Huawei rows (used up by ~mid-2026).","memo"),
 ("2024-12","2024-12-31","Foreign HBM stacks (memo)","Samsung mostly","foreign_die","China", 10000000,13000000,13000000, 0,0,0, "Q4-1-040","C","NOT ADDITIVE: enough for ~1.6M 910C.","memo"),
]
# offshore rented, H100e (Q6 owns flows)
OFF = {"2026Q1": (600000,1026000,1800000,"B9b §4 (ChinaTalk); Q4-2-008; Q4-2-009","B"),
       "2026-10": ("",1370000,"","Q6-D-001 (four Epoch-tracked Johor/Batam sites; Chinese tenants tagged 'likely'/'speculative')","C"),
       "2027Q1": (1000000,1640000,2340000,"Q6-D-001; Q6 rented additions 0.3/0.65/1.3M H100e a year; B9b §4 (ChinaTalk 2026Q1 0.6-1.8M)","D")}

rows=[]; der=[]
for (per,end,chip,ven,stream,loc,ul,uc,uh,hl,hc,hh,cl,g,note,kind) in V:
    rows.append(dict(period=per,end_date=end,chip_model=chip,vendor=ven,stream=stream,location=loc,kind=kind,
        units_low=ul,units_central=uc,units_high=uh,h100e_per_unit_low=hl,h100e_per_unit_central=hc,h100e_per_unit_high=hh,
        h100e_low=round(ul*hl),h100e_central=round(uc*hc),h100e_high=round(uh*hh),claim_ids=cl,grade=g,notes=note))
for k,(l,c,h,cl,g) in OFF.items():
    rows.append(dict(period=k,end_date={"2026Q1":"2026-03-31","2026-10":"2026-10-31","2027Q1":"2027-03-31"}[k],chip_model="Nvidia (A100/H100/B200/B300 mix), rented abroad",vendor="Nvidia",stream="rented",location="offshore",kind="offshore_stock",
        units_low="",units_central="",units_high="",h100e_per_unit_low="",h100e_per_unit_central="",h100e_per_unit_high="",
        h100e_low=l,h100e_central=c,h100e_high=h,claim_ids=cl,grade=g,notes=("DERIVED: 1.37M (Oct 2026) + 5/12 of a year of Q6 additions 0.3/0.65/1.3M = 1.49/1.64/2.34M; low lowered to 1.0M because the Epoch tenant tags are likely/speculative and ChinaTalk 2026Q1 low is 0.6M. " if k=="2027Q1" else "")+"Stock level in H100e, not additive across rows. Most revocable stream (Q6)."))
cols=list(rows[0].keys())
with open("vintage_stock.csv","w",newline="",encoding="utf-8") as f:
    w=csv.DictWriter(f,fieldnames=cols); w.writeheader(); w.writerows(rows)

# ---- Monte Carlo totals (independent triangular draws per row; units x per-unit) ----
def draw_row(r):
    return tri(r[6],r[7],r[8])*tri(r[9],r[10],r[11])
def total(pred):
    out=[]
    for _ in range(N):
        out.append(sum(draw_row(r) for r in V if pred(r)))
    out.sort(); return out
def q(xs,p): return xs[int(p*(len(xs)-1))]
end2025 = total(lambda r: r[15]=="stock" and r[1]<="2025-12-31")
mid2026 = total(lambda r: r[15]=="stock" and r[1]<="2026-08-31")
end2026 = total(lambda r: r[15] in ("stock","proj"))
log=[]
def rep(name,xs):
    s=f"{name}: P10 {q(xs,.1)/1e6:.2f}  P50 {q(xs,.5)/1e6:.2f}  P90 {q(xs,.9)/1e6:.2f} M H100e (corner low {sum(r[6]*r[9] for r in V if False)/1e6})"
    return (q(xs,.1),q(xs,.5),q(xs,.9))
T={}
for name,xs in [("in-China stock end-2025 (shipped, no retirement)",end2025),("in-China stock mid-2026",mid2026),("in-China stock end-2026 (incl. H2 projections)",end2026)]:
    T[name]=(q(xs,.1),q(xs,.5),q(xs,.9)); log.append(f"{name}: P10 {T[name][0]/1e6:.2f} / P50 {T[name][1]/1e6:.2f} / P90 {T[name][2]/1e6:.2f} M H100e")
# composition at end-2026 by stream (central products)
comp={}
for r in V:
    if r[15] in ("stock","proj"):
        comp[r[4]]=comp.get(r[4],0)+r[7]*r[10]
tot=sum(comp.values())
log.append("composition end-2026 central (H100e): "+", ".join(f"{k} {v/1e6:.2f}M ({v/tot:.0%})" for k,v in comp.items()))
# vintage (age) mix at end-2026, central
vint={}
for r in V:
    if r[15] in ("stock","proj"):
        y=r[1][:4]; y="<=2022" if y<="2022" else y
        vint[y]=vint.get(y,0)+r[7]*r[10]
log.append("vintage mix end-2026 central: "+", ".join(f"{k} {v/tot:.0%}" for k,v in sorted(vint.items())))

# ---- 2027Q1: end-2026 + Q1 2027 additions - retirements ----
# Q1 2027 in-China additions: domestic output (denominator) + smuggled + licensed
def draw_q1_2027():
    dom = tri(0.30e6,0.36e6,0.50e6)   # domestic H100e per quarter at 2027Q1 (B9b 0.30; Epoch H2-2026 pace 0.28; Goldman 2027 4.8M units)
    smug = tri(0.03e6,0.09e6,0.24e6)   # Q6 nonfab.smuggled.share 0.10/0.30/0.80 x 0.30M H100e, already per quarter
    lic = tri(0.0015e6,0.009e6,0.021e6) # Q6 ration level 0.005/0.03/0.07 x 0.30M per quarter
    return dom, smug+lic
phys = (0.0005,0.001,0.003)  # unrepaired loss per quarter (retirement.csv)
FUSH = {}  # filled below
res=[]
# frontier-usable shares by stream: (T1k, T2k, T10k) each (low, central, high). ASSUMPTIONS anchored as noted in stock_split.csv
S = {
 "licensed_nvidia": [(0.70,0.85,0.95),(0.60,0.80,0.90),(0.25,0.45,0.65)],
 "pre2023_nvidia":  [(0.40,0.60,0.80),(0.30,0.50,0.70),(0.10,0.25,0.40)],
 "smuggled":        [(0.25,0.50,0.75),(0.20,0.40,0.65),(0.05,0.15,0.35)],
 "huawei":          [(0.40,0.60,0.80),(0.35,0.50,0.70),(0.26,0.35,0.50)],
 "cambricon":       [(0.40,0.70,0.90),(0.35,0.60,0.85),(0.10,0.30,0.50)],
 "other_domestic":  [(0.35,0.55,0.75),(0.25,0.45,0.65),(0.10,0.25,0.40)],
}
def cls(r):
    if r[4]=="smuggled": return "smuggled"
    if r[4]=="licensed": return "pre2023_nvidia" if r[1]<="2022-12-31" else "licensed_nvidia"
    if r[3]=="Huawei": return "huawei"
    if r[3]=="Cambricon": return "cambricon"
    return "other_domestic"
out={k:[] for k in ["all_china","all_in","fu1_china","fu2_china","fu10_china","fu1_all","fu2_all","fu10_all","owner_china","dom","nz_all","nz_china","nz_fu1","nz_fu2","nz_fu10","nz_fu1_china","nz_fu2_china","nz_fu10_china","sh1","sh2","sh10"]}
for _ in range(N):
    shares=[{k:tri(*S[k][t]) for k in S} for t in range(3)]
    tot_c=0; fu=[0,0,0]
    for r in V:
        if r[15] not in ("stock","proj"): continue
        x=draw_row(r); tot_c+=x
        for t in range(3): fu[t]+=x*shares[t][cls(r)]
    dom,oth=draw_q1_2027()
    newq=dom+oth
    loss=tri(*phys)  # one quarter of physical loss on the end-2026 stock (end-2026 to 2027Q1)
    tot_c*=(1-loss); fu=[f*(1-loss) for f in fu]
    # new chips in 2027Q1 get the Huawei shares (domestic dominates the inflow)
    tot_c+=newq; fu=[fu[t]+newq*shares[t]["huawei"] for t in range(3)]
    off=tri(1.0e6,1.64e6,2.34e6)
    out["all_china"].append(tot_c); out["all_in"].append(tot_c+off)
    for t,nm in enumerate(["1","2","10"]):
        out[f"fu{nm}_china"].append(fu[t]); out[f"fu{nm}_all"].append(fu[t]+off); out[f"sh{nm}"].append(fu[t]/tot_c)
    out["dom"].append(dom)
    out["nz_all"].append((tot_c+off)/dom); out["nz_china"].append(tot_c/dom)
    for t,nm in enumerate(["1","2","10"]):
        out[f"nz_fu{nm}"].append((fu[t]+off)/dom); out[f"nz_fu{nm}_china"].append(fu[t]/dom)
for k in out: out[k].sort()
for k in ["all_china","all_in","fu1_china","fu2_china","fu10_china","fu1_all","fu2_all","fu10_all","dom"]:
    log.append(f"2027Q1 {k}: P10 {q(out[k],.1)/1e6:.2f} / P50 {q(out[k],.5)/1e6:.2f} / P90 {q(out[k],.9)/1e6:.2f} M H100e")
for k in ["sh1","sh2","sh10"]:
    log.append(f"in-China frontier-usable share {k}: P10 {q(out[k],.1):.2f} / P50 {q(out[k],.5):.2f} / P90 {q(out[k],.9):.2f}")
for k in ["nz_all","nz_china","nz_fu1","nz_fu2","nz_fu10","nz_fu1_china","nz_fu2_china","nz_fu10_china"]:
    log.append(f"N_Z0_quarters {k}: P10 {q(out[k],.1):.1f} / P50 {q(out[k],.5):.1f} / P90 {q(out[k],.9):.1f}")
json.dump({k:[q(out[k],.1),q(out[k],.5),q(out[k],.9)] for k in out if out[k]}, open("work/stock_mc.json","w"))
open("work/stock_derivations.txt","w").write("\n".join(log)+"\n")
print("\n".join(log))

# ---- corner envelope (all inputs at their low or high together): correlated-error bound ----
def corner(which):
    i = {"low":(6,9,0),"central":(7,10,1),"high":(8,11,2)}[which]
    tot_c=0; fu=[0,0,0]
    for r in V:
        if r[15] not in ("stock","proj"): continue
        x=r[i[0]]*r[i[1]]; tot_c+=x
        for t in range(3): fu[t]+=x*S[cls(r)][t][i[2]]
    dom={"low":0.30e6,"central":0.36e6,"high":0.50e6}[which]
    oth={"low":0.0315e6,"central":0.099e6,"high":0.261e6}[which]
    loss={"low":0.003,"central":0.001,"high":0.0005}[which]  # one quarter; more loss on the low side
    tot_c*=(1-loss); fu=[f*(1-loss) for f in fu]
    newq=dom+oth; tot_c+=newq; fu=[fu[t]+newq*S["huawei"][t][i[2]] for t in range(3)]
    off={"low":1.0e6,"central":1.64e6,"high":2.34e6}[which]
    return dict(all_china=tot_c, all_in=tot_c+off, fu1=fu[0]+off, fu2=fu[1]+off, fu10=fu[2]+off, fu1c=fu[0], fu2c=fu[1], fu10c=fu[2], sh1=fu[0]/tot_c, sh2=fu[1]/tot_c, sh10=fu[2]/tot_c, dom=dom)
C={w:corner(w) for w in ("low","central","high")}
lines=["CORNER ENVELOPE (2027Q1; low = every input low, high = every input high):"]
for k in ["all_china","all_in","fu1c","fu2c","fu10c","fu1","fu2","fu10"]:
    lines.append(f"  {k}: {C['low'][k]/1e6:.2f} / {C['central'][k]/1e6:.2f} / {C['high'][k]/1e6:.2f} M H100e")
for k in ["sh1","sh2","sh10"]:
    lines.append(f"  {k}: {C['low'][k]:.2f} / {C['central'][k]:.2f} / {C['high'][k]:.2f}")
# N_Z0 corners: stock low over denominator high and vice versa (widest)
for k in ["all_in","all_china","fu1","fu2","fu10","fu1c","fu2c","fu10c"]:
    lo=C['low'][k]/0.50e6; ce=C['central'][k]/0.36e6; hi=C['high'][k]/0.30e6
    lines.append(f"  N_Z0 {k}: {lo:.1f} / {ce:.1f} / {hi:.1f} quarters (low stock / high output .. high stock / low output)")
open("work/stock_derivations.txt","a").write("\n".join(lines)+"\n")
json.dump(C, open("work/stock_corners.json","w"))
print("\n".join(lines))

# ---- age-mix fit: g such that quarterly geometric weights (1+g)^-age reproduce the central vintage shares at end-2026 ----
import math
shares={}
for r in V:
    if r[15] in ("stock","proj"):
        y=int(r[1][:4]); shares[y]=shares.get(y,0)+r[7]*r[10]
tt=sum(shares.values()); obs={y:v/tt for y,v in shares.items()}
def pred(g):
    w={}
    for a in range(0,40):  # age in quarters at end-2026; calendar year of cohort
        y=2026-(a//4); y=max(y,2019); w[y]=w.get(y,0)+(1+g)**(-a)
    s=sum(w.values()); return {y:v/s for y,v in w.items()}
best=None
for gi in range(1,60):
    g=gi/100; p=pred(g); err=sum((math.log(max(p.get(y,1e-9),1e-9))-math.log(obs[y]))**2*obs[y] for y in obs)
    if best is None or err<best[1]: best=(g,err)
lo=[g/100 for g in range(1,60) if (lambda p:abs(p[2026]-obs[2026]))(pred(g/100))<0.06]
msg=f"AGE FIT: observed vintage shares {dict((y,round(v,3)) for y,v in sorted(obs.items()))}; weighted log-LS best g = {best[0]:.2f}/quarter; g values matching the 2026 share within +/-6 pts: {min(lo):.2f}-{max(lo):.2f}"
open("work/stock_derivations.txt","a").write(msg+"\n"); print(msg)
