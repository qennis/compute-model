import csv
OUT='../teamB/reach_matrix_r1.csv'
rows=[]
def add(*r): rows.append(r)
FAC={'S4281':('3(g)(9)(A)-(B); 3(c)(1)(B); 3(c)(2)-(3)','Q7-B-017; Q7-B-022; Q7-B-023; Q7-B-092; Q7-B-093'),
     'SA6691':('6040(i)(8); 6040(c)(1)(B); 6040(b)(3); 6040(c)(2)(A)','Q7-B-018; Q7-B-022; Q7-B-024; Q7-B-092; Q7-B-093'),
     'HouseSub':('6(8)(A); 3(f)(1)(B); 3(f)(2)-(3); Amdt 1','Q7-B-019; Q7-B-022; Q7-B-025; Q7-B-092; Q7-B-093; Q7-B-095'),
     'HR8170':('3(i)(8)(A)-(B); 3(c)(1)(B); 3(c)(2)-(3)','Q7-B-020; Q7-B-022; Q7-B-026; Q7-B-092; Q7-B-093; Q7-B-094')}
TRIG={'S4281':'US-origin: unconditional, regs due 150 days. Allied-origin: after the agencies certify for that ally either (A) the ally itself controls applicable items to covered facilities, or (B) non-adoption + exhausted diplomacy + failure + national-security harm (150 days, one 90-day waiver); under (A) control is by the ally\'s own law.',
      'SA6691':'US-origin: unconditional (150 days). Allied-origin: per-ally certification (b)(3) either aligned or (B) three findings; US regs due on the certification date, optional 30-day deferral, 90-day waiver.',
      'HouseSub':'US-origin: unconditional (240 days). Allied-origin: either all allies certified aligned (then the ally controls applicable items to key facilities, presumption of denial) or the US extends controls to items from listed allies AND from countries of concern (240 days + 60-day waiver; 5-year sunset).',
      'HR8170':'US-origin: unconditional (150 days). Allied-origin: either all allies certified aligned or the US extends to listed allies (150 + 90 days; 5-year sunset). Superseded in committee by HouseSub.'}
BILLS=['S4281','SA6691','HouseSub','HR8170']
# floor status per tool for countrywide layer
FLOOR={
 'TSV etch':{'S4281':('yes','named in floor 3(g)(10)(B)(ii), no exception','Q7-B-001'),'SA6691':('yes','named 6040(i)(9)(B)(i) and 3B001.c.4','Q7-B-004'),'HouseSub':('ambiguous','floor only via 3B001.c.4 parameters (>7 um/min, WIW<=2%, AR>=10:1)','Q7-B-006'),'HR8170':('yes','named 3(i)(9)(B)(ii) regardless of performance','Q7-B-005')},
 'TSV reveal etch':{'S4281':('ambiguous','not named; 3B001.c.3 not in S4281 floor unless (B)(i) licence-today clause read to include 3B001.c items (c.3 needs a D:5 licence today -> likely yes)','Q7-B-001; Q7-B-036'),'SA6691':('yes','3B001.c.3 in floor 6040(i)(9)(B)(ii)','Q7-B-004; Q7-B-036'),'HouseSub':('yes','3B001.c.3 in floor 6(9)(B)(ii) without exception, when parameters met','Q7-B-006; Q7-B-036'),'HR8170':('yes','3B001 presumptively in floor (iii); also licence-today clause (i)','Q7-B-005; Q7-B-036')},
 'TSV liner/barrier/seed deposition':{'S4281':('yes','"through silicon via deposition ... tools" named','Q7-B-002'),'SA6691':('yes','named','Q7-B-004'),'HouseSub':('ambiguous','not named; no 3B001.d entry is TSV-specific','Q7-B-006; Q7-B-038'),'HR8170':('yes','named','Q7-B-005')},
 'Cu ECP (TSV fill)':{b:('ambiguous','is plating "TSV deposition"? EAR usage (3B001.d.1) treats plating as deposition','Q7-B-003') for b in BILLS},
}
NONFLOOR={'S4281':('ambiguous','sufficiency test 3(g)(10)(A): 75% of CoC demand AND customer-indifference vs global leader, determined as of enactment','Q7-B-007; Q7-B-008; Q7-B-009; Q7-B-013; Q7-B-097'),
          'SA6691':('ambiguous','sufficiency test 6040(i)(9)(A): 75% + customer-indifference; no generic 3B993 in floor','Q7-B-010; Q7-B-016'),
          'HouseSub':('ambiguous','sufficiency test 6(9)(A): undefined "high volume", comparator US+allied (Amdt 1), no enactment anchor','Q7-B-011; Q7-B-014; Q7-B-097'),
          'HR8170':('ambiguous','sufficiency test 3(i)(9)(A): undefined "high volume", global leader, as of enactment','Q7-B-012; Q7-B-015; Q7-B-097')}
TOOLS=[ # tool, vendor, country, current_US label/mech/claims, current_JP, current_KR
 ('TSV etch','Lam Research; Applied Materials; SPTS (KLA)','US / UK-site US-owned',('yes','3B001.c.4 licence to D:5 when parameters met; any EAR item to Entity-Listed XMC/SwaySure/SJ Semi and (744.23(a)(2)(i), knowledge) to advanced-node facilities; US-person servicing licence anywhere in China 744.6(c)(2)(iii)','A','Q7-B-035; Q7-B-045; Q7-B-046; Q7-B-061'),None,None),
 ('TSV etch','Tokyo Electron','JP',('no','SME FDP 734.9(k)/(a)(8) licence requirement excluded for exporters located in Supp. 4 countries (Japan) 742.4(a)(4)(ii)(B); 734.4(a)(9) not applicable to 3B001.c','C','Q7-B-053; Q7-B-043'),('yes','貨物等省令 6(1)(17) ア(三): same parameters as 3B001.c.4, licence for all destinations','A','Q7-B-054'),None),
 ('TSV reveal etch','Lam Research; SPTS (KLA)','US / UK-site US-owned',('yes','3B001.c.3 licence to D:5 (four technical conditions incl. TSV reveal EPD)','A','Q7-B-036'),None,None),
 ('TSV liner/barrier/seed deposition','Applied Materials; Lam Research','US',('yes','no TSV-specific ECCN (3B001.d not TSV); reached as any EAR item at Entity-Listed sites and at advanced-node facilities (744.23(a)(2)(i), knowledge)','C','Q7-B-038; Q7-B-045; Q7-B-046'),None,None),
 ('TSV liner/barrier/seed deposition','Tokyo Electron','JP',('ambiguous','not subject to EAR unless de minimis/FDP met; no public US-content data','C','Q7-B-038; Q7-B-082'),('no','no TSV deposition entry (deposition entries are Co, W, Mo, Ru front-end items)','C','Q7-B-055'),None),
 ('Cu ECP (TSV fill)','Lam Research; Applied Materials; ACM Research (US-incorporated, Shanghai-made)','US / CN-made',('ambiguous','US-made: any EAR item at listed/advanced-node sites (yes, C); ACM Shanghai-made tools are foreign-produced and reached only if subject to EAR (de minimis/FDP), not established','C','Q7-B-038; Q7-B-045'),None,None),
 ('CMP (Cu overburden, backside)','Applied Materials; Ebara','US / JP',('ambiguous','no ECCN entry; AMAT (US-origin) reached at listed/advanced-node sites; Ebara only if subject to EAR','C','Q7-B-037; Q7-B-045'),('no','no CMP entry','C','Q7-B-055'),None),
 ('Wafer thinning / back-grind (with carrier)','DISCO; Tokyo Seimitsu (Accretech)','JP',('ambiguous','3B991.b.1.k.1 (AT only): inside FN5 FDP 734.9(e)(3) and zero de minimis 734.4(a)(9) at XMC/SwaySure/JHICC or advanced-node facilities (knowledge) only if a direct product of US 3D991/3E991 technology or containing a US-origin Cat 3/4/5 IC; no public US-content evidence (DISCO, Accretech silent)','C','Q7-B-039; Q7-B-042; Q7-B-043; Q7-B-072; Q7-B-081'),('no','no thinning entry; catch-all only','C','Q7-B-055'),None),
 ('Temporary bond / debond','EV Group (AT); SUSS MicroTec (DE); Tokyo Electron (JP)','AT / DE / JP',('ambiguous','no ECCN entry (possibly 3B991.b.1.k separation); reached only if subject to EAR; SUSS/EVG silent on US content','C','Q7-B-037; Q7-B-073; Q7-B-074'),('no','no temp-bond entry (TEL-made)','C','Q7-B-055'),None),
 ('TC-NCF / TC bonder','Hanmi Semiconductor; Hanwha Semitech; SEMES','KR',('ambiguous','3B991.b.3.a or b.3.b (AT only) or EAR99; zero de minimis 734.4(a)(9)/FN5 FDP only at FN5 entities or advanced-node facilities with a US-origin Cat 3/4/5 IC inside; Korea outside Supp. 4 is irrelevant here (bonders are not 3B001 items); Hanmi FY2025 purchases show no supplier origin','C','Q7-B-040; Q7-B-043; Q7-B-053; Q7-B-069'),None,('no','no bonder entry in the 1 Sep 2026 revision (BKL list; Asiae names exposure/etch/deposition only); press: TC bonders not a China export-ban item','C','Q7-B-059; Q7-B-090; Q7-B-079')),
 ('TC bonder / mass reflow / hybrid (die-to-wafer) bonder','ASMPT','SG (HQ; Cayman-inc.; HKEX)',('ambiguous','as for KR bonders; ASMPT AR2025 has no export-control language; not CoC-HQ under the House texts','C','Q7-B-040; Q7-B-087; Q7-B-089'),None,None),
 ('TC bonder / flip-chip / mass reflow','Kulicke & Soffa','US-incorporated, Singapore HQ',('yes','K&S 10-K: "certain of our advanced packaging products are subject to the U.S. EAR" -> those products need licences to Entity-Listed sites and (knowledge) advanced-node facilities; which products is not stated','C','Q7-B-063; Q7-B-045'),None,None),
 ('Hybrid bonder / TC bonder','Besi','NL',('ambiguous','not shown subject to EAR (AR2025 silent; AMAT 9% stake is ownership not content)','C','Q7-B-076; Q7-B-040'),None,None),
 ('Dicing (blade / laser / stealth)','DISCO; Tokyo Seimitsu (Accretech)','JP',('ambiguous','no ECCN entry; reached only if subject to EAR','C','Q7-B-037'),('no','no dicing entry','C','Q7-B-055'),None),
 ('Molding / underfill (MR-MUF compression)','TOWA; ASMPT (vendor list not researched)','JP / SG',('ambiguous','no ECCN entry','C','Q7-B-037'),('no','no molding entry','C','Q7-B-055'),None),
 ('Back-end metrology / inspection (bump, TSV, stack, AOI, X-ray)','KLA; Onto Innovation','US',('yes','any EAR item at listed/advanced-node sites; 3B993.q only for <=21 nm patterned-wafer tools','C','Q7-B-037; Q7-B-045'),None,None),
 ('Back-end metrology / inspection','Camtek; Nova','IL',('ambiguous','Camtek: hedged risk language only; Nova: US subsidiary licence-restricted for Entity-Listed customers; Israeli-made tools not shown EAR-subject','C','Q7-B-065; Q7-B-067'),None,None),
 ('Stack test / burn-in','Advantest; Teradyne (not researched)','JP / US',('ambiguous','not researched in round 1','C','Q7-B-009'),None,None),
]
for tool,vendor,ctry,cur,jp,kr in TOOLS:
    for b in BILLS:
        fl=FLOOR.get(tool,{}).get(b) if tool in FLOOR else None
        if tool.startswith('TC') or 'bonder' in tool.lower() or tool in ('Wafer thinning / back-grind (with carrier)','Temporary bond / debond','Dicing (blade / laser / stealth)','Molding / underfill (MR-MUF compression)','CMP (Cu overburden, backside)') or tool.startswith('Back-end') or tool.startswith('Stack test'):
            fl=NONFLOOR[b]
        origin_us = ctry.startswith('US')
        sec,cl=FAC[b]
        mech=('Facility layer: HBM back-end lines of CXMT (named via 5949/SA6691) and China-HQ HBM stacking lines (772.1 density by stack footprint; stacking = production) are covered/key facilities; ALL applicable items (any tool with US content or an IC presumptively made with EAR-subject tech) are barred there and servicing licensed, with NO sufficiency test. Countrywide (SME) layer for other Chinese sites: %s -> %s.'%(fl[1],fl[0]))
        cond=('Unconditional US layer; ' if origin_us else '')+TRIG[b]
        lab='yes'
        grade='C'
        add(tool,vendor,ctry,b,lab,mech,sec,cond,grade,cl+'; '+fl[2])
    add(tool,vendor,ctry,'current_US',cur[0],cur[1],'15 CFR (see claims)','In force 2026-10-13; affiliates 50% rule suspended to 9 Nov 2026 (Q7-B-052); CXMT, Tongfu, JCET not Entity-Listed (Q7-B-049/050)',cur[2],cur[3])
    if jp: add(tool,vendor,ctry,'current_JP',jp[0],jp[1],'貨物等省令 6(1)(17)','In force (2023 additions; text as of 2025-11-14)',jp[2],jp[3])
    if kr: add(tool,vendor,ctry,'current_KR',kr[0],kr[1],'MOTIR strategic goods notice (rev. 1 Sep 2026)','Korean notice text not opened',kr[2],kr[3])
# servicing rows
SERV={'S4281':('yes','licence + policy of denial for servicing any applicable item (subject to ally jurisdiction) at covered facilities 3(c)(3)(B); countrywide servicing of "specified items" (undefined) under denial 3(g)(7)','3(c)(3)(B); 3(g)(7); 3(g)(13)','Q7-B-028; Q7-B-032'),
      'SA6691':('yes','licence + presumption of denial for servicing any applicable item at covered facilities (c)(2)(A)(ii)(II); countrywide servicing of covered SME (i)(7)','6040(c)(2)(A)(ii)(II); (i)(7); (i)(12)','Q7-B-029'),
      'HouseSub':('yes','licence required for all servicing of any applicable item at key facilities 3(f)(3)(B) - NO denial policy stated; countrywide: licence only for servicing 6(6)','3(f)(3)(B); 6(6); 6(12)','Q7-B-030; Q7-B-095'),
      'HR8170':('yes','licence + policy of denial for all servicing of any applicable item at covered facilities 3(c)(3)(B); countrywide denial 3(i)(6)','3(c)(3)(B); 3(i)(6); 3(i)(11)','Q7-B-031')}
for b,(l,m,s,c) in SERV.items():
    add('Servicing (all back-end tools; incl. remote, software, training)','all vendors','all',b,l,m,s,TRIG[b].replace('US-origin','US-person/US-origin'),'C',c)
add('Servicing (all back-end tools)','US persons (Lam, AMAT, KLA, K&S US staff)','US','current_US','yes','744.6(c)(2)(iii): licence to service 3B001.c/d-type tools anywhere in China; (c)(2)(i): licence to service ANY item (even non-EAR) used in production at a CoC-HQ advanced-node facility, with knowledge','15 CFR 744.6(c)(2)','Non-US servicers (Hanmi agents, DISCO Hi-Tec China, ASMPT China) are outside 744.6','C','Q7-B-061; Q7-B-062; Q7-B-091')
add('Servicing (thinning/dicing)','DISCO Hi-Tec China (16 offices incl. Hefei, Wuhan)','JP-owned, CN-located','current_US','no','non-US-person servicer; 744.6 does not reach it; DISCO tools reached only if subject to EAR','15 CFR 744.6','Office list only; no evidence of servicing HBM lines','A','Q7-B-062')
with open(OUT,'w',newline='',encoding='utf-8') as f:
    w=csv.writer(f); w.writerow(['tool_type','vendor','vendor_country','bill_text','controlled','mechanism','section','condition','grade','claim_ids'])
    for r in rows: w.writerow(r)
print(len(rows))
