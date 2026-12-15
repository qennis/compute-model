"""Q5 verifier: censoring-aware time-to-fold (Kaplan-Meier, Greenwood CI) by episode group.
Input  work/r1_episodes.csv (R1, verified).  Output ../timing_survival.csv, ../timing_survival_summary.csv, ../timing_survival.png
Event = fold or partial fold (primary) ; strict variant: partial folds censored at their fold date.
Censored = 'no fold' (pressure ended / measure superseded) or 'censored' (open at 2026-10-15) at days_observed."""
import csv, math, os, random
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
W=os.path.dirname(os.path.abspath(__file__))+'/..'
E={r['episode_id']:r for r in csv.DictReader(open(W+'/r1_episodes.csv'))}
kmin=lambda r: r['notes'].startswith('[KM in')
US=[k for k,r in E.items() if kmin(r) and r['actor'].startswith('US')]
ALLY=['E26','E27','E28','E29']
RET=[k for k in US if E[k]['trigger_type'] in ('retaliation','negotiation') and E[k]['pressure'] in ('heavy','moderate')]
CHIP=['E03','E04','E06','E07','E08','E09','E11','E12','E18','E23','E25']
STAT=[k for k in US if E[k]['statute_like']=='y']
DEDUP=lambda ks:[k for k in ks if k not in ('E13','E23','E31')]
G={'US_all':US,'US_retaliation_or_deal':RET,'US_retaliation_dedup':DEDUP(RET),'US_chip_SME':[k for k in CHIP if k in US],
   'statute_like':STAT,'allies':ALLY,'all_incl_allies':US+ALLY}
def tev(r,strict=False):
    o=r['outcome']
    if o=='fold' or (o=='partial fold' and not strict): return int(float(r['days_to_fold'])),1
    if o=='partial fold': return int(float(r['days_to_fold'])),0
    return int(float(r['days_observed'])),0
def km(d):
    d=sorted(d); at=len(d); S=1; g=0; out=[]
    for t in sorted({t for t,_ in d}):
        f=sum(1 for x,e in d if x==t and e); c=sum(1 for x,e in d if x==t and not e)
        if f:
            S*=1-f/at; g+= f/(at*(at-f)) if at>f else float('inf')
        se=S*math.sqrt(g) if math.isfinite(g) else float('nan')
        out.append((t,at,f,c,S,max(0,S-1.96*se) if se==se else float('nan'),min(1,S+1.96*se) if se==se else float('nan')))
        at-=f+c
    return out
def Sat(tab,T):
    s=1
    for t,*_ ,S,lo,hi in [(r[0],r[1],r[2],r[3],r[4],r[5],r[6]) for r in tab]:
        if t<=T: s=S
    return s
def q(tab,p):
    for r in tab:
        if r[4]<=1-p+1e-12: return r[0]
    return None
rows=[];summ=[]
for strict in (False,True):
    for name,ks in G.items():
        d=[tev(E[k],strict) for k in ks]; tab=km(d)
        tag=name+('_strict' if strict else '')
        for r in tab: rows.append(dict(group=tag,t_days=r[0],n_at_risk=r[1],n_folds=r[2],n_censored=r[3],S=round(r[4],4),ci_lo=round(r[5],4) if r[5]==r[5] else '',ci_hi=round(r[6],4) if r[6]==r[6] else ''))
        ev=[t for t,e in d if e]; plateau=1-tab[-1][4]
        ft=sorted(ev)
        summ.append(dict(group=tag,episodes=len(d),folds=len(ev),censored=len(d)-len(ev),
            km_q25_days=q(tab,.25),km_median_days=q(tab,.5),km_q75_days=q(tab,.75),
            S_91d=round(Sat(tab,91),3),S_182d=round(Sat(tab,182),3),S_365d=round(Sat(tab,365),3),
            ever_fold_km=round(plateau,3),longest_censored_days=max([t for t,e in d if not e],default=''),
            fold_times_among_folders_days=';'.join(map(str,ft)),
            folder_median_q=round(sorted(ft)[len(ft)//2]/91.3,2) if ft else '',
            episodes_ids=';'.join(ks)))
with open(W+'/../timing_survival.csv','w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
with open(W+'/../timing_survival_summary.csv','w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(summ[0])); w.writeheader(); w.writerows(summ)
for s in summ: print({k:v for k,v in s.items() if k not in ('episodes_ids',)})
# bootstrap of ever-fold and median, retaliation group
rnd=random.Random(5)
for name in ('US_retaliation_or_deal','US_all','statute_like'):
    d=[tev(E[k]) for k in G[name]]; ev=[];md=[]
    for _ in range(4000):
        b=[rnd.choice(d) for _ in d]; tab=km(b); ev.append(1-tab[-1][4]); m=q(tab,.5); md.append(m if m is not None else 9999)
    ev.sort(); md.sort()
    print(name,'ever-fold 90% boot',round(ev[200],2),round(ev[3800],2),'median 90% boot',md[200],md[3800])
fig,ax=plt.subplots(figsize=(8,5))
sty={'US_all':('#4269d0','-'),'US_retaliation_or_deal':('#d6604d','-'),'US_chip_SME':('#2a9d8f','--'),'statute_like':('#7b3294','-.'),'allies':('#888888',':')}
for name,(col,ls) in sty.items():
    tab=km([tev(E[k]) for k in G[name]]); xs=[0];ys=[1]
    for r in tab: xs+= [r[0],r[0]]; ys+=[ys[-1],r[4]]
    xs.append(450); ys.append(ys[-1])
    ax.plot(xs,ys,color=col,ls=ls,lw=2,label=f"{name} (n={len(G[name])})")
    for r in tab:
        if r[3]: ax.plot([r[0]],[r[4]],'|',color=col,ms=10)
ax.axvspan(23,183,color='#eee',zorder=0); ax.text(25,0.03,'current fold.q range 0.25-2 q',fontsize=8,color='#555')
ax.set_xlabel('days from trigger'); ax.set_ylabel('share not yet folded, S(t)'); ax.set_ylim(0,1.02); ax.set_xlim(0,450)
ax.set_title('Time to fold, Kaplan-Meier with censoring (| = censored)'); ax.legend(fontsize=8,loc='upper right'); ax.grid(alpha=.3)
fig.tight_layout(); fig.savefig(W+'/../timing_survival.png',dpi=150)
