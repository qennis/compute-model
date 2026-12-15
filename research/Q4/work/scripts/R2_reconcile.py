#!/usr/bin/env python3
"""R2 reconciliation + draft_stock_split.csv. All parameters are explicit; evidence ids in comments.
Basis: compute (FP16 EFLOPS ~= 1,000 x H100e, +-3% for 910C/H20/A100), in-China stock mid-2026."""
import csv, itertools, os
base=os.path.expanduser('~/mnt/MATCH/research/Q4/work')
out=[]
def P(*a): 
    s=' '.join(str(x) for x in a); print(s); out.append(s)

# ---- 1. denominators (R1 owns the total; three routes shown) ----
miit_2026=2185; miit_2025e=1590; caict_2025m=788
P('DENOM: MIIT 2,185 EFLOPS FP16 (mid-2026, B7) ~ 2.19M H100e; MIIT 1,590 (end-2025, R2-031 src MIIT 2026-01-21); CAICT 788 (2025-06, R2-032)')
P('DENOM: ChinaTalk Apr 2026 in-China 1.8M H100e (1.2-3.0M) (B9b); Epoch cumulative to Q4 2025 = Nvidia 401,698 + Huawei 707,968 + Cambricon 34,925 + AMD 10,523 + smuggled 662,048 =', 401698+707968+34925+10523+662048, 'H100e (R1-027..030)')
P('DENOM: ChinaTalk demand-side minimum 558k, headline 2.8M at 20% utilisation (R2-040)')
# ---- 2. >=10k cluster anchors in FP16 EFLOPS ----
ep={'VNET Ulanqab 910C':161296*0.78e-3,'Huawei Horinger 910C':118000*0.78e-3,'Huawei Wuhu 910C':100700*0.78e-3,'Alibaba Zhangbei H20':213211*0.148e-3}
for k,v in ep.items(): P('SITE',k,round(v,1),'EFLOPS')
epoch4=sum(ep.values()); P('Epoch 4 China sites FP16 EFLOPS =',round(epoch4,1),'=',round(100*epoch4/miit_2026,1),'% of 2,185 ;',round(100*epoch4/miit_2025e,1),'% of 1,590')
named={'CM Hohhot 20k (R2-017)':6.7,'Baidu P800 32k x0.345 (R2-012)':32000*0.345e-3,'CT Shaoguan 11,520 910C (R2-044)':9.0,'CT other 3 wanka ~10k x0.5PF (R2-043 est)':15.0,'CM Harbin ~ Hohhot-size (R2-015 est)':6.7,'ByteDance 12,288 A100 x0.312 (R2-010)':12288*0.312e-3}
for k,v in named.items(): P('NAMED',k,round(v,1))
named_sum=sum(named.values()); P('Named wanka-class outside Epoch sites =',round(named_sum,1),'EFLOPS; plus Epoch 4 =',round(named_sum+epoch4,1),'=',round(100*(named_sum+epoch4)/miit_2026,1),'% of 2,185')
# 42 clusters (R2-031): floor on unnamed
n_named=4+6  # Epoch 4 sites + 6 named above (approx, some overlap)
for pf in (0.15,0.3,0.78):
    unnamed=(42-n_named)*10000*pf*1e-3
    P('  unnamed 32 clusters at 10k cards x',pf,'PF =',round(unnamed,1),'EFLOPS; wanka total',round(named_sum+epoch4+unnamed,0),'=',round(100*(named_sum+epoch4+unnamed)/miit_2026,1),'% of 2,185;',round(100*(named_sum+epoch4+unnamed)/miit_2025e,1),'% of 1,590')
P('FLOOR wanka (42 x 10k x 0.3 PF) =',42*10000*0.3e-3,'EFLOPS =',round(100*42*10000*0.3e-3/miit_2025e,1),'% of 1,590 (end-2025 count vs end-2025 total)')
# ---- 3. telecom share ----
cm=112.7; ct=118.8
for cu in (50,100):
    P('TELECOM CM+CT+CU(',cu,')=',cm+ct+cu,'EFLOPS =',round(100*(cm+ct+cu)/miit_2026,1),'% of 2,185')
P('TELECOM CM+CT only =',round(100*(cm+ct)/miit_2026,1),'%  ; H1 2025: >100 of 788 =',round(100*100/caict_2025m,1),'% (lower bound)')
# ---- 4. CAICT card-hour reconstruction ----
P('CAICT 3.8bn card-hours/8760 h =',round(3.8e9/8760),'card-equivalents (2025); H1 2024 1.7bn/4392 h =',round(1.7e9/4392))
P('  as share of 2.2M H100e stock (if card~H100e): ',round(100*3.8e9/8760/2.19e6,1),'% ; of 3-5M cards:',round(100*3.8e9/8760/5e6,1),'-',round(100*3.8e9/8760/3e6,1),'%')
# ---- 5. tender sample ----
aw=108.0e6
for ps in (0.85e6,1.5e6,2.33e6): P('TENDER sample RMB 108.0M at',ps/1e6,'M per 8-card server =',round(aw/ps*8),'accelerators')
# ---- 6. split parameters ----
owners=['hyperscaler_cloud(incl labs)','telecom','gov_soe_other']
own_share={'hyperscaler_cloud(incl labs)':(55,65,75),'telecom':(10,14,16),'gov_soe_other':(None,None,None)}
# residual for gov: 100 - hyper - telecom (low-frontier corner: hyper low, telecom high -> gov high)
gov=(100-75-10, 100-65-14, 100-55-16)   # low,central,high  = (15,21,29)
own_share['gov_soe_other']=gov
# share of owner's compute in clusters >= T : (low, central, high)
ge={ 'hyperscaler_cloud(incl labs)':{'1k':(75,88,95),'2k':(65,78,90),'10k':(20,28,40)},
     'telecom':{'1k':(55,70,85),'2k':(40,55,75),'10k':(12,20,35)},
     'gov_soe_other':{'1k':(30,50,70),'2k':(15,30,50),'10k':(0,5,12)}}
# fraction of compute in qualifying clusters that is used (or rentable) by frontier-class developers
u={'hyperscaler_cloud(incl labs)':(1,1,1),'telecom':(0.2,0.5,0.8),'gov_soe_other':(0,0.1,0.3)}
def share(o,i): return own_share[o][i]/100
def corner(T,i):
    return sum(share(o,i)*ge[o][T][i]/100*u[o][i] for o in owners)
# NB corner low uses all-low (envelope), high all-high
res={}
for T in ('1k','2k','10k'):
    res[T]=tuple(corner(T,i) for i in range(3))
    P('FRONTIER-USABLE T>=',T,'in-China: low %.3f central %.3f high %.3f'%res[T])
owner_only=tuple(sum(share(o,i)*u[o][i] for o in owners) for i in range(3)); owner_strict=tuple(share('hyperscaler_cloud(incl labs)',i) for i in range(3))
P('OWNER-ONLY (no size cut): strict hyper/cloud/lab = %.3f/%.3f/%.3f ; with telecom & gov user fractions = %.3f/%.3f/%.3f'%(owner_strict+owner_only))
# size-only (all owners)
for T in ('1k','2k','10k'):
    v=tuple(sum(share(o,i)*ge[o][T][i]/100 for o in owners) for i in range(3)); P("SIZE-ONLY share of stock in clusters >=",T,": %.3f/%.3f/%.3f"%tuple(min(1.0,x) for x in v))
# offshore
off=1.03; inn=1.8
for T in ('1k','2k','10k'):
    c=res[T][1]; allin=(c*inn+off*1.0)/(inn+off); P('COMBINED incl offshore (1.03M H100e rented/leased, treated frontier-usable at all T) T>=',T,'central %.3f ; in-China-only %.3f ; offshore share of total %.3f'%(allin,c,off/(inn+off)))
# ---- write draft csv ----
bins={'hyperscaler_cloud(incl labs)':{'>=10k':28,'2k-10k':50,'1k-2k':10,'<1k':12},'telecom':{'>=10k':20,'2k-10k':35,'1k-2k':15,'<1k':30},'gov_soe_other':{'>=10k':5,'2k-10k':25,'1k-2k':20,'<1k':50}}
cands={'hyperscaler_cloud(incl labs)':'R2-004,R2-005,R2-006,R2-007,R2-010,R2-012,R2-020,R2-022,R2-037,R2-038,R2-045','telecom':'R2-015,R2-017,R2-043,R2-044,R2-046,R2-018,R2-019','gov_soe_other':'R2-030,R2-034,R2-035,R2-036,R2-041,R2-016'}
notes={'hyperscaler_cloud(incl labs)':'Internet industry bought >65% (2024) / ~69% (H1 2025) of accelerated servers by value (IDC). Includes Huawei Cloud, VNET/ByteDance, Alibaba, Tencent, Baidu and the labs, which mostly rent (R2-045).',
 'telecom':'CM 112.7 + CT 118.8 EFLOPS (+Unicom 50-100 est) = 10-16% of MIIT 2,185. Few wanka flagships (CT 4, CM Hohhot/Harbin) + many city/edge nodes. u = share used or rentable by frontier-class developers: assumption.',
 'gov_soe_other':'Residual after hyperscaler and telecom. Tender sample (n=29 awards) is all <1k per buyer; 1k-card local centres <30% utilised (R2-041). u = 0-0.3: assumption (some tuned clusters reach 80-90% use).'}
rows=[]
for o in owners:
    for cl in ('>=10k','2k-10k','1k-2k','<1k'):
        b=bins[o][cl]/100
        lo,ce,hi=[own_share[o][i]*b for i in range(3)]
        t10=u[o][1] if cl=='>=10k' else 0
        t2=u[o][1] if cl in('>=10k','2k-10k') else 0
        t1=u[o][1] if cl!='<1k' else 0
        rows.append([o,cl.replace('2k-10k','2k-10k'),'in_china',round(lo,2),round(ce,2),round(hi,2),'EFLOPS_FP16~H100e(compute share, % of in-China stock)',t1,t2,t10,cands[o],notes[o]])
# labs own fleet memo row
rows.append(['frontier_lab (own fleet, memo; included in hyperscaler row)','unknown','in_china',0.5,1.2,2.0,'H100e (% of in-China stock)',1,1,1,'R2-023,R2-001,R2-002','DeepSeek/High-Flyer ~50k Hopper (10k H800+10k H100+H20) = ~25k H100e (SemiAnalysis); Moonshot rents 20k via Alibaba (Q6R1-017); MiniMax/Z.ai rent (R2-027, R2-045). Memo only.'])
rows.append(['hyperscaler_cloud(incl labs)','>=10k','offshore',100,100,100,'H100e (% of offshore stock; offshore ~1.03M H100e per ChinaTalk/B9b = ~36% of 2.83M incl offshore)',1,1,1,'R2-008,R2-009,Q6R1-002,Q6R1-009,Q6R1-010','Campus-scale single-site rentals (Bridge MY06 ~221k H100e, Oracle Batam ~84k H100e, DayOne ~1.06M H100e users not attributed in Epoch). Frontier-usable but MOST REVOCABLE (Q6). Growth/rules: Q6.'])
for T,lab in (('1k','T1k'),('2k','T2k'),('10k','T10k')):
    pass
rows.append(['ALL (summary: frontier-usable share of in-China stock)','all','in_china',round(100*res['1k'][0],1),round(100*res['1k'][1],1),round(100*res['1k'][2],1),'compute share, T>=1k (corner envelope)',round(res['1k'][1],3),'','','','Owner AND size AND user rule; low/high = all-parameters-low/high envelope (not a CI)'])
rows.append(['ALL (summary)','all','in_china',round(100*res['2k'][0],1),round(100*res['2k'][1],1),round(100*res['2k'][2],1),'compute share, T>=2k',' ',round(res['2k'][1],3),'','','Same'])
rows.append(['ALL (summary)','all','in_china',round(100*res['10k'][0],1),round(100*res['10k'][1],1),round(100*res['10k'][2],1),'compute share, T>=10k',' ','',round(res['10k'][1],3),'','Same; cross-check: 42 wanka clusters (R2-031), Epoch 4 sites = 15% of MIIT EFLOPS'])
rows.append(['ALL (summary, owner-only no size cut)','all','in_china',round(100*owner_strict[0],1),round(100*owner_strict[1],1),round(100*owner_strict[2],1),'strict hyperscaler/cloud/lab owner share','','','','R2-020,R2-022','With telecom/gov user fractions: %.0f/%.0f/%.0f %%'%tuple(100*x for x in owner_only)])
with open(base+'/r2/draft_stock_split.csv','w',newline='',encoding='utf-8') as f:
    w=csv.writer(f); w.writerow(['owner_type','cluster_class','location','share_low','share_central','share_high','basis','frontier_usable_T1k','frontier_usable_T2k','frontier_usable_T10k','cand_ids','notes'])
    w.writerows(rows)
open(base+'/r2/reconcile_output.txt','w').write('\n'.join(out)+'\n')
