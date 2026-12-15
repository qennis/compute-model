#!/usr/bin/env python3
"""I3: China's imports of dry etch (84862041; 84862049 context) and deposition (84862021 CVD, 84862022 PVD, 84862029 other)
by origin, 2019-2025, from trade_data/clean/comtrade_tl.csv (Comtrade tariff-line, China as reporter, flow M, annual rows).
Also cross-checks annual rows against the sum of monthly rows (2019-2024).
Output: teamI/I3_etch_dep_imports.csv (long: group, hs_code, year, partner, units, value_usd, unit_value_usd, share_of_year_units, share_of_year_value, annual_vs_monthly_units_ratio)
Run from research/Q3: python3 work/scripts/I3_customs.py"""
import pandas as pd, os, sys
root = os.path.expanduser('~/mnt/MATCH')
d = pd.read_csv(f'{root}/trade_data/clean/comtrade_tl.csv', dtype={'hs_code': str})
lines = {'84862041':'dry_etch_plasma','84862049':'etch_other_strip(context)',
         '84862021':'dep_CVD','84862022':'dep_PVD','84862029':'dep_other'}
c = d[(d.reporter=='CHN')&(d.flow=='M')&(d.hs_code.isin(lines))&(d.qty_unit=='u')].copy()
c['year'] = c.period.astype(str).str[:4].astype(int)
c['group'] = c.hs_code.map(lines)
A = c[c.freq=='A'].groupby(['group','hs_code','year','partner']).agg(units=('qty','sum'),value_usd=('value_usd','sum')).reset_index()
M = c[c.freq=='M'].groupby(['group','hs_code','year','partner']).agg(m_units=('qty','sum'),m_value=('value_usd','sum')).reset_index()
x = A.merge(M, how='left', on=['group','hs_code','year','partner'])
x['unit_value_usd'] = (x.value_usd/x.units.where(x.units>0)).round(0)
tot = x.groupby(['hs_code','year']).agg(ty=('units','sum'),tv=('value_usd','sum')).reset_index()
x = x.merge(tot, on=['hs_code','year'])
x['share_of_year_units'] = (x.units/x.ty).round(4)
x['share_of_year_value'] = (x.value_usd/x.tv).round(4)
x['annual_vs_monthly_units_ratio'] = (x.units/x.m_units).round(3)
x = x.drop(columns=['ty','tv','m_units','m_value'])
# totals rows
T = A.groupby(['group','hs_code','year']).agg(units=('units','sum'),value_usd=('value_usd','sum')).reset_index()
T['partner'] = 'ALL_PARTNERS_SUM'; T['unit_value_usd']=(T.value_usd/T.units).round(0)
# group totals: dry etch (41) and deposition (21+22+29)
dep = A[A.hs_code.isin(['84862021','84862022','84862029'])].groupby('year').agg(units=('units','sum'),value_usd=('value_usd','sum')).reset_index()
dep['group']='deposition_total(21+22+29)'; dep['hs_code']='8486202x'; dep['partner']='ALL_PARTNERS_SUM'; dep['unit_value_usd']=(dep.value_usd/dep.units).round(0)
x['qty_anomaly'] = ((x.unit_value_usd<5000)&(x.units>1000)).map({True:'Y',False:''})
# deposition total excluding anomalous partner-rows (e.g. NLD 2019 84862021: 29,234 'units' at ~$113 each, evidently pieces not machines)
anom = x[x.qty_anomaly=='Y'][['hs_code','year','partner']].assign(drop=1)
Ac = A.merge(anom, on=['hs_code','year','partner'], how='left'); Ac = Ac[Ac['drop'].isna()]
depc = Ac[Ac.hs_code.isin(['84862021','84862022','84862029'])].groupby('year').agg(units=('units','sum'),value_usd=('value_usd','sum')).reset_index()
depc['group']='deposition_total_ex_anomaly(21+22+29)'; depc['hs_code']='8486202x'; depc['partner']='ALL_PARTNERS_SUM'; depc['unit_value_usd']=(depc.value_usd/depc.units).round(0)
out = pd.concat([x, T, dep, depc], ignore_index=True)
out = out.sort_values(['group','hs_code','year','units'], ascending=[True,True,True,False])
dest = f'{root}/research/Q3/work/teamI/I3_etch_dep_imports.csv'
out.to_csv(dest, index=False)
# console summary
P = out[out.partner=='ALL_PARTNERS_SUM'].pivot_table(index='year', columns='hs_code', values=['units','value_usd'])
print(P.round(0).to_string())
print()
for hs in ['84862041','84862021','84862022','84862029']:
    z = x[(x.hs_code==hs)&(x.year.isin([2019,2023,2024,2025]))&(x.share_of_year_units>=0.03)]
    print(hs); print(z[['year','partner','units','value_usd','unit_value_usd','share_of_year_units','share_of_year_value','annual_vs_monthly_units_ratio']].to_string(index=False))
print('rows', len(out), '->', dest)
