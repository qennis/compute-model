# Pair scopes

These are starting directions, not fences. If a lead clearly belongs to another pair, note it in your notes file and move on. Leads from the orchestrator's scoping are marked (lead); all of them need verifying.

## Pair 1: China, tool spare parts and subsystems (everything except lithography)
**Chamber consumables**
- Quartz: 菲利华 Feilihua, 凯德石英 Kaide, Ferrotec's China plants. Who owns them, and would they be cut off?
- Silicon electrodes and rings: 神工股份 Shengong vs Hana, WCS, Silfex/Lam.
- SiC rings: CoorsTek, Tokai Carbon.
- Ceramics: Kyocera, NGK, CoorsTek vs 珂玛科技.
- ESCs: Shinko, NTK/NGK, Kyocera, AMAT/Lam in-house, plus domestic efforts.
- Showerheads and gas distribution plates; Y2O3 coatings.

**Subsystems**
- RF generators and matching networks: AE, MKS, Comet, Trumpf vs 英杰电气, 恒运昌.
- Vacuum and turbo pumps: Edwards, Ebara, Pfeiffer, Kashiyama vs 汉钟精机, 中科仪.
- Valves: VAT vs 新莱.
- MFCs: Horiba, MKS, Brooks vs domestic.
- Robots/EFEM, heaters, sensors and gauges.

**Data to collect**
- Localization rates by category. (lead) A 36kr article of Jul 2026 says quartz and showerheads >10%, pumps 5–10%, ESCs, valves, O-rings and gauges below that, lithography parts weakest. Overall equipment localization was 30–35% in 2025 (CSIA/Digitimes). Verify and deepen with prospectuses (富创精密 Fortune Creation, 珂玛, 英杰, 恒运昌, 新莱, 江丰 parts business) and with NAURA, AMEC and Piotech supplier localization disclosures.
- Consumption rates: edge-ring and ESC lifetimes, RF generator MTBF, preventive-maintenance cycles, spares as a share of fab opex.
- Lam CSBG/AMAT AGS China aftermarket revenue.
- Stockpile evidence: China imports of HS 8486.90 (parts) and 8486 overall, 2022–2026; SMIC and Hua Hong inventory and prepayment disclosures; OEM comments on Chinese spares hoarding.

**Natural experiments**
- The Oct 2022 US-persons rule: US engineers left YMTC, CXMT and SMIC. What happened to uptime and output, and how fast did domestic substitution happen?
- Japan's 2023 and later controls on parts.

**Jurisdiction**: which parts are US vs Japanese vs European origin, i.e. which ones MATCH/FDPR could actually reach.

## Pair 2: China, keeping lithography running, plus process materials
**Installed base and service dependence**
- Installed base of ASML immersion DUV (NXT:1980i/2000i/2050i/2100i) and KrF/dry tools in China.
- Shipments 2023–2026 (ASML China revenue share was ~40–50% in 2024).
- ASML Installed Base Management revenue from China.

**What wears out and how often**
- Excimer laser chambers and light-source modules: Cymer (US-owned, ASML subsidiary) vs Gigaphoton (Japan). Pulse lifetimes, replacement intervals.
- Optics degradation, immersion hood, stage parts, reticle handling, the service-engineer model.

**Policy timeline**
- Dutch licensing of servicing and parts (Sept 2024, Jan 2025 changes).
- Reports of Aug 2026 on US pressure to bar ASML DUV sales and servicing (technews.tw, citing NL Times).
- MATCH status (NDAA?).

**Domestic substitutes**
- SMEE (SSA800-10W status).
- (lead) 上海宇量昇 Yuliangsheng: reportedly began limited immersion DUV production in Jul 2026, 5 units by end-2026, ~20 in 2027. VERIFY CAREFULLY.
- Huawei/SiCarrier 新凯来; the reported Shenzhen EUV prototype.
- Light sources: 科益虹源 RSLaser. Optics: 国望光学 / CIOMP 长春光机所. Stages: 华卓精科.

**Workarounds**
- Third-party service, ex-ASML engineers, gray-market parts, cannibalization of older tools.

**Process materials**
Priority goes to lithography and resist; the rest is lighter depth.
- ArF/ArFi/KrF photoresists: JSR, TOK, Shin-Etsu, Sumitomo, DuPont vs 彤程/北京科华, 南大光电, 晶瑞, 徐州博康. Localization rates and inventory practice (resist shelf life matters!).
- Mask blanks and pellicles (HOYA, AGC).
- CMP slurries and pads (Entegris/CMC, DuPont vs 安集, 鼎龙).
- Silicon wafers (SUMCO, Shin-Etsu vs 沪硅, 奕斯伟).
- Specialty gases and wet chemicals (note where China is already strong: targets 江丰, neon, NF3).
- Flag where the lever is Japanese rather than US.

## Pair 3: US/West, power and grid equipment for the data-center buildout
**Transformers**
- Large power transformers, GSUs, distribution transformers, HS 8504. (lead) Prosperous America says China's share of US 8504 imports fell from 27% in 2020 to 10% ($3.6B) in 2025, but Vietnam and Thailand show possible transshipment, and Wood Mackenzie counts >8,000 high-power transformers imported from China through Oct 2025, vs <1,500 in 2022. Resolve this tension.
- Lead times (2–4 years) and domestic capacity additions: Hitachi Energy, Siemens Energy, GE Vernova/Prolec, HD Hyundai, Hyosung, ERMCO, WEG, etc.

**Steel and sub-tier content**
- Grain-oriented electrical steel: Cleveland-Cliffs is the sole US producer; imports from Japan, Korea and China. Also amorphous cores.
- Sub-tier Chinese content inside "non-Chinese" equipment: cores, bushings, tap changers, copper.

**Other equipment**
- Switchgear and breakers (HS 8537; China 14% → 6% per lead), UPS, PDUs, busway.
- Batteries for UPS and BESS (HS 8507.60; China ~59–69%).
- Inverters: the FCC covered-list action of Jul 2026. Quinn's piece is in `_shared/transceivers_piece.pdf`; cite, don't redo.
- Gas turbines (not China-dependent, but the competing bottleneck).
- Cable, copper and aluminum.

**China's levers**
- MOFCOM's Oct 2025 controls on lithium battery and cathode/anode tech and graphite, and their suspension under the Nov 2025 truce (check the expiry, ~Nov 2026).

**Buffers**
- Utility spare-transformer programs (EEI STEP, Grid Assurance), hyperscaler pre-buys, backlog months.

**Framing question**
What fraction of 2026–2028 US data-center MW additions is gated by China-sourced inputs, vs other bottlenecks (interconnection queues, turbines, permitting)? Collect data on both.

## Pair 4: US/West, minerals and non-optical components
**Minerals**
Gallium, germanium (banned to the US since Dec 2024), antimony, tungsten, rare earths and NdFeB magnets including Dy/Tb (in HDDs, fans, pumps, chiller and cooling motors), graphite, indium, tantalum, high-purity quartz, silicon metal, fluorspar.
- (lead) Trivium ranks candidates for China's next controls: tungsten, REE, vanadium, magnesium, copper, indium, titanium, antimony, bismuth.

**Components for AI servers and data centers**
- PCBs and HDI boards (Chinese makers like 胜宏 Victory Giant and 沪电 WUS supply Nvidia boards).
- Copper-clad laminate, glass fiber and copper foil.
- ABF substrates (Ajinomoto, Unimicron, Ibiden).
- MLCCs and passive parts (Murata, Samsung, Yageo, plus Chinese plants and BaTiO3/nickel inputs).
- Server power supplies (Delta, Lite-On: Taiwanese firms with China plants).
- Liquid-cooling CDUs, pumps and fans; connectors and cables (Luxshare, Amphenol China plants).
- Rack assembly location. Transceivers are already covered: cite `_shared/transceivers_piece.pdf`, don't redo.

**China's levers**
- MOFCOM's Oct 2025 rules, including the 0.1% de minimis/extraterritorial rule (China's own FDPR analogue), and their suspension or expiry status.

**Stocks**
- DLA National Defense Stockpile holdings; reported company inventories; how long the April–June 2025 magnet shortage took to bite (Ford Explorer line, etc.).

**Substitution ramps**
- Magnets: MP Materials (DoD deal Jul 2025; 10X plant), Noveon, Vulcan Elements, eVAC, Lynas (Texas, Malaysia heavy-REE separation).
- Gallium recovery: Alcoa Australia/Japan JV.
- Germanium: Umicore, Teck.
- Antimony: Perpetua.
- Tungsten: Almonty.
- Component production shifting to Vietnam, Thailand, Mexico and Taiwan, and how much of that still relies on Chinese inputs.
