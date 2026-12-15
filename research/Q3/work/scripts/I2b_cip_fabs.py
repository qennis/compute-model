#!/usr/bin/env python3
"""I2b: per-project CIP dwell for Hua Hong (688347) and Nexchip (688249) A-share annual reports (RMB).
Method as VI_cip_dwell.py: dwell months = average(open, close)/transfers*12; also close/transfers*12.
Hua Hong: 重要在建工程项目本期变动情况 (ARs 2023-25, cninfo pdf). Nexchip: 待安装设备 line of the same table (ARs 2023-25).
Rows: name, year, budget, open, add, transfer, other_reduction, close, progress_pct (RMB). Roll-forward check open+add-transfer-other=close."""
import csv, sys
R = [
('HH Fab9 华虹制造(无锡)项目',2023,43170985000,0,1503366367.06,0,0,1503366367.06,3),
('HH Fab9 华虹制造(无锡)项目',2024,43170985000,1503366367.06,18979935416.33,8731307523.03,0,11751994260.36,47.45),
('HH Fab9 华虹制造(无锡)项目',2025,43170985000,11751994260.36,9035438759.51,7471542265.50,0,13315890754.37,68.38),
('HH Fab7 一期增资扩产2.95万片/月',2023,7586640000,4227531795.63,1536012320.81,3755968938.69,0,2007575177.75,94),
('HH Fab7 一期增资扩产2.95万片/月',2024,7586640000,2007575177.75,86224101.96,2015740259.70,0,78059020.01,94.88),
('HH Fab7 产能优化项目',2023,1255915209,0,495005871.14,0,2326660.00,492679211.14,39),
('HH Fab7 产能优化项目',2024,1255915209,492679211.14,732710925.68,1214632416.98,10757719.84-10757719.84,10757719.84,97.75),
('Nexchip 待安装设备 (equipment, all fabs)',2023,0,1385043636.61,5911955377.96,1671448071.33,0,5625550943.24,None),
('Nexchip 待安装设备 (equipment, all fabs)',2024,0,5625550943.24,6959586130.83,3200362859.70,0,9384774214.37,None),
('Nexchip 待安装设备 (equipment, all fabs)',2025,0,9384774214.37,7787000744.21,5486669034.45,0,11685105924.13,None),
('Nexchip 房屋及动力设施 phase3+4 (buildings; 2024 AR budget covers both)',2024,8957032700,5334046817.77,313747836.97,1810704040.40,0,3837090614.34,63.05),
('Nexchip 房屋及动力设施 phase3 (buildings)',2025,6452156700,3837090614.34,291694274.53,4128784888.87,0,0,100.0),
]
w = csv.writer(sys.stdout)
w.writerow(['project','year','budget_bn','open_bn','add_bn','transfer_bn','close_bn','progress_pct','rollfwd_gap_bn','dwell_months_avg/transfer','dwell_months_close/transfer'])
for n,y,b,o,a,t,x,c,p in R:
    gap=o+a-t-x-c
    dw = round((o+c)/2/t*12,1) if t else ''
    dc = round(c/t*12,1) if t else ''
    w.writerow([n,y,round(b/1e9,3),round(o/1e9,3),round(a/1e9,3),round(t/1e9,3),round(c/1e9,3),p,round(gap/1e9,4),dw,dc])
