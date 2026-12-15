# Orchestrator notes for rounds 2+

1. **Search budget.** WebSearch is capped at ~200 calls per batch, shared across agents. Round 1 ran out. From now on, pairs run two at a time, and each agent should use **at most ~45 WebSearch calls per round**. Lean on WebFetch for primary documents (filings, prospectuses, government PDFs, DataWeb/Comtrade pages) once you have URLs.

2. **The scenario definition matters.** Round 1 established the following:
   - The revised MATCH text (Reuters, Apr 16, 2026) still requires servicing licenses, but drops the *policy of denial*.
   - The NDAA vehicle reportedly failed on Jul 14, 2026.
   - The broad etch provision was dropped (NL Times).

   Analysis should cover the **hypothetical Quinn is testing**: full enforcement, meaning a denial of new tools, servicing and parts to Chinese advanced fabs by the US, the Netherlands and Japan, plus broad Chinese retaliation. Log the actual policy status as `policy` rows, but don't let it narrow the data search.

3. **Cross-pair facts to reuse (don't re-research):**
   - The Oct 2025 MOFCOM package, including Decision 58 (batteries) and the 0.1% de minimis rule, is suspended until **Nov 10, 2026**.
   - The suspension of China's Ga/Ge/Sb ban to the US runs to **Nov 27, 2026**.
   - The April 2025 Dy/Tb controls remain in force.
   - Whether the truce has been extended is unconfirmed. Pair 4 owns resolving this.
   - US EO 14421 (Aug 26, 2026) lets DOE bar Chinese bulk-power gear; rules are due Dec 24, 2026. The FCC inverter listing is Jul 2026.
   - CTS (Brown and Khan, Sep 2026): about 343 ASML immersion tools at Chinese-owned fabs.

3b. **Update after round 2:**
   - MOFCOM's Sep 28, 2026 read-out (P4A-036) says the truce suspension is extended to **Jan 10, 2027**. Whether it covers the Ga/Ge/Sb ban to the US is unconfirmed.
   - MP Materials and USA Rare Earth have been on China's export-control list since Jun 22, 2026.
   - China has a helium export ban (MOFCOM Ann. 29); relevant to Pairs 1 and 2.
   - The revised MATCH text drops the denial policy for servicing.
   - From round 3 on, each agent gets about **24 WebSearch calls per round**. Spend them on the search list you wrote in your notes.

4. **Priority gaps by pair:**
   - **Pair 1:** consumption and lifetime data (edge rings, ESCs, RF MTBF, preventive-maintenance cycles); spares inventory in SMIC and Hua Hong filings; Comtrade data by origin for parts HS codes; prospectuses for pumps, valves and MFCs; whether Japan's controls cover parts.
   - **Pair 2:** the cadence of light-source consumables; the Cymer vs Gigaphoton split; whether RSLaser could retrofit; the YMTC natural experiment; masks, pellicles, CMP, wafers and gases; primary filings for resist makers.
   - **Pair 3:** USITC DataWeb by-country for 850423/850422/8537 (units and value); Mexico's GOES imports by origin; spare-transformer stocks; battery demand from data centers vs US cell capacity; any attribution of data-center MW delays to specific causes.
   - **Pair 4:** MLCCs and passives, server PSUs, cooling, connectors, server and rack assembly by origin; magnet tonnage in data-center equipment; DLA stockpile holdings; substitution ramp status; **truce extension status**.
