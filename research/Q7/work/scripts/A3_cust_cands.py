#!/usr/bin/env python3
"""A3: build customs candidates from the local comtrade tariff-line file; appends via append_cand.py (one call each)."""
import pandas as pd, json, subprocess, sys
RAW='../../trade_data/clean/comtrade_tl.csv'
rawlines=open(RAW,encoding='utf-8').read().splitlines()
hdr=rawlines[0]
d=pd.read_csv(RAW,dtype={'hs_code':str,'period':str})
c=d[(d.reporter=='CHN')&(d.flow=='M')&(d.freq=='A')]
def rows(code,partners,years):
    out=[]
    for l in rawlines:
        f=l.split(',')
        if len(f)>7 and f[0]=='CHN' and f[2]=='M' and f[3]==code and f[6]=='A' and f[1] in partners and f[5] in years: out.append(l)
    return out
def stats(code):
    s=c[(c.hs_code==code)&(c.partner!='W00')]
    t=s.groupby('period').agg(v=('value_usd','sum'),q=('qty','sum'))
    sh=s.assign(sh=s.value_usd/s.groupby('period').value_usd.transform('sum')).pivot_table(index='period',columns='partner',values='sh',aggfunc='sum').fillna(0)
    return t,sh
def post(obj):
    r=subprocess.run(['python3','work/scripts/append_cand.py','work/teamA/A3_candidates.jsonl'],input=json.dumps(obj,ensure_ascii=False),text=True,capture_output=True)
    print(r.stdout.strip(),r.stderr.strip())
SPECS=[
 ('A3-002','84861020','Grinding machines for the manufacture of boules or wafers','thinning','hbm_thin','wafer grinder (tariff line 84861020)',['JPN','SGP','DEU','USA','KOR'],
  'Japan is 72-86% of value on the line; US 0.1-3%. Tariff text says "for the manufacture of boules or wafers": whether DISCO-type device-wafer back-grinders used for HBM thinning are declared here, or under 84862090 "other", is NOT established. Treat as upper-bound proxy for imported grinding tools, mixed with wafer-fab (substrate) grinders.', 'current_JP'),
 ('A3-003','84861030','Sawing machines for the manufacture of boules or wafers','dicing','unmodelled','wafer saw (tariff line 84861030)',['JPN','DEU','KOR','CHE','ISR'],
  'Japan 77-89% of value. Line text is boule/wafer sawing (wire saws and dicing saws); mixed use, not HBM-specific. Dicing is an unmodelled step in the model.','current_JP'),
 ('A3-004','84861040','Chemical mechanical polishers (CMP) for the manufacture of boules or wafers','cmp','unmodelled','CMP polisher (tariff line 84861040)',['JPN','SGP','DEU','USA','KOR'],
  'Singapore (33-50% of value) is probably AMAT/Lam-type origin (AMAT Reflexion built in Singapore: inference, not shown in the file); Japan (Ebara) 32-47%; Germany 6-22%; US-origin falls from 11% (2019) to 0.3% (2025). Line text is boule/wafer CMP; device-wafer CMP may be declared elsewhere.','current_US'),
 ('A3-005','84862041','Plasma dry etching machines (8486.20 China 8-digit line 84862041)','tsv_etch','hbm_tsv','dry etch incl. deep silicon etch (tariff line 84862041)',['MYS','JPN','TWN','USA','KOR','SGP'],
  'US-origin share falls from 45% (2019) to 5% (2025) by value while Malaysia (Lam/AMAT plants, inference) rises from 5% to 39%; origin is therefore a poor proxy for vendor nationality on this line. TSV etch is not separable from other dry etch.','current_US'),
 ('A3-006','84862021','CVD equipment (8486.20 China 8-digit line 84862021)','tsv_liner','hbm_depo','CVD/ALD incl. TSV liner (tariff line 84862021)',['SGP','JPN','KOR','MYS','USA','DEU'],
  'Singapore origin 29-56% of value and rising; US-origin falls 17% to 3.5%. Origin is not vendor nationality (Singapore plants of US vendors). Not HBM-specific.','current_US'),
 ('A3-007','84862022','PVD equipment (8486.20 China 8-digit line 84862022)','tsv_barrier_seed','hbm_depo','PVD incl. TSV barrier/seed (tariff line 84862022)',['SGP','USA','GBR','CHE','JPN','TWN'],
  'Singapore origin 19-66% and US 9-35% of value; not HBM-specific.','current_US'),
 ('A3-008','84864022','Other types of lead bonding device, used for assembling and encapsulating semiconductor devices','die_bond','n/a','wire bonder (tariff line 84864022)',['SGP','JPN','THA','DEU','CHN'],
  'Singapore (ASMPT/K&S plants) 78-86% of value; Korea 0.0-0.4%. Wire bonders, not die/TC bonders; context for packaging-line scale, not HBM stacking.','n/a'),
 ('A3-009','84864029','Other machines solely or principally of a kind used for assembling or encapsulating semiconductor devices or ICs','die_bond','hbm_bond','assembly machines n.e.s. (tariff line 84864029), where die/TC bonders are expected',['JPN','CHN','KOR','AUT','NLD','SGP'],
  'Korea 5-14% of value (2024: $119M, 2025: $136M; 300 and 251 units), implied unit values $0.4-0.5M against a TC-bonder price near $1.5-2M (Hanmi), so most Korean units on the line are not TC bonders. Japan 20-27%, partner CHN (re-imports from bonded zones) 12-26%, Austria 1-9%, Netherlands up to 10% (2023, 27 units at about $3.5M each: Besi-type hybrid/die bonders are one candidate, not shown). Mapping of tool to line is not established by customs.','current_KR'),
 ('A3-010','84864021','Plastics encapsulating machines (mainly or exclusively used for assembling and encapsulating semiconductor devices)','mold_underfill','unmodelled','molding/encapsulation machine (tariff line 84864021)',['JPN','MYS','KOR','CHN','SGP'],
  'Japan 38-53% (Towa-type, inference), Malaysia 21-38%, Korea 4-12% of value; 123-399 units a year. MR-MUF molding is on this line type, but the line also covers all OSAT molding.','n/a'),
]
for cid,code,desc,step,mg,tool,pts,note,bill in SPECS:
    t,sh=stats(code)
    yrs=[str(y) for y in range(2019,2026)]
    q=[int(t.q[y]) for y in yrs]; v=[round(t.v[y]/1e6,1) for y in yrs]
    top=sh.loc['2025'].sort_values(ascending=False).head(4)
    shr={p:[round(sh[p][y],3) if p in sh else 0 for y in yrs] for p in pts if p in sh}
    ex=rows(code,pts[:4],['2019','2021','2023','2024','2025'])
    open(f'work/sources/{cid}.txt','w',encoding='utf-8').write(f"local file ../../trade_data/clean/comtrade_tl.csv (UN Comtrade tariff-line, China imports, annual); accessed 2026-10-15; HS {code}\n{hdr}\n"+"\n".join(ex)+"\n")
    quote="\n".join(ex[:4])
    post(dict(cand_id=cid,team='A',researcher='A3',topic='customs',fab_id='CN_ALL',step=step,model_group=mg,tool_type=tool,vendor='',vendor_country='',generation='all',bill_text=bill,controlled='',
      quantity=f"China imports on tariff line {code} ({desc}), customs units (u), calendar years 2019-2025, all origins summed; origin = Comtrade partner",
      value=q[-1],low=min(q),high=max(q),unit='units/yr (customs)',uncertainty_type='stated range',as_of='2019-2025',
      source_title='UN Comtrade tariff-line data, China imports, local copy trade_data/clean/comtrade_tl.csv',url='local:trade_data/clean/comtrade_tl.csv',date='2026-10-15',page_or_figure=f"rows reporter=CHN flow=M freq=A hs_code={code}",
      quote=quote,quote_en=f"units by year 2019-2025: {q}; value USD m: {v}; value shares by origin 2019-2025: {json.dumps(shr)}",
      source_type='customs',provenance='official',proposed_grade='A',opened='local file',local_copy=f'work/sources/{cid}.txt',depends_on='',
      derivation='shares computed as partner value / sum of partner values on the line-year (script work/scripts/A3_cust_cands.py; csv work/teamA/A3_china_imports_by_partner_annual.csv)',analogue='n',
      researcher_notes=note+' Origin and quantities are A (customs); the mapping of line to HBM tool is C.'))
