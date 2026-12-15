import csv,json
W='/mnt/user-data/outputs/Q5/'
# ---------- episodes.csv
E=list(csv.DictReader(open(W+'work/r1_episodes.csv')))
summ={r['group']:r for r in csv.DictReader(open(W+'timing_survival_summary.csv'))}
memb={}
for g,r in summ.items():
    if g.endswith('_strict'): continue
    for k in r['episodes_ids'].split(';'): memb.setdefault(k,[]).append(g)
VN={
'E01':'Dates verified (Baker McKenzie x2, NPR). Fold date taken as the 7 Jun 2018 settlement; termination 13 Jul (day 89) is the upper bound.',
'E02':'Congress tried to bind the executive (Senate NDAA amendment, "notwithstanding any other provision of law"); dropped in conference after 32 days. Out of the KM: not an executive fold. Relevant to MATCH as the record of Congress losing a binding fight, not of the executive folding.',
'E03':'Partial fold of depth 0.05-0.4: TGL plus licence promises; few licences granted by Aug 2019; reversed by the May 2020 FDPR (321 days after the political fold).',
'E06':'Core SME rule. Held 106 days under Ga/Ge licensing, then tightened. Censored (superseded), not a fold.',
'E07':'Core SME rule. Held 367 days under graphite licensing, then tightened. Censored (superseded).',
'E08':'Core SME/HBM rule. Held 341 days of heavy retaliation (Ga/Ge/Sb ban to the US); the Busan deal traded the Affiliates Rule, port fees and tariffs, not these rules. Censored when China suspended its ban (pressure removed).',
'E09':'Trigger taken as the 9 Apr 2025 licence requirement (lobbying). Alternative trigger: China\'s 4 Apr 2025 magnet licensing, which B3 links to the H20 reversal ("we put that in the trade deal with the magnets"): 102 days. Either way the slowest chip fold in the record.',
'E10':'Verifier: withdrawal 2 Jul 2025 (The Standard, verified), not 9-10 Jun as B3/B18 state. Measure created in late May as leverage and traded within weeks; a bargaining chip, not a standing control.',
'E11':'H200: announcement 8 Dec 2025 (39 days), rule effective 15 Jan 2026; deliveries stalled after the May 2026 summit (Implicator, verified), so realised depth is lower than the paper depth.',
'E12':'Affiliates Rule: verified on the Federal Register (rule 29 Sep 2025; stay effective 10 Nov 2025 to 9 Nov 2026). Truce extended to 10 Jan 2027 (24 Sep 2026); no FR notice extending the stay yet (cmtradelaw, verified). Live: a second fold of the same rule is due within 4 weeks.',
'E13':'Busan cluster with E12 and E23: one negotiation, three outcomes. Dropped in the de-duplicated variant.',
'E14':'The one statute: the President non-enforced PAFACA from day 1 (EO 14166) and extended four times (14258, 14310, 14350; framework EO 14352), verified on the Federal Register API. Pressure was the President\'s own preference, not Chinese retaliation. Evidence on what is possible under a statute (non-enforcement, fast), not on the hazard under retaliation.',
'E15':'Not China-retaliation pressure. In US_all only.',
'E17':'Statute with its own waiver authority (sec. 889(d)): softening used the statute\'s own instrument. MATCH has no such waiver for the controls.',
'E18':'Weakest censoring evidence (last Blackwell-specific check thin). Treat as censored with caution.',
'E19':'Second case of Congress losing a binding fight (GAIN AI dropped from the FY2026 NDAA). Out of the KM.',
'E21':'Statute with a default-on mechanism: executive inaction made the restriction bite. No fold at 297 days. MATCH has no default-on: inaction means no rule.',
'E22':'Light pressure; tightening (43 entities added Jul 2026) during the truce.',
'E23':'Entity List freeze during the truce: slower enforcement, depth uncertain (0.3-1.0); dropped in the de-duplicated variant.',
'E25':'Tightening during the truce (Hua Hong is-informed letters, Apr 2026): the executive tightened chip-tool controls while trading other measures.',
'E26':'Nexperia: Dutch order suspended 19 Nov 2025, 46 days after China\'s ban and 9 days after the US Affiliates stay took effect. Court measures kept: depth 0-1. Not an SME control.',
'E27':'Japan under the deepest targeted cut in the record: no easing of any control in 335 days.',
'E29':'Dutch SME rules: never eased; tightened again Sep 2024 and Jan 2025. Servicing never refused (B17).',
'E30':'MATCH itself was softened by its sponsors within 14 days of introduction (servicing denial dropped in the House substitute). Pre-enactment; sensitivity only.',
}
out=[]
for r in E:
    r=dict(r); k=r['episode_id']
    r['km_groups']=';'.join(memb.get(k,[])) or 'none (out of KM)'
    r['verifier_notes']=VN.get(k,'Dates and outcome checked against the verified claims listed in cand_ids.')
    out.append(r)
with open(W+'episodes.csv','w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
# ---------- legal_ceiling.csv
L=list(csv.DictReader(open(W+'work/r2_legal_ceiling.csv')))
LN={('S4281','certification revocation'):'Verifier checked S. 4281 sec. 3(e)(2) in the bill text: a 60-day reimposition duty also exists in S. 4281 (not only in the House substitute, as B19 states). It is triggered by the executive\'s own "materially weakened" determination.',
    ('HSUB','servicing'):'Verified: 3(f)(3)(B) and 6(6) require a licence for servicing with no stated policy; exports carry a presumption of denial. Reuters (via MarketScreener, verified) reports the denial policy was dropped on purpose.',
}
for r in L:
    r['verifier_notes']=LN.get((r['text'],r['lever']),'Section quotes verified in the bill text (Chrome, govinfo/docs.house.gov). Ceiling numbers are the researcher\'s structured judgement on verified text; grade as given.')
with open(W+'legal_ceiling.csv','w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(L[0])); w.writeheader(); w.writerows(L)
# ---------- judgement.csv
J=list(csv.DictReader(open(W+'work/r3_judgement.csv')))
JN={'J12':'Re-read by verifier 2026-10-15: 43.7%, 14 forecasters.','J13':'Re-read: 9.9%, 12 forecasters.','J15':'Re-read: 30%, 18 forecasters.','J16':'Re-read: 13%, 69 forecasters.','J07':'Re-read: 87% (Nov 30 market).',
    'J36':'Verified on BILLSTATUS XML: 11 cosponsors (Kim, Risch, Schumer, Crapo, Shaheen, Cotton, Coons, Banks, Warren, Britt, Schatz); 6 R and 6 D with the sponsor.',
    'J37':'36-8 verified on BILLSTATUS (latest action 22 Apr 2026). The "44-0" headline is wrong for this markup.',
    'J42':'Verified on the Federal Register API: 4 delay EOs + EO 14352.','J41':'Verified on the Federal Register API.',
    'J26':'Verified on the 10-K.','J27':'Verified on the 10-K.','J28':'Verified on the 10-K.','J29':'Verified in the TEL deck (pdf.js).'}
for r in J:
    r['verifier_notes']=JN.get(r['item_id'],'Quote/resolution text verified on the page; price as read by R3 on 2026-10-15, not re-read by the verifier.' if r['type']=='market' else 'Quote verified on the page.')
with open(W+'judgement.csv','w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(J[0])); w.writeheader(); w.writerows(J)
print(len(out),len(L),len(J))
