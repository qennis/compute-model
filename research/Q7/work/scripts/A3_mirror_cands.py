#!/usr/bin/env python3
import pandas as pd, json, subprocess
RAW='../../trade_data/clean/comtrade_tl.csv'
raw=open(RAW,encoding='utf-8').read().splitlines(); hdr=raw[0]
def post(o):
    r=subprocess.run(['python3','work/scripts/append_cand.py','work/teamA/A3_candidates.jsonl'],input=json.dumps(o,ensure_ascii=False),text=True,capture_output=True); print(r.stdout.strip(),r.stderr.strip())
def lines(rep,hs,per):
    return [l for l in raw if l.startswith(f'{rep},CHN,X,{hs},') and l.split(',')[5] in per]
base=dict(team='A',researcher='A3',topic='customs',fab_id='CN_ALL',step='die_bond',model_group='hbm_bond',generation='all',bill_text='current_KR',controlled='',source_type='customs',provenance='official',proposed_grade='A',opened='local file',analogue='n',depends_on='',
  source_title='UN Comtrade tariff-line data (Korea customs), local copy trade_data/clean/comtrade_tl.csv',url='local:trade_data/clean/comtrade_tl.csv',date='2026-10-15',uncertainty_type='stated range')
# KOR annual
yr={'2019':995.0,'2020':1074.0,'2021':944.0,'2022':663.0,'2023':500.0,'2024':562.0,'2025':946.0}
q=lines('KOR','848640',['202501','202502','202503','202504','202507'])
open('work/sources/A3-011.txt','w').write(f"local file ../../trade_data/clean/comtrade_tl.csv; accessed 2026-10-15; reporter=KOR flow=X partner=CHN HS6 848640 monthly\n{hdr}\n"+"\n".join(lines('KOR','848640',[f'20{y}{m:02d}' for y in (24,25) for m in range(1,13)]))+"\n")
post({**base,'cand_id':'A3-011','tool_type':'HS 8486.40 (assembly/handling/mask equipment) exported Korea to China, value','vendor_country':'KR',
 'quantity':'Korean customs exports of HS 848640 to China, annual USD (whole 8486.40 heading: bonders, molders, handlers, mask equipment; NOT bonder-specific)','value':946,'low':500,'high':1074,'unit':'USD million/yr',
 'as_of':'2019-2025','page_or_figure':'reporter=KOR flow=X partner=CHN hs_code=848640 freq=M, summed by calendar year','quote':"\n".join(q[:3]),
 'quote_en':'Annual USD m: '+json.dumps(yr)+'. 2025 is +68% on 2024 and the highest since 2020.','local_copy':'work/sources/A3-011.txt',
 'derivation':'sum of monthly value_usd by year (work/scripts/A3_mirror.py; work/teamA/A3_mirror_848640_to_CN_annual_musd.csv)',
 'researcher_notes':'Proxy only for Korean bonder shipments: Hanmi TC bonders are expected on 8486.40 but so are other Korean assembly tools (Semes, Hanwha, handlers). Korean-reported exports (partner CHN only is in the file). Half-year totals USD m: 2024H1 269.0, 2024H2 293.4, 2025H1 472.2, 2025H2 473.7. Direction: up sharply in 2025 after a 2022-24 trough.'})
# monthly detail 2025
post({**base,'cand_id':'A3-012','tool_type':'HS 848640 Korea to China monthly','vendor_country':'KR',
 'quantity':'Korean customs exports of HS 848640 to China, by month, USD and kg, Jan 2024 to Dec 2025','value':243.7,'low':32.0,'high':243.7,'unit':'USD million/month',
 'as_of':'2025-07','page_or_figure':'periods 202401-202512','quote':"\n".join(lines('KOR','848640',['202507','202504','202506'])),
 'quote_en':'2024 monthly range $32.0-84.8M (median about $43M); 2025 Jan-Jun $51-109M; 2025-07 $243.7M on only 521 tonnes (implied about $468/kg vs $60-130/kg in neighbouring months: a few very high-value units); 2025-09 to 2025-12 back to $33.0-48.5M.',
 'local_copy':'work/sources/A3-011.txt','derivation':'read from monthly rows; $/kg computed',
 'researcher_notes':'The July 2025 spike is unexplained by anything opened; it may be a few large capital items (not necessarily TC bonders). Do not read as bonder count. Pair with Hanmi DART/press sales-to-China if found.'})
# mirrors
rows=[]
for rep,hs in [('JPN','848640000'),('SGP','848640'),('DEU','848640'),('USA','8486400010'),('NLD','84864000'),('MYS','848640')]:
    rows+=lines(rep,hs,['202512'])[:1]
open('work/sources/A3-013.txt','w').write("local file ../../trade_data/clean/comtrade_tl.csv; accessed 2026-10-15; sample rows of mirror exports to China (HS 848640 and national 10-digit variants)\n"+hdr+"\n"+"\n".join(rows)+"\nAnnual sums computed in work/teamA/A3_mirror_848640_to_CN_annual_musd.csv\n")
post({**base,'cand_id':'A3-013','fab_id':'CN_ALL','tool_type':'HS 8486.40 exported to China by Japan, Singapore, Germany, US, Netherlands, Malaysia','vendor_country':'JP/SG/DE/US/NL/MY','bill_text':'n/a',
 'quantity':'Exporter-reported value of HS 8486.40 exports to China, annual USD m 2019-2025 (mirror to China imports)','value':'','low':'','high':'','unit':'USD million/yr',
 'as_of':'2019-2025','page_or_figure':'reporter in JPN,SGP,DEU,USA,NLD,MYS flow=X partner=CHN','quote':"\n".join(rows[:3]),
 'quote_en':'USD m 2019/2021/2023/2024/2025: Singapore 873/2878/1260/1548/1159; Japan 422/678/694/851/814; Germany 52/75/194/282/217; Malaysia 40/76/46/39/82; US 97/114/114/103/60; Netherlands 2.7/1.3/11.6/22.1/6.7; Korea 995/944/500/562/946.',
 'local_copy':'work/sources/A3-013.txt','derivation':'sum of monthly values by year (A3_mirror.py)','uncertainty_type':'point',
 'researcher_notes':'Singapore (ASMPT, K&S, also Lam/AMAT-adjacent plants) is the largest 8486.40 exporter to China; Germany doubled 2021-24 (Besi is Dutch, so DE here is likely other assembly vendors; not established). 2026 partial: JPN 470, SGP 208 (to Mar), DEU 43, MYS 106.'})
