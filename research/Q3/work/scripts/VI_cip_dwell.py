#!/usr/bin/env python3
"""VI-D-001: average dwell time in construction-in-progress (CIP) = average balance / annual transfers to fixed assets
(steady-state stock/flow). Inputs are verified verdict numbers (I2-001, I3-001, I3-017, I3-006, I3-011)."""
rows = []
def dwell(name, b0, b1, transfers, unit, note):
    avg = (b0 + b1) / 2
    yrs = avg / transfers
    rows.append((name, b0, b1, transfers, round(avg, 3), round(yrs, 2), round(yrs * 12, 1), unit, note))
# Nexchip (equipment-only CIP: '在安装设备'), RMB bn, I2-001
dwell('Nexchip 2020', 0.40327, 1.39071, 1.31560, 'RMB bn', 'equipment only')
dwell('Nexchip 2021', 1.39071, 3.32906, 11.26163, 'RMB bn', 'equipment only')
dwell('Nexchip 2022', 3.32906, 1.38504, 7.46312, 'RMB bn', 'equipment only')
# CXMT three lines (excl. 'other'), RMB bn, I3-001 (2023, 2024) and I3-017 (2025)
dwell('CXMT 3 lines 2023', 10.51118+8.27382+7.58963, 3.97643+30.53416+16.62777, 11.81189+9.21885+6.00065, 'RMB bn', 'lines incl. buildings')
dwell('CXMT 3 lines 2024', 3.97643+30.53416+16.62777, 5.08468+20.17505+15.41066, 6.41968+46.62456+31.06437, 'RMB bn', 'lines incl. buildings')
dwell('CXMT 3 lines 2025', 5.08468+20.17505+15.41066, 3.98591+5.55986+11.99629, 4.67459+26.95000+20.39042, 'RMB bn', 'lines incl. buildings')
# SMIC consolidated, USD bn, I3-006
dwell('SMIC 2024', 10.889732, 12.293207, 5.917614, 'USD bn', 'incl. fab buildings')
dwell('SMIC 2025', 12.293207, 13.186676, 7.204220, 'USD bn', 'incl. fab buildings')
# Hua Hong Semiconductor consolidated, USD bn, I3-011
dwell('Hua Hong 2025', 1.890771, 2.076403, 1.277037, 'USD bn', 'incl. Fab 9 buildings')
print('name,open,close,transfers,avg,dwell_years,dwell_months,unit,note')
for r in rows: print(','.join(str(x) for x in r))
