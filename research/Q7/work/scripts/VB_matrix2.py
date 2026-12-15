import csv
exec(open('VB_matrix.py').read().split("for tool,vendor,ctry,cur,jp,kr in TOOLS:")[0])  # reuse FAC, TRIG, BILLS, FLOOR, NONFLOOR, TOOLS
OUT='../teamB/reach_matrix.csv'
rows=[]
SERV_BILL={'S4281':'Servicing at covered facilities: licence + policy of denial for any applicable item (3(c)(3)(B), after ally trigger for allied-jurisdiction items); US persons/US items unconditional (3(c)(1)(B)).',
 'SA6691':'Servicing at covered facilities: licence + presumption of denial ((c)(2)(A)(ii)(II)) after per-ally certification; US layer unconditional.',
 'HouseSub':'Servicing at key facilities: licence required, NO stated denial policy (3(f)(3)(B)), triggered unless all allies certified aligned; countrywide servicing licence only (6(6)).',
 'HR8170':'Servicing at covered facilities: licence + policy of denial (3(c)(3)(B)) unless all allies certified aligned.'}
SVC={ # servicer facts per vendor key -> (current_US servicing text, claims)
 'US':('US-person service needs a licence at CoC-HQ advanced-node facilities and for 3B001.c/d tools anywhere in China (744.6(c)(2)); Lam/KLA/AMAT 10-Ks say parts and services to listed/advanced-DRAM Chinese customers are restricted.','Q7-B-061; Q7-B-113; Q7-B-114; Q7-B-115'),
 'TEL':('Serviced by Tokyo Electron (Shanghai) Ltd. (sales and maintenance, US$6m capital): non-US persons, outside 744.6.','Q7-B-129'),
 'KR':('Hanmi: no China entity; overseas subsidiaries Taiwan/Vietnam/Singapore + 16 partner companies/agents; dispatched-engineer model (withdrew engineers from SK hynix Apr 2025). Non-US persons, outside 744.6. Hanwha/SEMES China service not found.','Q7-B-091; Q7-B-110; Q7-B-127'),
 'DISCO':('DISCO HI-TEC CHINA (since 1996, sales + maintenance, 16 offices incl. Hefei/Wuhan, FY3/26 sales JPY126bn): non-US persons, outside 744.6.','Q7-B-062; Q7-B-121; Q7-B-143'),
 'ASMPT':('8 PRC subsidiaries incl. Shanghai trading/technical-service entities and Shanghai/Shenzhen/Huizhou manufacturing: non-US persons, outside 744.6.','Q7-B-111'),
 'KS':('K&S Suzhou owned manufacturing/technology/shared-support centre; US company: US-person rules apply to its US staff; China-HQ customers 56% of revenue.','Q7-B-122; Q7-B-130; Q7-B-088'),
 'EU':('SUSS MicroTec Company Ltd. Shanghai; EVG private (no data); Besi China sites Suzhou/Chengdu/Leshan/Shenzhen/Shanghai: non-US persons, outside 744.6.','Q7-B-116; Q7-B-123'),
 'IL':('Nova US subsidiary barred from servicing Entity-Listed customers without licence; Israeli entities not stated.','Q7-B-067'),
 'ACM':('ACM Shanghai (Entity-Listed) does most support and services in mainland China; its own US-origin parts imports need licences (presumption of denial); US persons need a licence to service its tools at CoC-HQ advanced-node facilities.','Q7-B-118; Q7-B-119; Q7-B-061'),
 'NA':('Not researched.','')}
def skey(v,c):
    if 'ACM' in v: return 'ACM'
    if c.startswith('US') and 'Kulicke' not in v: return 'US'
    if 'Kulicke' in v: return 'KS'
    if 'Tokyo Electron' in v and c.startswith('JP'): return 'TEL'
    if c=='KR': return 'KR'
    if 'DISCO' in v: return 'DISCO'
    if 'ASMPT' in v: return 'ASMPT'
    if any(x in v for x in ('EV Group','SUSS','Besi')): return 'EU'
    if 'Camtek' in v: return 'IL'
    return 'NA'
# extend tools: split ACM out
T2=[]
for t in TOOLS:
    if t[0]=='Cu ECP (TSV fill)':
        T2.append(('Cu ECP (TSV fill)','Lam Research; Applied Materials','US',('yes','US-origin: any EAR item at Entity-Listed sites and advanced-node facilities (744.23(a)(2)(i), knowledge)','C','Q7-B-038; Q7-B-045'),None,None))
        T2.append(('Cu ECP (TSV fill) / wafer clean','ACM Research (Shanghai) (Entity-Listed; US parent)','CN-made',('ambiguous','China-made tools are foreign-produced: subject to the EAR only via de minimis (Supp. 2: only CCL-licensable US content counts) or FDP; ACM Shanghai listing restricts its US inputs, not its outputs','C','Q7-B-105; Q7-B-118; Q7-B-142; Q7-B-144'),None,None))
    else: T2.append(t)
KRLAB=('no','Korea Notice 2026-101 (in force 1 Sep 2026) adds 3B501.a-n (epitaxy a.1, litho, etch, deposition); no bonder, thinning, CMP or TSV item in the official summary or BKL list; the yestrade HS map putting die-bonder HS 8486402080 under 3B501.a.1 (epitaxy) is a may-contain concordance','C','Q7-B-098; Q7-B-099; Q7-B-100; Q7-B-104; Q7-B-109')
NLLAB=('no','EU Annex I (Reg. 2025/2003): 3B001.c/d "Not used"; 3B501 = epitaxy, litho, dry etch (pulsed-RF + 20-zone chuck), EUV masks/pellicles, deposition; no bonding, thinning, TSV, CMP or back-end metrology entry; NL national list adds none','C','Q7-B-057; Q7-B-101; Q7-B-102; Q7-B-103')
for tool,vendor,ctry,cur,jp,kr in T2:
    sk=skey(vendor,ctry); svc,svcl=SVC[sk]
    for b in BILLS:
        if tool in FLOOR: fl=FLOOR[tool][b]
        elif tool.startswith('Cu ECP'): fl=FLOOR['Cu ECP (TSV fill)'][b]
        else: fl=NONFLOOR[b]
        sec,cl=FAC[b]
        lab='yes'; extra=''
        if sk=='ACM':
            if b=='HouseSub': extra=' China-made ACM tools are expressly reached as items "exported or re-exported from ... countries of concern" (3(f)(3)(A),(C)).'
            else: lab='ambiguous'; extra=' China-made ACM tools are NOT items "from the allied supplier country": reached only via the unconditional US layer if BIS makes them EAR-subject (VB-103). ACM Shanghai facilities are themselves covered facilities (CoC-HQ SME maker).'
        if sk=='ASMPT': extra=' Some ASMPT tools are made in China (Shanghai/Shenzhen/Huizhou): for those, the ACM logic applies (HouseSub yes; other texts via US layer only).'
        mech=('Facility layer: HBM back-end lines of CXMT (5949 affiliate; named in SA6691) and China-HQ HBM stacking lines (772.1 stack-footprint density; stacking = production) are covered/key facilities; all applicable items barred, servicing licensed, NO sufficiency test.%s Countrywide (SME) layer for other Chinese sites: %s -> %s.'%(extra,fl[1],fl[0]))
        cond=('Unconditional US layer; ' if (ctry.startswith('US') and sk!='ACM') else '')+TRIG[b]
        rows.append((tool,vendor,ctry,b,lab,mech,sec,cond,SERV_BILL[b],'C',cl+'; '+fl[2]+('; '+svcl if svcl else '')))
    rows.append((tool,vendor,ctry,'current_US',cur[0],cur[1],'15 CFR (see claims)','In force 2026-10-13 (no SME/HBM rule since Dec 2024); affiliates rule stayed to 9 Nov 2026; CXMT, Tongfu, JCET not Entity-Listed',svc,cur[2],cur[3]+('; '+svcl if svcl else '')))
    j=jp if jp else ('no','not a Japanese-list item (no thinning/bonder/CMP/plating/temp-bond/metrology back-end entry); catch-all only','C','Q7-B-055')
    if tool.startswith('TSV etch') and not jp and 'Tokyo Electron' in vendor: j=('yes','貨物等省令 6(1)(17) ア(三) TSV etch (same parameters as 3B001.c.4) if exported from Japan','A','Q7-B-054')
    rows.append((tool,vendor,ctry,'current_JP',j[0],j[1],'貨物等省令 6(1)(17)','Applies to exports from Japan only','n/a (no Japanese servicing rule found)',j[2],j[3]))
    rows.append((tool,vendor,ctry,'current_KR',KRLAB[0],KRLAB[1],'전략물자수출입고시 별표2 3B501 (annex text unopened)','Applies to exports from Korea only','n/a',KRLAB[2],KRLAB[3]))
    rows.append((tool,vendor,ctry,'current_NL',NLLAB[0],NLLAB[1],'Reg. (EU) 2021/821 Annex I (as replaced by 2025/2003); Stcrt 2025-1894','Applies to exports from the EU/NL only','n/a',NLLAB[2],NLLAB[3]))
with open(OUT,'w',newline='',encoding='utf-8') as f:
    w=csv.writer(f); w.writerow(['tool_type','vendor','vendor_country','bill_text','controlled','mechanism','section','condition','servicing','grade','claim_ids'])
    for r in rows: w.writerow(r)
print(len(rows))
from collections import Counter; print(Counter((r[3],r[4]) for r in rows))
