"""PILZ merge, mirror lane: claims file for the US / West large-cluster share (share of installed H100e in clusters of >= 2,000
accelerators owned or rented by organisations that train or serve frontier-class models). Each quote is checked against the text of
its capture before writing: captures in ~/match_comms/to_mini/captures_2026-12-18_pilz_merge/mirror (MANIFEST.csv: url, file, sha256,
retrieved) and, for the reused Epoch 'Frontier labs' piece, ~/match_comms/to_mini/captures_2026-12-17_pilz/allcompute.
Rows computed from a captured CSV (grade C, source_type 'dataset computation') carry no quote; their derivation names the script
(epoch_us_clusters.py) and output table. Judgement rows (grade D) carry no URL or quote and name what they rest on in depends_on.
usage: python -I mk_claims_mirror.py TXT_DIR OUT_CSV  (TXT_DIR: the captures' extracted text, <file stem>.txt: html2txt.py for HTML,
pdftotext -layout for PDF)"""

import csv
import hashlib
import re
import sys
import unicodedata
from pathlib import Path

CAP = Path.home() / "match_comms/to_mini/captures_2026-12-18_pilz_merge/mirror"
CAP_AC = Path.home() / "match_comms/to_mini/captures_2026-12-17_pilz/allcompute"
COLS = "claim_id,quantity,item,value,low,high,unit,uncertainty_type,as_of,source_title,url,date,page_or_figure,quote,quote_en,source_type,provenance,grade,derivation,depends_on,verifier_status,verifier_notes,supersedes,notes".split(",")

GC = ("epoch_gpu_clusters_page", "Epoch AI, Data on GPU clusters (formerly AI supercomputers), data page (deprecated; updated 13 Mar 2026)", "2026-03-13")
GCD = ("gpu_clusters", "Epoch AI, gpu_clusters.csv (deprecated GPU clusters dataset, updated 13 Mar 2026)", "2026-03-13")
DC = ("epoch_data_centers_page", "Epoch AI, Data on AI data centers (Frontier data centers hub), data page and FAQ (updated 14 Dec 2026)", "2026-12-14")
DCD = ("data_center_timelines", "Epoch AI, data_center_timelines.csv and data_centers.csv (AI data centers hub, updated 14 Dec 2026)", "2026-12-14")
OW = ("epoch_ai_chip_owners_page", "Epoch AI, Data on AI chip owners, data page and FAQ (updated 12 May 2026)", "2026-05-12")
OWD = ("ai_chip_owners_cumulative_by_designer", "Epoch AI, ai_chip_owners_cumulative_by_designer.csv (AI chip owners hub, updated 12 May 2026)", "2026-05-12")
FL = ("epoch_frontier_labs_dont_use_most_compute", "Frontier labs don't use most AI compute (yet) (Josh You, Epoch AI Gradient Updates, 20 May 2026)", "2026-05-20")
NV25 = ("nvidia_q4fy25_cfo_commentary", "NVIDIA, CFO Commentary on Fourth Quarter and Fiscal 2025 Results", "2025-02-26")
NV26 = ("nvidia_q4fy26_cfo_commentary", "NVIDIA, CFO Commentary on Fourth Quarter and Fiscal 2026 Results", "2026-02-25")
META = ("meta_24k_gpu_clusters_2024-03-12", "Building Meta's GenAI Infrastructure (Engineering at Meta, 12 Mar 2024)", "2024-03-12")
MS = ("microsoft_fairwater_2025-09-18", "Inside the world's most powerful AI datacenter (Brad Smith / Microsoft On the Issues blog, 18 Sep 2025)", "2025-09-18")
AWS = ("aws_rainier_2025", "AWS activates Project Rainier (About Amazon, published 24 Jun 2025, updated 29 Oct 2025)", "2025-10-29")
CW = ("coreweave_10k_2025", "CoreWeave, Inc., Annual Report on Form 10-K for fiscal year 2025", "2026-02-27")
J = (None, "Lane judgement (mirror lane, this file)", "2026-12-18")

ES = "epoch_us_clusters.py -> epoch_us_clusters.csv"
# (id, src, quantity, item, value, low, high, unit, unc, grade, source_type, locator, quote, derivation, depends_on, notes)
ROWS = [
    ("PZMR-001", GC, "Epoch GPU clusters dataset covers an estimated 10-20% of global aggregate GPU cluster performance (March 2025)", "US large-cluster share / coverage of the GPU clusters dataset", "0.15", "0.1", "0.2", "share", "stated range", "B", "research organisation dataset documentation", "Disclaimer paragraph",
     "Our dataset covers an estimated 10–20% of existing global aggregate GPU cluster performance as of March 2025.", "", "",
     "Same caveat as evidence row Q4-2-003 (source S-f4c65d999e), re-captured. Within-dataset shares (PZMR-003/004) are therefore an upper bound: the dataset targets large, publicly reported clusters."),
    ("PZMR-002", GC, "Epoch believes the GPU clusters dataset's overall distribution is broadly representative despite uneven coverage", "US large-cluster share / representativeness of the GPU clusters dataset", "", "", "", "", "qualitative", "B", "research organisation dataset documentation", "Disclaimer paragraph",
     "While coverage varies across companies, sectors, and hardware types due to uneven reporting, we believe the overall distribution remains broadly representative.", "", "",
     "Read as representative across countries/companies (supports PZMR-005, the US share of dataset H100e), not across cluster sizes: a cluster-size sample is selected on size."),
    ("PZMR-003", GCD, "Epoch GPU clusters, US, existing clusters by year-end: H100e in clusters of >= 2,000 chips and within-dataset share", "US large-cluster share / within-dataset share (upper bound)", "0.979", "0.979", "0.984", "share", "derived", "C", "dataset computation", "gpu_clusters.csv, Country = United States of America, year-end 2024 (value) and 2025 (high)",
     "", f"{ES}: US, all owners: end-2024 728,783 of 744,332 H100e in >=2k-chip clusters (55 of 102 clusters), end-2025 914,659 of 929,184 (58 of 104); Sector=Private only: 0.983 / 0.988. Superseded phases dropped (Colossus 1->2->3). Size by chip count (no >=2k row needed the H100e fallback).", "PZMR-001",
     "Dataset is Existing-only (deprecated, no Planned rows); last first-operational date 2025-07-22, so 2025 is a partial year. Two US rows undated (12,000 H100e) excluded."),
    ("PZMR-004", GCD, "Epoch GPU clusters, West (US + allies), existing clusters by year-end: within-dataset share in >= 2,000-chip clusters; allies alone", "West large-cluster share / within-dataset share (upper bound)", "0.955", "0.955", "0.965", "share", "derived", "C", "dataset computation", "gpu_clusters.csv, US + allied countries (list in script), year-end 2024 and 2025",
     "", f"{ES}: West end-2024 804,040 of 841,675 H100e (0.955), end-2025 1,044,997 of 1,082,728 (0.965). Allies alone (West minus US): 75,257/97,343 = 0.77 (2024), 130,338/153,544 = 0.85 (2025); allies are 12-14% of West dataset H100e.", "PZMR-001",
     "Allies' clusters are more often public HPC (national labs, EuroHPC) and smaller; West sits 0.02-0.03 below US within the dataset."),
    ("PZMR-005", GCD, "US share of all (world) H100e in the Epoch GPU clusters dataset at year-end", "US share of world AI compute (scaling world totals to US)", "0.77", "0.75", "0.77", "share", "derived", "C", "dataset computation", "gpu_clusters.csv, all countries, year-end 2024 (0.770) and 2025 (0.753)",
     "", f"{ES} column region_share_of_dataset_h100e. Consistent with evidence row B8-014 (Epoch GPU clusters: US about three-quarters, May 2025).", "PZMR-002; B8-014",
     "Used as f_us = 0.75 (0.70-0.80) to scale world deployed compute to the US for 2024-2025."),
    ("PZMR-006", DC, "Epoch AI data centers database covers an estimated 45% of global deployed AI computing capacity as of 18 Dec 2026 (90% CI 29-79%)", "coverage of Epoch AI data centers hub", "0.45", "0.29", "0.79", "share", "90% CI", "B", "research organisation dataset documentation", "FAQ, coverage answer",
     "Based on the total amount of AI compute reported in the chip sales database, we estimate this database’s coverage of global deployed AI computing capacity to be 45% as of December 18, 2026 (90% CI: 29% to 79%).", "", "",
     "Every covered site is far above 2,000 accelerators (smallest US site 11,470 H100e, PZMR-009), so 45% of world compute is in >=2k sites before counting any uncovered site."),
    ("PZMR-007", DC, "Epoch AI data centers database coverage in Q1 2024: 22% (90% CI 11-49%)", "coverage of Epoch AI data centers hub (2024)", "0.22", "0.11", "0.49", "share", "90% CI", "B", "research organisation dataset documentation", "FAQ, coverage answer",
     "More recent dates have higher coverage, improving steadily since Q1 2024 where coverage is 22% (90% CI: 11% to 49%).", "", "",
     "The database covers mainly sites operational 2024 or later; older large clusters are in the GPU clusters dataset instead."),
    ("PZMR-008", DC, "Epoch AI data centers database: planned coverage mostly limited to 2-3 years ahead", "coverage horizon of Epoch AI data centers hub", "", "2", "3", "years", "stated range", "B", "research organisation dataset documentation", "FAQ, 'How do you choose what data centers to cover?'",
     "In practice, this limits most of the future coverage to 2–3 years from now.", "", "",
     "Why the site-based lower bound falls after 2027 (PZMR-009): an artefact of the horizon, not evidence of a falling share."),
    ("PZMR-009", DCD, "US H100e in Epoch-tracked AI data centers at year-end (last timeline row on or before 31 Dec)", "US H100e in identified large sites", "16776423", "1065713", "67408361", "H100e", "derived", "C", "dataset computation", "data_center_timelines.csv joined to data_centers.csv Country = United States",
     "", "epoch_us_clusters.py -> epoch_us_datacenters.csv: US end-2024 1.07M (19 sites), end-2025 5.48M (36), end-2026 16.78M (67), end-2027 31.63M (74), end-2028 57.87M (79), 2029 64.30M, 2030 67.41M; smallest operating US site 11,470 H100e. World (all sites) end-2026 19.70M.", "PZMR-006; PZMR-008; PZMR-012",
     "value = end-2026, low = end-2024, high = end-2030. Epoch's per-site compute estimate is within 1.5x 80% of the time (PZMR-012)."),
    ("PZMR-010", DC, "A data center usually runs several jobs in parallel or is partitioned among users", "site vs cluster (definition)", "", "", "", "", "qualitative", "B", "research organisation dataset documentation", "FAQ, capacity answer",
     "Data centers often run multiple jobs in parallel and/or get partitioned for multiple users.", "", "",
     "Against equating a site with one cluster; but a partition of an 11k+ H100e site is itself usually >= 2,000 accelerators, so the >=2k test holds at site level for these sites."),
    ("PZMR-011", DC, "GPU clusters may be only part of the compute in one data center building or campus", "cluster vs site (coverage of GPU clusters dataset)", "", "", "", "", "qualitative", "B", "research organisation dataset documentation", "FAQ, difference from GPU clusters database",
     "These clusters may make up just part of the total compute present in one data center building or campus.", "", "", ""),
    ("PZMR-012", DC, "Epoch AI data centers: 80% of the time a compute capacity estimate is within a factor of 1.5", "uncertainty of site compute estimates", "1.5", "", "", "factor", "80% interval", "B", "research organisation dataset documentation", "FAQ, 'How confident are you in the data?'",
     "For compute capacity, this factor increases to 1.5x, and for cost, the factor is 1.6x.", "", "", ""),
    ("PZMR-013", OW, "Most of the world's AI compute is owned by the hyperscalers", "ownership concentration", "", "", "", "", "qualitative", "B", "research organisation dataset documentation", "FAQ, hyperscaler compute usage",
     "Most of the world’s AI compute is owned by the “hyperscalers”—usually describing Google, Microsoft, Amazon, Meta, and sometimes Oracle.", "", "", ""),
    ("PZMR-014", OW, "A significant minority of AI compute is owned by 'Other' customers (not largest hyperscalers/clouds, frontier developers, or Chinese)", "ownership: residual 'Other'", "", "", "", "", "qualitative", "B", "research organisation dataset documentation", "FAQ, 'Who are the Other owners'",
     "with a significant minority attributed to “Other” customers that are not among the largest hyperscalers and cloud companies, frontier AI developers, or Chinese customers.", "", "",
     "The 'Other' pool is where the small-cluster / enterprise / sovereign compute sits, together with neoclouds (PZMR-015)."),
    ("PZMR-015", OW, "Neoclouds (Nebius, Nscale, Lambda, dozens more) are probably the most important owner category besides the hyperscalers", "ownership: neoclouds within 'Other'", "", "", "", "", "qualitative", "B", "research organisation dataset documentation", "FAQ, 'Who are the Other owners'",
     "These are most likely the most important category besides the hyperscalers.", "", "",
     "Neoclouds that rent to frontier labs count in the definition; part of 'Other' is therefore inside the large-cluster share."),
    ("PZMR-016", OW, "Sovereign AI projects were around 15% of Nvidia's AI sales in 2025", "ownership: sovereign AI share of Nvidia AI sales", "0.15", "", "", "share", "point", "B", "research organisation dataset documentation (relaying Nvidia)", "FAQ, 'Who are the Other owners'",
     "They made up around 15% of Nvidia’s AI sales in 2025.", "", "",
     "Mostly outside the US by Nvidia's definition (non-US governments), so the US 'Other' share is likely below the world one."),
    ("PZMR-017", OWD, "Named large owners (Google, Microsoft, Amazon, Meta, Oracle, CoreWeave, xAI) as share of non-China cumulative AI compute (H100e, median)", "ownership: large-owner share of non-China compute", "0.824", "0.666", "0.824", "share", "derived", "C", "dataset computation", "ai_chip_owners_cumulative_by_designer.csv, quarter ends 2022Q1-2025Q4",
     "", "epoch_us_clusters.py -> epoch_owner_shares.csv: 0.666 (2022Q1), 0.723 (2023Q4), 0.786 (2024Q4), 0.824 (2025Q4); 'Other' 0.214 (2024Q4), 0.176 (2025Q4). 2026Q1 row incomplete (world total falls), not used.", "PZMR-013; PZMR-014",
     "Ownership, not use (cloud capacity used by labs is attributed to the cloud owner, stated on the page). Global ex-China, not US-only."),
    ("PZMR-018", OWD, "World cumulative AI compute sold (H100e, median) at quarter ends", "world AI compute stock (sales basis)", "20926382", "4927404", "20926382", "H100e", "derived", "C", "dataset computation", "ai_chip_owners_cumulative_by_designer.csv, sum over owners",
     "", "epoch_owner_shares.csv: 2024Q2 3.48M, 2024Q3 4.93M, 2024Q4 6.79M, 2025Q2 12.36M, 2025Q3 16.44M, 2025Q4 20.93M.", "",
     "Deployed stock = sales lagged 1 quarter (reference) or 2 (PZMR-019)."),
    ("PZMR-019", FL, "World deployed AI compute end-2025: ~16M H100e with a one-quarter sales-to-deployment lag (~12M with two quarters)", "world deployed AI compute end-2025", "16000000", "12000000", "16000000", "H100e", "stated range", "B", "research organisation commentary", "section 'Most AI compute probably doesn't go to frontier AI'",
     "If there’s a one-quarter lag between delivery and deployment, deployed compute at the end of 2025 would be comparable to sold compute as of Q3 2025, which was ~16 million H100e.", "", "",
     "Reused capture (captures_2026-12-17_pilz/allcompute). Same author group as PZMR-017/018 (not independent)."),
    ("PZMR-020", FL, "Google and Meta together own around one-third of world AI compute (end-2025)", "ownership concentration", "0.33", "", "", "share", "point", "B", "research organisation commentary", "section 'Most AI compute probably doesn't go to frontier AI'",
     "Meanwhile, we estimate that Google and Meta together own around one-third of the world’s total AI compute.", "", "",
     "Org-based definition: Google's and Meta's chips count as owned by organisations that train frontier-class models, whatever the internal use (cloud, recommenders). Contrast PZAC-016 (labs' own use < half), which is a use-based cut the FU definition does not make."),
    ("PZMR-021", NV25, "Large cloud service providers were about 50% of Nvidia Data Center revenue in Q4 FY2025 (Nov 2024-Jan 2025)", "Nvidia data-center revenue by customer type", "0.5", "", "", "share", "point", "A", "company financial release", "p. 1, Data Center paragraph",
     "Blackwell sales were led by large cloud service providers which represented approximately 50% of our Data Center revenue.", "", "",
     "Revenue, worldwide (incl. China), one quarter; the other ~half includes consumer internet (Meta, xAI), neoclouds (CoreWeave), enterprise, sovereign and China. A lower bound on the large-owner share of new chips, not on the row's basis."),
    ("PZMR-022", NV26, "Hyperscalers slightly over 50% of Nvidia Data Center revenue in Q4 FY2026 (Nov 2025-Jan 2026); growth led by other customers as revenue diversified", "Nvidia data-center revenue by customer type", "0.5", "", "", "share", "point", "A", "company financial release", "p. 1, Data Center paragraph",
     "hyperscaler revenue increased and remained our largest customer category at slightly over 50% of Data Center revenue, while growth was led by the rest of our Data Center customers as revenue diversified.", "", "",
     "Against a rising share after 2025: the non-hyperscaler part of new sales grew faster in that quarter."),
    ("PZMR-023", META, "Meta: two 24,576-GPU clusters (2024); 350,000 H100s and ~600,000 H100e of compute by end-2024", "Meta fleet and cluster size", "600000", "", "", "H100e", "point (target)", "A", "company engineering blog", "introduction",
     "By the end of 2024, we’re aiming to continue to grow our infrastructure build-out that will include 350,000 NVIDIA H100 GPUs as part of a portfolio that will feature compute power equivalent to nearly 600,000 H100s.", "", "",
     "Target, not outcome. Two 24k clusters = 49,152 GPUs (14% of the 350k H100s) as dedicated training clusters; the rest is in Meta's own fleet (an org that trains frontier-class models), mostly large sites."),
    ("PZMR-024", MS, "Microsoft Fairwater runs as one cluster of hundreds of thousands of GPUs, unlike typical cloud datacenters running many smaller independent workloads", "hyperscaler cluster size / typical cloud DC", "", "", "", "", "qualitative", "A", "company blog", "section on the AI datacenter design",
     "Unlike typical cloud datacenters, which are optimized to run many smaller, independent workloads such as hosting websites, email or business applications, this datacenter is built to work as one massive AI supercomputer using a single flat networking interconnecting hundreds of thousands of the latest NVIDIA GPUs.", "", "",
     "Both directions: frontier sites are single giant clusters; general cloud capacity is not built as one fabric (relevant if 'cluster' is read as one interconnect, not one site)."),
    ("PZMR-025", MS, "Microsoft Cloud spans over 400 datacenters in 70 regions", "hyperscaler fleet dispersion", "400", "", "", "datacenters", "lower bound", "A", "company blog", "introduction",
     "will seamlessly connect with our global Microsoft Cloud of over 400 datacenters in 70 regions around the world.", "", "",
     "Inference/serving GPUs are spread across many regions; how many per site is not disclosed."),
    ("PZMR-026", AWS, "AWS Project Rainier: one of the world's largest AI compute clusters, nearly half a million Trainium2 chips", "hyperscaler cluster size", "500000", "", "", "accelerators", "approximate", "A", "company news release", "key points",
     "Project Rainier is now in use, featuring one of the world's largest AI compute clusters with nearly half a million Trainium2 chips.", "", "",
     "Epoch estimates ~500,000 H100e at the Rainier campus end-2025 (PZMR-019's source, Anthropic appendix)."),
    ("PZMR-027", CW, "CoreWeave: 32 data centers with ~360 MW active power end-2024; 43 with over 850 MW end-2025", "neocloud site size", "850", "360", "850", "MW", "point", "A", "annual report/10-K", "Item 1, Business (overview)",
     "As of December 31, 2024, we operated 32 data centers with approximately 360 MW of active power. As of December 31, 2025, we operated 43 data centers with over 850 MW of active power.", "", "",
     "Average ~11 MW (2024) to ~20 MW (2025) active power per site; at roughly 1.4-2 kW per GPU all-in that is ~6,000-14,000 GPUs per site, so a typical CoreWeave site is above 2,000 accelerators (lane arithmetic, not stated in the filing)."),
    ("PZMR-028", CW, "CoreWeave: ~67% of 2025 revenue from Microsoft", "neocloud capacity rented by frontier-serving organisations", "0.67", "", "", "share", "point", "A", "annual report/10-K", "Item 1A, Risk factors (customer concentration)",
     "We recognized an aggregate of approximately 67% of our revenue from our top customer, Microsoft, for the year ended December 31, 2025.", "", "",
     "Neocloud capacity is largely rented by organisations that serve frontier-class models; it counts in the definition."),
    ("PZMR-029", J, "US large-cluster share, disclosure route: large-owner share x share of their chips in >=2k clusters + 'Other' x share of 'Other' in frontier-serving large clusters", "US large-cluster share of installed H100e (central estimate)", "0.795", "0.661", "0.887", "share", "derived", "D", "derivation", "",
     "", "S = L*c + O*n. L = PZMR-017 (0.786 end-2024, 0.824 end-2025), O = 1-L. c (share of large owners' chips in sites/clusters >= 2k) = 0.8|0.9|0.97, judgement from PZMR-023..027 (hyperscaler/neocloud sites typically far above 2k; dispersed serving regions PZMR-025). n (share of 'Other' in frontier-serving large clusters: neoclouds renting to labs) = 0.15|0.3|0.5, judgement from PZMR-014..016, PZMR-028. 2024: 0.661|0.772|0.869; 2025: 0.686|0.795|0.887 (value/low/high shown = 2025 mid, 2024 low, 2025 high).",
     "PZMR-013; PZMR-014; PZMR-015; PZMR-016; PZMR-017; PZMR-021; PZMR-023; PZMR-024; PZMR-025; PZMR-026; PZMR-027; PZMR-028",
     "World ex-China ownership applied to the US: the US 'Other' share is probably smaller (sovereign AI mostly abroad, PZMR-016), so this leans low for the US."),
    ("PZMR-030", J, "US large-cluster share, site lower bound: US H100e in Epoch-tracked AI data centers / US installed H100e", "US large-cluster share of installed H100e (lower bound)", "0.43", "0.20", "0.63", "share", "derived bound", "D", "derivation", "",
     "", "end-2024: 1.066M / (f_us 0.75 x world deployed 4.93M = 3.70M) = 0.29 (0.20 at 0.80 x 6.79M; 0.44 at 0.70 x 3.48M). end-2025: 5.478M / (0.75 x 16.44M = 12.33M) = 0.44 (0.33-0.63). end-2026: 16.776M / grid US installed median 38.65M = 0.43 (0.32 at p95 52.07M, 0.62 at p05 26.88M; grid-20261209-bb59b233 baseline s1.npz us_installed_end2026_baseline). end-2027: 31.63/104.57 = 0.30; end-2028: 57.87/198.79 = 0.29 (horizon-truncated, PZMR-008).",
     "PZMR-005; PZMR-009; PZMR-018; PZMR-019; PZMR-006; PZMR-008",
     "A floor: counts only sites Epoch tracks (all >= 11k H100e) and none of the 2k-11k sites, the pre-2024 large clusters (GPU clusters dataset: US >=2k 0.125M end-2023), or uncovered large sites."),
]


def norm(s):
    s = unicodedata.normalize("NFKC", s)
    s = s.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"').replace("–", "-")
    s = re.sub(r"-\s*\n\s*", "-", s)
    return re.sub(r"\s+", " ", s).strip().lower()


def manifest():
    m = {}
    for cap in (CAP, CAP_AC):
        for r in csv.DictReader(open(cap / "MANIFEST.csv")):
            m[r["file"].rsplit(".", 1)[0]] = dict(r, cap=cap)
    return m


def main(txt_dir, out):
    man = manifest()
    rows, bad = [], []
    for cid, (stem, title, date), q, item, v, lo, hi, unit, unc, grade, st, loc, quote, deriv, dep, notes in ROWS:
        url, cap_note = "", ""
        if stem:
            m = man[stem]
            f = m["cap"] / m["file"]
            assert hashlib.sha256(f.read_bytes()).hexdigest() == m["sha256"], (cid, "sha256 mismatch", f)
            url = m["url"]
            cap_note = f" Capture: {m['cap'].name}/{m['file']} sha256 {m['sha256']} retrieved {m['retrieved']}."
            if quote:
                text = norm((Path(txt_dir) / f"{stem}.txt").read_text())
                if norm(quote) not in text:
                    bad.append((cid, quote[:70]))
            else:
                assert grade in ("C", "D") and deriv, (cid, "a row without a quote must be C/D with a derivation")
        else:
            assert grade == "D" and deriv and dep, (cid, "judgement row needs derivation and depends_on")
        rows.append(dict(claim_id=cid, quantity=q, item=item, value=v, low=lo, high=hi, unit=unit, uncertainty_type=unc, as_of=date[:7], source_title=title,
                         url=url, date=date, page_or_figure=loc, quote=quote, quote_en="", source_type=st,
                         provenance="official" if grade == "A" else ("" if grade == "D" else "independent"), grade=grade,
                         derivation=deriv, depends_on=dep, verifier_status="unverified", verifier_notes="", supersedes="",
                         notes=(notes + cap_note).strip()))
    assert not bad, bad
    with open(out, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=COLS)
        w.writeheader()
        w.writerows(rows)
    print(len(rows), "rows; every quote found in its capture text; every capture hash matches its manifest")


if __name__ == "__main__":
    main(*sys.argv[1:3])
