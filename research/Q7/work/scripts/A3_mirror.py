#!/usr/bin/env python3
"""A3: mirror exports to China of HS 848640 (monthly), by reporter; annual sums; Korea monthly with unit-free value/kg."""
import pandas as pd
d=pd.read_csv('../../trade_data/clean/comtrade_tl.csv',dtype={'hs_code':str,'period':str})
m={'KOR':['848640'],'JPN':['848640000'],'SGP':['848640'],'DEU':['848640'],'NLD':['84864000'],'USA':['8486400010','8486400020','8486400030'],'MYS':['848640']}
rows=[]
for r,hs in m.items():
    x=d[(d.reporter==r)&(d.hs_code.isin(hs))&(d.partner=='CHN')&(d.flow=='X')&(d.freq=='M')]
    g=x.groupby('period').agg(value_usd=('value_usd','sum'),net_kg=('net_kg','sum')).reset_index()
    g['reporter']=r; rows.append(g)
a=pd.concat(rows)
a.to_csv('work/teamA/A3_mirror_848640_to_CN_monthly.csv',index=False)
a['year']=a.period.str[:4]
y=a.groupby(['reporter','year']).value_usd.sum().unstack(0).div(1e6).round(1)
print(y)
a['half']=a.period.str[:4]+'H'+((a.period.str[4:].astype(int)>6)+1).astype(str)
k=a[a.reporter=='KOR'].groupby('half').value_usd.sum().div(1e6).round(1)
print(k)
y.to_csv('work/teamA/A3_mirror_848640_to_CN_annual_musd.csv')
