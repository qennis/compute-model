# ---- derived totals (computed here, steps in notes column)
oth_2025 = 265000+116000+82000+38595+64890+50000      # T-Head, Kunlunxin, Hygon, MetaX, Enflame, Iluvatar
oth_prior = (21789+14117+16800)+21173+7800            # 2024 + 2023 + 2022 known others
oth = oth_2025+oth_prior
c = 1805354+1250000+135000+31859+oth
lo = 1418910+950000+124000+26053+oth
hi = 2301734+1262000+177000+38862+oth
a('end-2025','cumulative SOLD (no retirement), onshore licensed + domestic','all models (sum)','all','mixed (licensed+domestic)','China incl. HK',str(lo),str(c),str(hi),'cards/packages','R1-027; R1-028; R1-030; R1-020; R1-022; R1-015; R1-042; R1-043','C','DERIVED SUM. Central: Nvidia 1,805,354 + Huawei 1,250,000 + Cambricon 135,000 + AMD 31,859 (all Epoch owners, to end-2025) + other domestic %d (2025: %d = T-Head 265k, Kunlunxin 116k, Hygon 82k, MetaX 38.6k, Enflame 64.9k, Iluvatar 50k; 2022-24 known others: %d). Low uses Nvidia 5th pct 1,418,910 + Huawei 950k (Bloomberg-implied 2025: 450k + 300k 910C + 200k 910B) + Cambricon 124k + AMD 26k; high uses 95th pct and IDC Huawei (+812k vs 800k). Interval ends are sums, not a proper interval. EXCLUDES: pre-2022 stock, Huawei 2022-23, T-Head/Kunlunxin/Hygon 2024, Moore Threads, Biren, smuggled, rented.'%(oth,oth_2025,oth_prior))
a('end-2025','cumulative smuggled','Nvidia','Nvidia','smuggled','China','213232','465762','1069982','cards','R1-029','B','Epoch owners cumulative from 2024-01-01.')
add_lo = 565971+85400+10000+281000
add_c  = 565971+95717+20000+281000
add_hi = 778000+168000+106200+36000+281000
a('2026-06-30','cumulative SOLD, onshore licensed + domestic (latest)','all models (sum)','all','mixed (licensed+domestic)','China incl. HK',str(lo+add_lo),str(c+add_c),str(hi+add_hi),'cards/packages','R1-005; R1-006; R1-034; R1-035; R1-007; Q6R2-003','C','DERIVED: end-2025 sum + H1 2026 (Huawei 910C 427,971 + 950PR 138,000 = 565,971 (IDC 572k); Cambricon 95,717; H200 20,000; IDC-share-based T-Head 141k + Kunlunxin 80k + Hygon 60k = 281k; Moore Threads/Biren/Enflame/MetaX/Iluvatar H1 2026 not available). Low/high analogous. No retirement applied (R3). Not frontier-usable filtered (R2).')
a('2025 flow','CY','ALL (bottom-up flow)','all','mixed','China','','%d'%(532000+800000+117436+31859+oth_2025),'','cards','R1-027; R1-003; R1-004; R1-007; R1-020; R1-042','C','DERIVED 2025 flow: Nvidia 532k + Huawei 800k + Cambricon 117k + AMD 32k + other domestic %d = central shown. IDC says ~4.0M total shipped in 2025 (R1-018): IDC is about 1.9x. The gap is Nvidia (IDC 2.2M vs Epoch 0.53M licensed data-centre parts). CONFLICT, probably scope (IDC counts all Nvidia accelerator cards incl. inference/RTX-class), not reconciled.'%oth_2025)
import csv
H=['year','period','chip_model','vendor','stream','location','units_low','units_central','units_high','unit_basis','cand_ids','grade_proposed','notes']
with open('draft_vintage_stock.csv','w',newline='',encoding='utf-8') as f:
    w=csv.writer(f); w.writerow(H); w.writerows(R)
print(len(R),'rows; oth',oth,'central end-2025',c,'lo',lo,'hi',hi,'| 2026H1 central',c+add_c)
