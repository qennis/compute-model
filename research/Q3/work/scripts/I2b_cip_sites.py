#!/usr/bin/env python3
"""I2b: per-site CIP dwell for SMIC A-share annual reports (688981), 重要在建工程项目本期变动情况 (RMB thousand).
Method = VI_cip_dwell.py: dwell (months) = average of opening and closing balance / transfers to fixed assets in the year * 12.
Also reports closing balance / next-year transfers (forward-looking) and cumulative-input/budget progress.
Columns: site, year, budget, open, add, transfer, fx_other, close, progress_pct (all from the table; open+add-transfer+fx=close checked)."""
import csv, sys
D = [
('Shanghai',2022,121684392,6235621,16849828,7750483,874828,16209794,81),
('Beijing',2022,93081806,11949937,17209610,10483227,1346582,20022902,87),
('Tianjin',2022,30575446,3227439,5055000,4263632,329268,4348075,83),
('Shenzhen',2022,24515052,3894700,6474604,5530954,396963,5235313,90),
('Shanghai',2023,158024088,16209794,34187369,10423246,375280,40349197,80),
('Beijing',2023,107337584,20022902,10518815,2499719,373415,28415413,91),
('Tianjin',2023,31170729,4348075,5000545,5228019,72770,4193371,97),
('Shenzhen',2023,28560066,5235313,2820579,4039965,83623,4099550,85),
('Shanghai',2024,189109499,40349197,34534175,9334909,868521,66416984,83),
('Beijing',2024,127470476,28415413,13109508,26875965,282106,14931062,87),
('Tianjin',2024,32014279,4193371,838089,1895365,51822,3187917,98),
('Shenzhen',2024,29122564,4099550,3584706,3947523,57676,3794409,98),
('Shanghai',2025,211293734,66416984,40968807,36858543,-1485340,69041908,89),
('Beijing',2025,135200237,14931062,15852364,10651771,-398048,19733607,92),
('Tianjin',2025,33016685,3187917,691303,777199,-67048,3034973,95),
('Shenzhen',2025,29668364,3794409,236757,3130557,-37941,862668,94),
]
w = csv.writer(sys.stdout)
w.writerow(['site','year','budget_rmb_bn','open','add','transfer','close','progress_pct','check_ok','avg_bal_rmb_bn','dwell_months_avg/transfer','dwell_months_close/transfer','unspent_budget_rmb_bn'])
tot = {}
for s,y,b,o,a,t,fx,c,p in D:
    ok = (o+a-t+fx==c)
    avg=(o+c)/2
    w.writerow([s,y,round(b/1e6,2),o,a,t,c,p,ok,round(avg/1e6,2),round(avg/t*12,1),round(c/t*12,1),round((b*(1-p/100))/1e6,2)])
    tot.setdefault(y,[0,0,0]); tot[y][0]+=o; tot[y][1]+=c; tot[y][2]+=t
for y,(o,c,t) in tot.items():
    w.writerow(['4-site total',y,'',o,'',t,c,'','',round((o+c)/2/1e6,2),round((o+c)/2/t*12,1),round(c/t*12,1),''])
