import json, subprocess
base = dict(team="I", researcher="I2", fab_id="HH_WX", channel="",
  source_title="华虹半导体（无锡）有限公司扩产项目竣工环境保护验收监测报告表 (全厂主要生产设备一览表, 表2-2)",
  url="https://ash.qsyhbgj.com/1664279588%E9%AA%8C%E6%94%B6%E6%8A%A5%E5%91%8A-%E5%8D%8E%E8%99%B9%EF%BC%8865K%EF%BC%89.pdf",
  date="2022-09", source_type="acceptance report", provenance="official", proposed_grade="A",
  opened="chrome pdf.js text", local_copy="research/Q3/work/sources/I2-006.txt", depends_on="B14_fabs.csv Hua Hong Wuxi row; I2-004",
  as_of="2022-08 (acceptance monitoring; whole-fab, 65k wpm)", analogue="n", uncertainty_type="point", low="", high="")
c = []
def add(i, topic, tool, vendor, qty, val, unit, quote, qen, page, notes, deriv=""):
    d = dict(base); d.update(cand_id=f"I2-{i:03d}", topic=topic, tool_type=tool, vendor=vendor, quantity=qty, value=val, unit=unit,
             quote=quote, quote_en=qen, page_or_figure=page, researcher_notes=notes, derivation=deriv); c.append(d)
add(6,"tool_count","scanner_unspecified_ASML_Nikon","ASML (NXT, XT series); Nikon (S3xx series) by model-series names; vendor not stated in document",
 "Photolithography scanners at Hua Hong Wuxi Fab 7 (whole fab, 12-inch 65k wpm, 90-65/55nm): EIA design 17, actually built 17 (unchanged). Model field 'NXT/XT Series/S3xx series' so immersion NXT, dry XT and Nikon S3xx dry/KrF are not separated.",
 17,"scanners (台/套)","19 光刻机 NXT/XT Series/S3xx series 17 17 不变","Row 19 photolithography machine, models NXT/XT/S3xx, EIA design 17, as built 17, unchanged.",
 "PDF p.11 (page 11 of 214), 表2-2 row 19",
 "A real fab-level scanner count for a 'rest' donor fab: 17 scanners for 65k wpm 90-65/55nm. Mix of immersion/dry not stated; CTS gives Hua Hong Wuxi 0/5/10 immersion; 17 total is not inconsistent. Ratio: 17 scanners / 65k wpm = 0.26 per kwpm (mature specialty nodes).")
add(7,"tool_count","track","TEL (ACT12, Lithius) by model-series names",
 "Coater/developer tracks at Hua Hong Wuxi Fab 7: design 21, built 21 (unchanged). Tracks 21 vs scanners 17.",
 21,"tracks","36 涂布显影机 ACT12/Lithius 21 21 不变","Row 36 coater-developer, ACT12/Lithius, design 21, as built 21.","PDF p.12, 表2-2 row 36",
 "Track:scanner 21:17 = 1.24.")
add(8,"tool_count","etch_unspecified","Lam Research (Kiyo, 2300, Syndion, Coronus), TEL (VIGUS?) and others by model-series names; vendor not stated",
 "Dry plasma etch tools at Hua Hong Wuxi Fab 7 (design = built): poly etch Kiyo/Nanova/612C/DRIE/Flex 28; metal etch 2300/612G 14; deep plasma etch D-RIE/FLEX 11; deep-trench etch Syndion/Twin star 3; bevel (edge) etch Coronus 1; dielectric etch VIGUS 4; via etch SCCM-JIN 5. Total 66 dry etch tools; conductor-type 57, dielectric-type 9. Not counted: plasma strip (Suprema) 14, single-wafer etch-clean 14, wet oxide etch 6, wet nitride strip 3.",
 66,"dry etch tools (台/套), 7 line items","13 多晶硅刻蚀机 Kiyo/Nanova/612C/DRIE/Flex 28 28 不变; 25 金属刻蚀机 2300/612G 14 14; 33 深度等离子刻蚀机 D-RIE/FLEX series 11 11; 10 等离子体深沟槽刻蚀机 Syndion/Twin star 3 3; 9 等离子体边缘刻蚀机 Coronus 1 1; 23 介质刻蚀机 VIGUS 4 4; 35 通孔孔刻刻蚀机 SCCM-JIN 5 5",
 "Dry-etch rows (design/as built): polysilicon 28/28, metal 14/14, deep RIE 11/11, deep trench 3/3, bevel 1/1, dielectric 4/4, via 5/5.",
 "PDF p.11-12, 表2-2 rows 9,10,13,23,25,33,35",
 "Etch per scanner = 66/17 = 3.9 (conductor 57/17). Tool counts, not chamber counts (document does not say). Classification conductor vs dielectric is mine from the Chinese names; vendor attribution is from model-series names only. 'etch_unspecified' because the line items mix both types; see the split in quantity.",
 "66 = 28+14+11+3+1+4+5; conductor-type 57 = 28+14+11+3+1; dielectric-type 9 = 4+5 (work/scripts/I2_huahong7_sums.py)")
add(9,"tool_count","dep_CVD","Applied Materials (Producer, Centura, Endura) and others by model-series names; vendor not stated",
 "Thin-film deposition at Hua Hong Wuxi Fab 7 (design = built): PECVD SPEED/Ultima 9; low-k/oxide/stress-SiN/APF/STI CVD Producer/Vector 19; W CVD C3 4; PECVD SiN/oxide PF300/Producer/Vector 26 => CVD/PECVD 58; SiN/SiO2/poly furnace deposition FORMULA/INDY Plus 52; epitaxy Centura/Intrepid 9; PVD (backside Sigma 3, TaN/Cu Endura 5, metal Endura/EXITIN 6, Ti/TiN AX30/Endura 8, Ti/AlCu Endura 7, Ti/N fill Extensa 1) = 30; Cu electroplating Sabre 3. No ALD line item.",
 58,"CVD/PECVD tools (台/套); plus 52 furnaces, 9 epi, 30 PVD, 3 Cu ECP","11 等离子增强化学沉积机 SPEED/Ultima series 9 9; 12 低介电层/氧化层/应力氮化硅……化学沉积机 Producer series/Vector series 19 19; 29 金属钨化学沉积机 C3 4 4; 46 等离子增强氮化硅/氧化膜沉积机 PF300/Producer/Vector series 26 26",
 "CVD rows 11/12/29/46: 9, 19, 4, 26 (design = built); furnace deposition 52; epitaxy 37: 9; PVD rows 2,7,24,26,27,34.",
 "PDF p.11-12, 表2-2 rows 2,6,7,11,12,24,26,27,28,29,34,37,46",
 "Deposition is ~ 58 CVD + 52 furnace + 30 PVD + 9 epi + 3 ECP = 152 line-item tools vs 66 etch. Counts are tools (台/套) not chambers. dep_CVD label chosen for headline; other groups stated in quantity.",
 "58 = 9+19+4+26; PVD 30 = 3+5+6+8+7+1")
add(10,"tool_count","implant","Axcelis (Purion), Applied Materials/others (SAION, VIISta, 900XP, CIP, MC3) by model-series names",
 "Ion implanters at Hua Hong Wuxi Fab 7 (design = built): high-current 22, high-energy 5, medium-current 17 = 44.",
 44,"implanters (台/套)","15 高电流离子注入机 SAION/VIITa HC/SHX 22 22; 16 高能量离子注入机 Purion/UHE 5 5; 39 中电流离子注入机 900XP/CIP9XX/MC3 17 17","Implanters: high-current 22, high-energy 5, medium-current 17, all as designed.","PDF p.11-12 rows 15,16,39","Sum 22+5+17 = 44.","44 = 22+5+17")
add(11,"tool_count","CMP","Applied Materials (Reflexion) / Ebara (Universal?) by model-series names","CMP tools at Hua Hong Wuxi Fab 7: design 28, built 28.",28,"CMP tools (台/套)","20 化学机械研磨机 Reflexion series/Universal 28 28 不变","Row 20 CMP, Reflexion series/Universal, design 28, built 28.","PDF p.11 row 20","")
add(12,"tool_count","metrology","KLA, Hitachi High-Tech, Onto and others by model-series names","Metrology and inspection at Hua Hong Wuxi Fab 7 (design -> built; selected): CD-SEM (CG4000~5000/9380) 16/16; film thickness (Aleris/Atlas/FSM) 16 -> 17; overlay (A3xx series) 8/8; optical CD (SS8xxx/T500) 4 -> 5; defect review SEM 5/5; dark-field inspection (Puma) 6/6; bright-field (28xx) 3/3; surface particle (SPx) 9/9; e-beam inspection (Escan) 1/1; automatic visual inspection (Altair8/CV3XX/Eagle) 18/18; wafer probers 30/30. Only items that changed: 光学线宽测量仪 +1, 膜厚测量仪 +1, 手动外观检测机 +1, 宏观检自动包装机 +2, plus back-end dicing +3, tape removal +2, tape mounting +2.",
 "n/a","line items (see quantity)","60 光学线宽测量仪 SS8xxx/T500 4 5 +1; 63 膜厚测量仪 Aleris/Atlas/FSM 16 17 +1; 68 线宽测量扫描电镜 CG4000~5000/9380 16 16 不变; 52 暗场缺陷检查机 Puma series 6 6 不变","Metrology/inspection line items (design/as built).","PDF p.12-13, 表2-2 rows 41-43, 48-72",
 "Of 72 line items only 8 differ from design (all increases, mostly back-end and inspection); front-end etch/dep/litho/implant/CMP built exactly as EIA design. 'Installed = planned' at acceptance (Aug 2022), so no planned-but-not-installed front-end tools at this fab.")
add(13,"idle_underutilised","all_tools","",
 "Planned-vs-installed test at Hua Hong Wuxi Fab 7 at acceptance (2022-08): 72 line items; EIA-design count equals as-built count for 64 items; 8 items built above design (dicing +3, tape removal +2, tape mounting +2, optical CD +1, film thickness +1, manual visual inspection +1, macro inspection packaging +2 = 12 extra units); no item built below design. Design capacity 65k wpm = actual 65k wpm (eNVM 12k, analog/PMIC 17k, logic/RF 18k, power 18k); trial run May-Aug 2022.",
 0,"front-end tools planned but not installed","实际生产能力 6.5万片/月 …… 变化情况 不变","Actual production capacity 65k wafers/month 12-inch; equipment as-built equals EIA design for all front-end rows.","PDF p.1 (表一), p.11-13",
 "Evidence against kind-1 idle tools at this fab at acceptance. Caveat: acceptance tests tools installed against the EIA, not whether capacity is used; the fab ran at >100% company utilisation (I2-005). Counted 12 extra units from rows 41-43 (+3,+2,+2), 60 (+1), 61 (+2), 63 (+1), 66 (+1).",
 "extra units = 3+2+2+1+2+1+1 = 12")
for d in c:
    r = subprocess.run(["python3","work/scripts/append_cand.py","work/teamI/r2_candidates.jsonl"], input=json.dumps(d,ensure_ascii=False), text=True, capture_output=True)
    print(r.stdout.strip(), r.stderr.strip())
