"""Writes research/FT196/claims_ft.csv (lane FT196, D-RS-FT-01): the claims read from the FT of 19 Dec 2025 (Olcott, "China boosts
AI chip output by upgrading older ASML machines"), captured as C-73b5fd5adc8e217c (a PDF of the archive.ph snapshot of 25 Dec 2025,
supplied by Quinn; never signed in). Short quotes only; the reader comments after the article are not evidence.
Run from the repository root: python research/FT196/make_claims_ft.py"""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CAP = "C-73b5fd5adc8e217c"
URL = "https://www.ft.com/content/d10398db-b8b4-40f3-8c6d-b340470f5f3c"
TITLE = ("Financial Times (Eleanor Olcott), China boosts AI chip output by upgrading older ASML machines (19 Dec 2025); read from "
         "the archive.ph snapshot of 25 Dec 2025 (https://archive.ph/20251225025203/" + URL + "), PDF supplied by Quinn")
NOTE = ("Lane FT196, D-RS-FT-01 / -02a. Graded C: the FT read directly, the facts from unnamed people familiar with the matter (or "
        "the journalist's summary, ASML's relayed statement, company figures); one report. The article runs over PDF pages 1-5. Supersedes nothing: the earlier relays (W3-061, RMK-036/037, Liberty Times, Cryptopolitan, "
        "CTS note 134) stay as they are. Never signed in; the paywall captures C-1624747772bd34c5, C-c9fdd79fdb1ebb40, "
        "C-dfa36c6a25d3f3e0 are untouched.")
COLS = ["claim_id", "quantity", "item", "value", "low", "high", "unit", "uncertainty_type", "as_of", "source_title", "url", "date",
        "page_or_figure", "quote", "quote_en", "source_type", "provenance", "grade", "derivation", "depends_on", "verifier_status",
        "verifier_notes", "supersedes", "notes", "capture_id"]

# (id, quantity, item, value, unit, page, quote, extra note)
ROWS = [
    ("FT196-001", "Chinese fabs have obtained secondary-market components that improve ASML DUV machines: an upgraded wafer stage, "
     "lenses and alignment sensors", "china.scanner.secondary_parts_upgrade", "", "qualitative", "PDF p.2",
     "Chinese fabs have obtained components on the secondary market",
     "People familiar with the techniques. No fab, tool count or share named. The FT names the NXT:1980i as the older tool Chinese fabs "
     "rely on, not as the tool upgraded (it writes 'ASML's DUVs'); the tie to the 1980i is our inference (D-RS-FT-02a)."),
    ("FT196-002", "The components are sourced overseas and shipped to China; third-party companies (not ASML) do the on-site "
     "engineering to upgrade existing DUV machines", "china.scanner.third_party_upgrade_engineering", "", "qualitative", "PDF p.3",
     "third-party companies provided on-site engineering to upgrade existing DUV machines",
     "Multiple people familiar with the arrangements. No count, rate or share. Our inference (D-RS-FT-02a), not the FT's words: the "
     "upgrades are stage, lens and alignment-sensor swaps and their set-up, the model's major-interruption class "
     "(svc.scanner_q1.setup.*), re-done by the third parties rather than ASML (ASML says it does not support such upgrades, FT196-006). "
     "ASML was then still allowed to service these customers' existing equipment (FT196-004), so this is not a record of set-up "
     "restored with the OEM absent."),
    ("FT196-003", "The component upgrades let the fabs mitigate some multi-patterning constraints (run-time, cost, yield) and raise "
     "output of AI and advanced smartphone chips", "china.scanner.upgrade_output_effect", "", "qualitative", "PDF p.3",
     "Component upgrades had enabled the fabs to mitigate some of these constraints and raise output of AI and advanced smartphone chips",
     "People familiar with the matter. Direction only; no magnitude."),
    ("FT196-004", "Under the current regime ASML may provide engineering support to service Chinese customers' existing equipment",
     "asml.china_service.permitted", "", "qualitative", "PDF p.2",
     "ASML is allowed to provide engineering support for Chinese customers to service their existing equipment",
     "The journalist's summary of the regime (no source named)."),
    ("FT196-005", "ASML is restricted from servicing upgrades to a Chinese DUV tool's overlay (positioning accuracy) and from changes "
     "that improve its throughput by more than 1 per cent", "asml.china_service.upgrade_limit_throughput", "1", "percent", "PDF p.3",
     "of the machines beyond 1 per cent",
     "The journalist's summary of the regime. The 1 per cent throughput limit is in the same sentence (beyond 1 per cent)."),
    ("FT196-006", "ASML's statement: it complies with applicable law and does not support system upgrades that raise performance "
     "beyond what is permitted", "asml.china_service.statement", "", "qualitative", "PDF p.3",
     "does not support system upgrades that allow customers to improve performance levels beyond what is permitted by law",
     "ASML's own words, relayed by the FT."),
    ("FT196-007", "SMIC and Huawei are among those using older ASML machines for 7nm lines; whether they secured further component "
     "upgrades is unclear", "china.scanner.upgrade_smic_huawei", "", "qualitative", "PDF p.2",
     "although it is unclear if they have secured further component upgrades", ""),
    ("FT196-008", "BIS had been probing ASML's support to Chinese customers and preparing stricter rules to stop some servicing "
     "support permitted now; unclear whether it proceeds after the trade truce", "us.bis.servicing_tightening", "", "qualitative",
     "PDF p.4",
     "had been preparing to make the rules stricter to stop it providing some servicing support permitted under the current rules",
     "Two people familiar with the agency's thinking. A proposal under consideration, not a rule."),
    ("FT196-009", "China's newest production lines run ASML's 2050i and 2100i (the FT's wording), which incorporate an upgraded stage mechanism; the Dutch "
     "government revoked both export licences in September 2024 after numerous units had been shipped and installed",
     "china.scanner.newest_lines_2050i_2100i", "", "qualitative", "PDF p.4", "stage mechanism",
     "Sidebar layout in the capture interleaves this passage with a recommended-article box; the short quote is from the 2050i / "
     "2100i sentence. No unit count."),
    ("FT196-010", "ASML China sales 2023 (FT's figure; cross-check only, ASML's annual report is the primary)",
     "asml.china_sales.2023", "7.2", "EUR bn", "PDF p.4", "In 2023, the company booked €7.2bn in China sales", "26 per cent of global revenue."),
    ("FT196-011", "ASML China sales 2024 (FT's figure; cross-check only, ASML's annual report is the primary)",
     "asml.china_sales.2024", "10.2", "EUR bn", "PDF p.4", "that figure climbed to €10.2bn", "36 per cent of total sales."),
]

STYPE = {"FT196-004": "news (journalist's summary)", "FT196-005": "news (journalist's summary)",
         "FT196-006": "company statement relayed by news", "FT196-010": "news relaying company-reported figures",
         "FT196-011": "news relaying company-reported figures"}  # D-RS-FT-02a item 5


def main():
    out = ROOT / "research/FT196/claims_ft.csv"
    with out.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        w.writeheader()
        for cid, qty, item, val, unit, page, quote, extra in ROWS:
            w.writerow({"claim_id": cid, "quantity": qty, "item": item, "value": val, "unit": unit, "uncertainty_type": "point",
                        "as_of": "2025-12-19", "source_title": TITLE, "url": URL, "date": "2025-12-19", "page_or_figure": page,
                        "quote": quote, "source_type": STYPE.get(cid, "news (anonymous sources)"), "provenance": "independent", "grade": "C",
                        "verifier_status": "unverified", "notes": (extra + " " + NOTE).strip(), "capture_id": CAP})
    print(out, len(ROWS))


if __name__ == "__main__":
    main()
