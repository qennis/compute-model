"""F2 claims (docs/templates/claims_template.csv form, plus capture_id for ingest's capture mode). Not ingested; every row is
'unverified' until an other-model verifier re-opens it. Every quote is checked here as a substring of the evkit-extracted text of
its capture (whitespace-normalised), written by _scratch/F2/dump.py to _scratch/F2/_text/<capture_id>.txt.
Run from the repo root: .venv-uv/bin/python -I docs/writeup/v3/tonight/v2/F2/build_claims.py
"""
from __future__ import annotations

import csv
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TEXT = HERE.parent / "_scratch" / "F2" / "_text"
COLS = ("claim_id,quantity,item,value,low,high,unit,uncertainty_type,as_of,source_title,url,date,page_or_figure,quote,quote_en,source_type,"
        "provenance,grade,derivation,depends_on,verifier_status,verifier_notes,supersedes,notes,capture_id,corpus_sha256").split(",")
rows: list[dict] = []


def add(**k):
    k.setdefault("verifier_status", "unverified")
    rows.append({c: k.get(c, "") for c in COLS})


R_HK = ("Reuters via AJOT, 'Exclusive: Nvidia chips pile up in Hong Kong as China withholds import approval'",
        "https://www.ajot.com/news/exclusive-nvidia-chips-pile-up-in-hong-kong-as-china-withholds-import-approval", "2026-11-05", "C-ec5ea0677e115917")
R_TRUCE = ("Reuters via AJOT, 'China extends US trade truce by two months'", "https://www.ajot.com/news/china-extends-us-trade-truce-by-two-months",
           "2026-11-09", "C-57f6a5750c40343a")
NV10Q = ("NVIDIA Corp., Form 10-Q for the quarter ended 26 Jul 2026", "https://www.sec.gov/Archives/edgar/data/1045810/000104581026000075/nvda-20260726.htm",
         "2026-08-26", "C-b3ab1d0507952026")
ENG = ("Reuters via Engineering News, 'China says US trade truce extension creates space to advance talks'",
       "https://www.engineeringnews.co.za/article/china-says-us-trade-truce-extension-creates-space-to-advance-talks-2026-09-28", "2026-09-28", "C-6c123d812afa512a")
KT13 = ("Reuters via The Korea Times, 'China's access to Nvidia chips in doubt as curbs gain traction in US Congress'",
        "https://www.koreatimes.co.kr/world/20261113/chinas-access-to-nvidia-chips-in-doubt-as-curbs-gain-traction-in-us-congress", "2026-11-13", "C-96f320677f1c6f00")
KT10 = ("SCMP via The Korea Times, 'Nvidia scandal may test fragile US-China truce, experts say'",
        "https://www.koreatimes.co.kr/world/20261110/nvidia-scandal-may-test-fragile-us-china-truce-experts-say", "2026-11-10", "C-d013a6d0ca5d0ff8")
AJ = ("Al Jazeera (with AP, Reuters), 'China says US \"fabricating\" Nvidia spy claims to justify tech \"blockade\"'",
      "https://www.aljazeera.com/news/2026/11/12/china-says-us-fabricating-nvidia-spy-claims-to-justify-tech-blockade", "2026-11-12", "C-897878a3d85e738e")
CNBC = ("CNBC, 'How the Jensen Huang affair changes the outlook for U.S.-China relations'", "https://www.cnbc.com/2026/11/13/jensen-huang-nvidia-us-china-relations.html",
        "2026-11-13", "C-d74eca3ea5ec4b90")
AOL = ("NBC News via AOL, 'Howard Lutnick agrees to testify as bipartisan pressure grows over Nvidia scandal'",
       "https://www.aol.com/articles/howard-lutnick-agrees-testify-bipartisan-024527000.html", "2026-11-13", "C-1b4440c2b5c400cb")
NAT = ("The National, 'Howard Lutnick under scrutiny as Nvidia crisis widens'", "https://www.thenationalnews.com/news/us/2026/11/13/howard-lutnick-under-scrutiny-as-nvidia-crisis-widens/",
       "2026-11-13", "C-e638ce0e051f90a2")
MOF = ("MOFCOM, 商务部新闻发言人就美众议院外交事务委员会通过MATCH等法案答记者问", "https://www.mofcom.gov.cn/xwfb/xwfyrth/art/2026/art_17f1a09c85b1478c95f5e8c29b146cae.html",
       "2026-04-25", "C-86dec3a31a19ae46")

Q = [
    # (id, quantity, item, value, low, high, unit, unc, as_of, src tuple, locator, quote, quote_en, source_type, prov, grade, notes)
    ("F2-001", "H200 chips held in Hong Kong awaiting Beijing's import approval", "H200 stock (X25)", 600000, "", "", "chips", "point (reported, about)",
     "2026-11-05", R_HK, "para 1",
     "About 600,000 of Nvidia's advanced artificial intelligence chips are stored in Hong Kong awaiting shipment to mainland China, two people familiar with the matter said",
     "", "news (wire)", "independent", "C", "Two anonymous sources, one wire; relayed by DCD and others, no second independent report found. Owner of the stock (Nvidia, distributors or buyers) not stated."),
    ("F2-002", "H200 obtained by each of several major Chinese internet firms in recent months", "H200 stock (X25)", 10000, "", "", "chips per firm", "point (reported, about)",
     "2026-11-05", R_HK, "body",
     "Several major Chinese internet companies have each obtained about 10,000 H200 chips in the past few months, one of the people said.",
     "", "news (wire)", "independent", "C", "One anonymous source. Matches the FT figure already held (Q6-2-003)."),
    ("F2-003", "Beijing's total H200 approvals as reported by The Information (Jul 2026)", "H200 stock (X25)", "", "", 200000, "chips", "upper bound (reported)",
     "2026-07", R_HK, "body",
     "It reported that total approvals could amount to fewer than 200,000 chips and that Beijing wanted firms to prioritise Chinese processors for inference",
     "", "news (wire) relaying The Information", "independent", "C", "Relay of a relay. Contrast Q6-2-032 (Jan 2026: more than 400,000 approved for three firms, C)."),
    ("F2-004", "Grey-market price of an eight-card H200 server in mainland China, end Oct 2026", "H200 stock (X25)", 6000000, "", "", "CNY per server", "lower bound (reported)",
     "2026-10", R_HK, "body",
     "An eight-card H200 server was offered for more than 6 million yuan ($900,000) in mainland China by the end of October, about three times its price a year earlier",
     "", "news (wire)", "independent", "C", "One source. Shows demand unmet by the licensed channel."),
    ("F2-005", "Nvidia: licensed H200 sales restricted by the PRC; charge and share of Data Center revenue", "H200 stock (X25)", 0.4, "", "", "USD bn (charge)", "point",
     "2026-07-26", NV10Q, "Item 1A / MD&A (China export controls)",
     "we have made a fraction of the allowed shipments under the USG’s H200 licensing program. Those shipments account for less than 1% of Data Center revenue in our most recent quarter.",
     "", "SEC filing (10-Q)", "official", "A", "Same paragraph: 'such sales were restricted by the PRC government' and the $0.4bn charge 'for excess inventory and purchase obligations'. The Q3 FY27 10-Q was not out on 13 Nov."),
    ("F2-006", "Nvidia: H200 under the licence carry a 25% tariff after US inspection", "H200 stock (X25)", 0.25, "", "", "share", "point",
     "2026-07-26", NV10Q, "Item 1A / MD&A",
     "any H200s shipped under the new licensing program are subject to a 25% tariff upon importation into the United States",
     "", "SEC filing (10-Q)", "official", "A", ""),
    ("F2-007", "China extends suspension of UEL and export-control-list measures on US firms to 10 Jan 2027", "Jan 2027 cliff (X20)", "", "", "", "date", "qualitative",
     "2026-11-09", R_TRUCE, "bullets",
     "Measures affecting 11 US firms on China's unreliable entities list and 16 on its export control list will remain suspended through to January 10, 2027, the commerce ministry said",
     "", "news (wire)", "independent", "B", "Same article: 24% tariff suspension two months; critical-minerals waivers, port fees to 10 Jan 2027; Xi-Trump third meeting at APEC 'next week'."),
    ("F2-008", "China extends suspension of sanctions on five US units of Hanwha Ocean by two months", "Jan 2027 cliff (X20)", 2, "", "", "months", "point",
     "2026-11-09", R_TRUCE, "bullets",
     "The Chinese commerce ministry further said it would also extend the suspension of sanctions on five US-linked units of Hanwha Ocean by two months",
     "", "news (wire)", "independent", "B", "Two months from 10 Nov 2026 is about 10 Jan 2027 (our arithmetic). Confirmed by Xinhua (F2-009)."),
    ("F2-009", "MOFCOM: Hanwha suspension extended to implement the consultations' consensus", "Jan 2027 cliff (X20)", "", "", "", "text", "qualitative",
     "2026-11-09", ("Xinhua via Belt and Road Portal, 'China extends suspension of countermeasures against Hanwha Ocean's five U.S.-linked subsidiaries'",
                    "https://eng.yidaiyilu.gov.cn/p/0H4BDA7C.html", "2026-11-10", "C-32a0906458ced7d3"), "para 1-2",
     "China's commerce ministry announced on Monday that it will continue to suspend countermeasures against five U.S.-linked subsidiaries of the Republic of Korea's Hanwha Ocean for another two months, starting Tuesday.",
     "", "state news agency on a government portal", "official", "B", "Closes RETALIATION_MAP's open Hanwha item: extended, not lapsed."),
    ("F2-010", "MOFCOM: November extensions implement the eighth round's consensus", "Jan 2027 cliff (X20)", "", "", "", "text", "qualitative",
     "2026-11-09", ("China Daily HK, 'China to extend suspension of measures against unreliable US entities'", "https://www.chinadailyhk.com/article/642452", "2026-11-09", "C-5ea1543d14473885"), "para 3",
     "A ministry spokesperson said these extensions are intended to implement the consensus reached during the eighth round of China-US economic and trade consultations, held in New York and Washington, DC, in September.",
     "", "state media", "official", "B", ""),
    ("F2-011", "Trade council: first task a reciprocal tariff cut on $30bn of products; agriculture working group", "truce working group", 30, "", "", "USD bn", "point",
     "2026-09-28", ENG, "paras 4 and 10",
     "Both countries will set up an agriculture working group under the trade council, which will hold its first meeting before the year ends to discuss two-way market access and regulation for agricultural products, China's commerce ministry said.",
     "", "news (wire)", "independent", "B", "Same article: 'reciprocal tariff cut on $30-billion of products'; AI incident channel with a follow-up dialogue 'by the end of November'. investinglive (C-5b6ad0b7160a08bd) writes '300 billion', probably an error; Reuters' $30bn (and AJOT's '$60-billion package' of reciprocal cuts) used. No working group on export controls is reported."),
    ("F2-012", "AI incident channel; follow-up dialogue by end of November 2026", "truce working group", "", "", "", "text", "qualitative",
     "2026-09-28", ENG, "AI section",
     "On artificial intelligence, both sides have agreed on a communication channel for incidents and will hold a follow-up dialogue by the end of November.",
     "", "news (wire)", "independent", "B", ""),
    ("F2-013", "MOFCOM on MATCH (25 Apr 2026): will take necessary measures if enacted", "MOFCOM statements on MATCH/RASA", "", "", "", "text", "qualitative",
     "2026-04-25", MOF, "answer",
     "相关法案如最终出台，将严重破坏国际经贸秩序，严重冲击全球半导体产业链供应链稳定。中方将密切关注相关立法进程，认真评估对中方利益的影响，并将坚决采取必要措施，坚定维护中国企业合法正当权益。",
     "If the bills are finally enacted, they will seriously damage the international economic and trade order and seriously disrupt the stability of global semiconductor supply chains. China will follow the legislative process closely, assess the impact on Chinese interests carefully, and will resolutely take necessary measures to firmly safeguard the legitimate rights and interests of Chinese enterprises.",
     "government website (spokesperson Q&A)", "official", "A", "The latest MOFCOM text on MATCH found. It ties nothing to the truce. RA1-K18 holds the Reuters relay."),
    ("F2-014", "Foreign ministry on MATCH on the eve of the May 2026 Beijing summit", "MOFCOM statements on MATCH/RASA", "", "", "", "text", "qualitative",
     "2026-05", ("The Next Web, 'China sharpens criticism of US chip-equipment bill as Trump arrives in Beijing'", "https://thenextweb.com/news/china-match-act-chip-bill-beijing-summit", "2026-05", "C-6bf87729b63fb235"), "para 2",
     "The Chinese foreign ministry said the bill, the MATCH Act now moving through Congress, was further evidence of what spokesperson Lin Jian has repeatedly called Washington’s “overstretching of the concept of national security”",
     "", "news", "independent", "C", "Secondary; the foreign ministry transcript was not captured."),
    ("F2-015", "USTR Greer: chip export controls not discussed at the May 2026 summit", "MOFCOM statements on MATCH/RASA", "", "", "", "text", "qualitative",
     "2026-05", ("The Next Web, 'Chip export controls were not a major topic in Beijing, US Trade Rep Greer says'", "https://thenextweb.com/news/greer-chip-export-controls-not-major-china-talks", "2026-05", "C-d46471005976ceff"), "para 2",
     "“We did not talk about chip export controls at the meeting.”",
     "", "news relaying Bloomberg TV", "independent", "C", "Same article: Greer called allowing H200 imports a 'sovereign decision' for China."),
    ("F2-016", "Chinese embassy: 'firmly reject' chip bills in the NDAA (Jul 2026)", "MOFCOM statements on MATCH/RASA", "", "", "", "text", "qualitative",
     "2026-07-18", ("AI Weekly relaying SCMP, 'Beijing rejects US NDAA push to codify three chip export bills'", "https://aiweekly.co/alerts/beijing-rejects-us-ndaa-push-to-codify-three-chip-export-bills", "2026-07-18", "C-c0f1eea8ad8266e9"), "TL;DR",
     "Chinese embassy spokesperson Liu Chang said Beijing 'firmly reject[s] inserting negative content about China into the draft legislation.'",
     "", "aggregator relaying SCMP", "independent", "C", "The embassy, not MOFCOM. No threat to the truce in the quote."),
    ("F2-017", "Foreign ministry (12 Nov 2026): spy narrative a pretext for a technological blockade; willing to implement the leaders' consensus", "MOFCOM statements on MATCH/RASA", "", "", "", "text", "qualitative",
     "2026-11-12", AJ, "paras 1-3",
     "Mao said that China’s scientific and technological progress was driven by independent innovation and open cooperation, adding that Beijing was willing to work with the US to implement a consensus reached by their two heads of state.",
     "", "news (with wires)", "independent", "B", "The nearest thing found to a statement tying the truce to new US chip measures: it pairs the 'blockade' complaint with continued commitment to the consensus. No MOFCOM statement since May ties the truce to MATCH or RASA."),
    ("F2-018", "Trump-Xi at APEC Shenzhen 18-19 Nov; analyst: truce likely kept", "Jan 2027 cliff (X20)", "", "", "", "text", "qualitative",
     "2026-11-13", CNBC, "body",
     "\"So when Trump and Xi meet next week in Shenzhen they will probably agree to keep the uneasy U.S.-China truce going,\" Kroeber said.",
     "", "news", "independent", "B", "Same article: Kroeber warns Beijing 'could cut off supplies of rare earths or chipmaking materials' if the US moved with the MATCH Act or the Affiliates Rule (analyst view, D for the forecast). Also: Democrats swept the 3 Nov midterms."),
    ("F2-019", "A further Trump-Xi meeting expected in December at the G20 in Miami", "Jan 2027 cliff (X20)", "", "", "", "text", "qualitative",
     "2026-11-10", KT10, "body",
     "Mazzocco was referring to another Trump-Xi meeting expected in December on the sidelines of the Group of 20 (G20) summit in Miami.",
     "", "news (SCMP relay)", "independent", "B", "So two leader meetings fall before the 10 Jan cliff: Shenzhen (18-19 Nov) and Miami (December, expected)."),
    ("F2-020", "White House officials discussing whether Lutnick should be pushed out", "Lutnick", "", "", "", "text", "qualitative",
     "2026-11-13", KT13, "body",
     "And senior White House officials were discussing whether Commerce Secretary Howard Lutnick should be pushed out, two people familiar with the situation said",
     "", "news (wire)", "independent", "B", "Anonymous (two sources), on a wire."),
    ("F2-021", "Lutnick agrees to testify; Senate Banking asks for 10 Dec", "Lutnick", "", "", "", "date", "qualitative",
     "2026-11-13", AOL, "paras 1-4",
     "In the letters, Scott asked that Huang and Lutnick voluntarily appear before the Senate Banking Committee to testify on Dec. 3 and Dec. 10, respectively.",
     "", "news", "independent", "B", "Same article: Lutnick's spokesperson: he 'has proactively agreed to appear voluntarily'."),
    ("F2-022", "White House: 'complete confidence' in Lutnick", "Lutnick", "", "", "", "text", "qualitative",
     "2026-11-13", NAT, "para 4",
     "A White House official said Mr Trump “maintains complete confidence in the Secretary and his ability to carry out the position as the most transformative Commerce Secretary in modern history”.",
     "", "news", "independent", "B", ""),
    ("F2-023", "Last Entity List addition: October 2025", "Lutnick", "", "", "", "date", "qualitative",
     "2026-11-13", NAT, "body",
     "The Commerce Department last added a company to its trade restriction list, known as its Entity List, in October 2025.",
     "", "news", "independent", "B", "Over a year without additions while the truce held: the executive's quiet concession (X17)."),
    ("F2-024", "Chinese AI firms trying to rent overseas capacity ahead of tighter remote-access rules", "RASA front-running", "", "", "", "text", "qualitative",
     "2026-11-13", KT13, "body",
     "Reuters reported that Chinese AI companies are trying to rent Nvidia-powered computing capacity outside China because they are worried the Jensen Huang allegations could spur Washington to tighten restrictions on their ability to access the company's chips remotely.",
     "", "news (wire)", "independent", "B", "For R1/R2 (rental): a pull-forward before any rule."),
    ("F2-025", "Not a single H200 sold to Chinese firms as of mid-May 2026", "H200 stock (X25)", 0, "", "", "chips", "point (reported)",
     "2026-05", ("Brookings, 'Ball game's over: the US is out of the AI chip market in China'", "https://www.brookings.edu/articles/ball-games-over-the-us-is-out-of-the-ai-chip-market-in-china/", "2026", "C-7d66fa0a0e34fb44"), "para 1",
     "because of Beijing’s continuing objections, as of mid-May not a single H200 chip had been sold to Chinese companies",
     "", "think-tank commentary", "independent", "C", "Commentary relaying NYT. Consistent with the 10-Q (sales began in the Jul quarter, under 1% of DC revenue)."),
    ("F2-026", "China met 58% of its Phase One purchase commitments (2020-21)", "deal precedents", 58, "", "", "percent", "point",
     "2022", ("PIIE (Bown), 'China bought none of the extra $200 billion of US exports in Trump's trade deal'", "https://www.piie.com/blogs/realtime-economics/china-bought-none-extra-200-billion-us-exports-trumps-trade-deal", "2022", "C-991ac76c0e714f75"), "body",
     "Ultimately, China bought only 58 percent of the US exports it committed to purchase over 2020–21.",
     "", "think tank analysis of official trade data", "independent", "B", "Precedent: Chinese purchase commitments in a deal are revocable in practice."),
    ("F2-027", "Democrats won both chambers in the 3 Nov 2026 midterms", "Jan 2027 cliff (X28)", "", "", "", "text", "qualitative",
     "2026-11-13", NAT, "body",
     "Democrats were already expected to place greater scrutiny on Mr Lutnick's tenure after they won both chambers of Congress during last week's US midterm elections.",
     "", "news", "independent", "B", "New Congress sits 3 Jan 2027, a week before the truce cliff."),
    ("F2-028", "BIS Affiliates rule suspension extended to 10 Jan 2027; it and China's rare-earth rule could both take effect in January", "Jan 2027 cliff (X20)", "", "", "", "date", "qualitative",
     "2026-11", ("Reed Smith, 'BIS further suspends Affiliates Rule until January 2027'", "https://www.reedsmith.com/our-insights/blogs/trade-compliance-resource-hub/5272/bis-further-suspends-affiliates-rule-until-january-2027/", "2026-11", "C-fa359696e3f6872e"), "paras 1 and 3",
     "But both the global implementation of China’s sweeping rare earth export controls and the Affiliates Rule could go into effect in January if the parties cannot reach a permanent bilateral agreement.",
     "", "law-firm note", "independent", "B", "FR doc 2026-22793 (cited by Squire Patton Boggs) not captured: federalregister.gov robots blocks the tool's path. Grade B for the date (several law firms agree), A once the FR text is captured."),
]
for cid, q, item, v, lo, hi, unit, unc, asof, src, loc, quote, qen, st, prov, g, notes in Q:
    title, url, dt, cap = src
    add(claim_id=cid, quantity=q, item=item, value=v, low=lo, high=hi, unit=unit, uncertainty_type=unc, as_of=asof, source_title=title, url=url,
        date=dt, page_or_figure=loc, quote=quote, quote_en=qen, source_type=st, provenance=prov, grade=g, notes=notes, capture_id=cap)

# ---- derivations (arithmetic on the claims above and the canonical run's drawn rows; h200_units.py) ----
DER = [
    ("F2-D01", "600,000 H200 in quarters of China's 2027Q1 domestic AI chip output", "H200 stock (X25)", 2.0, 1.3, 2.3, "quarters of 2027Q1 output",
     "0.6M H100e (1 H200 = 1 H100e on the model's dense-FP8 basis, RCC-024) / nonfab.x_unit_mh100e 0.30 = 2.0; on the drawn conv.output_mh100e_q (5-95%: 0.26-0.45) 1.3-2.3 (h200_units_by_draw.csv)",
     "F2-001; nonfab.x_unit_mh100e; conv.output_mh100e_q", "C", "Memory-bound inference basis (HBM bandwidth 4.8 vs 3.35 TB/s) would be about 1.4x higher: 2.9 quarters."),
    ("F2-D02", "600,000 H200 as a share of the frontier-usable stock at 2027Q1 (T2k)", "H200 stock (X25)", 0.15, 0.10, 0.23, "share",
     "0.6M x nonfab.licensed.fu_share.T2k / (conv.fu.N_Z0_quarters.T2k x 0.30), per draw of run p6-423ef162465e: median 0.147, 5-95% 0.098-0.232",
     "F2-001; conv.fu.N_Z0_quarters.T2k; nonfab.licensed.fu_share.T2k", "C", "On the drawn output row instead of 0.30: 0.13 (0.08-0.21). Assumes the Hong Kong chips are not already in the stock rows (Epoch/IDC count installed chips)."),
    ("F2-D03", "600,000 H200 against the US licensed cap nonfab.licensed.cap", "H200 stock (X25)", 0.74, 0.63, 1.0, "share of cap",
     "0.6M H100e / nonfab.licensed.cap drawn (median 0.81M, 5-95% 0.60-0.95)", "F2-001; nonfab.licensed.cap", "C",
     "The stock fits under the existing cap in about 95% of draws: releasing it needs Beijing's approval, not a US concession."),
    ("F2-D04", "Quarters for the model's fill-state flow to deliver 600,000 H200", "H200 stock (X25)", 5.0, 3.0, 9.9, "quarters",
     "2.0x / nonfab.licensed.share_fill drawn (median 0.40x, 5-95% 0.20-0.66)", "F2-D01; nonfab.licensed.share_fill", "C", ""),
    ("F2-D05", "Two-year addition from concession.licensed_add_fill at its high (0.4x a quarter, 4-quarter ramp)", "deal case (M8)", 0.78, "", "", "M H100e",
     "0.4 x (0.25+0.5+0.75+1 + 4) x 0.30 = 0.78M H100e by the end of year 2; 0.30M in year 1. Under licensed_cap all the cap (x (1 + concession.cap_rise)) binds first, at about 0.95M (0.69-1.17) cumulative",
     "concession.licensed_add_fill; concession.cap_rise; nonfab.licensed.cap", "C", "Ration state: add_ration high 0.07 gives 0.14M by year 2, under a quarter of the stock."),
    ("F2-D06", "Probability that a US-China deal leads Beijing to release most of the Hong Kong H200 stock within a year", "deal case (M8)", "", 0.2, 0.6, "probability",
     "Judgement: Beijing let in about 10,000 per large firm (F2-002) and signalled under 200,000 (F2-003) while holding a 400,000 approval from January (Q6-2-032); its stated aim is domestic substitution (Q6-2-005, F2-001). Two easings in 2025-26 drew self-denial, not purchases (RA1 finding 4)",
     "F2-001; F2-002; F2-003; Q6-2-032; RA1 finding 4", "D", "A deal is necessary, not sufficient. Upper end if a deal also loosens Blackwell-class licences that make H200 less attractive to refuse."),
]
for cid, q, item, v, lo, hi, unit, der, dep, g, notes in DER:
    add(claim_id=cid, quantity=q, item=item, value=v, low=lo, high=hi, unit=unit, uncertainty_type="derived range" if g != "D" else "judgement",
        as_of="2026-11-13", source_type="derivation", provenance="", grade=g, derivation=der, depends_on=dep, notes=notes)


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


bad = 0
for r in rows:
    if not r["quote"]:
        continue
    t = TEXT / f"{r['capture_id']}.txt"
    if not t.exists() or norm(r["quote"]) not in norm(t.read_text()):
        print("QUOTE NOT FOUND", r["claim_id"], r["capture_id"]); bad += 1
with open(HERE / "claims.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=COLS); w.writeheader(); w.writerows(rows)
print(f"{len(rows)} claims written, {bad} quote failures")
sys.exit(1 if bad else 0)
