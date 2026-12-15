#!/usr/bin/env python3
"""A3 customs: China imports by partner (annual) for HBM-relevant 8486 lines + mirror exports to China of 848640 (monthly)."""
import pandas as pd, sys
R='../../trade_data/clean/comtrade_tl.csv'
d=pd.read_csv(R,dtype={'hs_code':str,'period':str})
out='work/teamA/'
# 1. China imports annual by partner
lines=['84861020','84861030','84861040','84862041','84862021','84862022','84862029','84864010','84864021','84864022','84864029','84864031','84864039','84862049']
c=d[(d.reporter=='CHN')&(d.flow=='M')&(d.freq=='A')&(d.hs_code.isin(lines))&(d.partner!='W00')]
tot=d[(d.reporter=='CHN')&(d.flow=='M')&(d.freq=='A')&(d.hs_code.isin(lines))&(d.partner=='W00')]
print('W00 present:',len(tot))
c=c.copy(); c['uv']=c.value_usd/c.qty.replace(0,float('nan'))
c.to_csv(out+'A3_china_imports_by_partner_annual.csv',index=False)
# totals by line-year computed from partners
t=c.groupby(['hs_code','period']).agg(value_usd=('value_usd','sum'),qty=('qty','sum')).reset_index()
t['uv']=t.value_usd/t.qty
t.to_csv(out+'A3_china_imports_line_totals.csv',index=False)
pd.set_option('display.width',250,'display.max_rows',500)
print(t.pivot(index='hs_code',columns='period',values='qty').round(0))
print(t.pivot(index='hs_code',columns='period',values='value_usd').div(1e6).round(1))
print(t.pivot(index='hs_code',columns='period',values='uv').div(1e3).round(0))
# partner shares by value, top 6 per line-year
c['share']=c.value_usd/c.groupby(['hs_code','period']).value_usd.transform('sum')
c['qshare']=c.qty/c.groupby(['hs_code','period']).qty.transform('sum')
c.sort_values(['hs_code','period','value_usd'],ascending=[True,True,False]).to_csv(out+'A3_china_imports_shares.csv',index=False)
for h in lines:
    s=c[c.hs_code==h]
    print('\n==',h)
    print(s[s.period.isin(['2019','2021','2023','2024','2025'])].sort_values(['period','value_usd'],ascending=[True,False]).groupby('period').head(6)[['period','partner','value_usd','qty','uv','share','qshare']].round(3).to_string(index=False))
