"""PILZ-1234 lane 3 (allcompute): the claims file for pipeline.evidence.ingest. Each quote is checked here against the text of the
capture in ~/match_comms/to_mini/captures_2026-12-17_pilz/allcompute (MANIFEST.csv: url, file, sha256, retrieved) before writing.
usage: python evidence/provenance/pilz/allcompute/mk_claims.py TXT_DIR OUT_CSV  (TXT_DIR: the captures' extracted text, <file stem>.txt)"""

import csv
import re
import sys
import unicodedata
from pathlib import Path

CAP = Path.home() / "match_comms/to_mini/captures_2026-12-17_pilz/allcompute"
COLS = "claim_id,quantity,item,value,low,high,unit,uncertainty_type,as_of,source_title,url,date,page_or_figure,quote,quote_en,source_type,provenance,grade,derivation,depends_on,verifier_status,verifier_notes,supersedes,notes".split(",")

E1 = ("epoch_decentralized_internet_scale", "How far can decentralized training over the internet scale? (Jaime Sevilla, Epoch AI Gradient Updates, 29 Dec 2025)", "2025-12-29")
E2 = ("epoch_decentralized_power_problem", "Could decentralized training solve AI's power problem? (Jaime Sevilla and Anton Troynikov, Epoch AI report, 28 Oct 2025)", "2025-10-28")
DS = ("arxiv_2503.09799_diloco_scaling", "Charles et al., Communication-Efficient Language Model Training Scales Reliably and Robustly: Scaling Laws for DiLoCo (arXiv 2503.09799)", "2025-03-12")
DL = ("arxiv_2311.08105_diloco", "Douillard et al., DiLoCo: Distributed Low-Communication Training of Language Models (arXiv 2311.08105)", "2024-09-23")
SD = ("arxiv_2501.18512_streaming_diloco", "Douillard et al., Streaming DiLoCo with overlapping communication (arXiv 2501.18512)", "2025-01-30")
I1 = ("arxiv_2412.01152_intellect1", "Prime Intellect, INTELLECT-1 Technical Report (arXiv 2412.01152)", "2024-12-02")
I2 = ("arxiv_2505.07291_intellect2", "Prime Intellect, INTELLECT-2: A Reasoning Model Trained Through Globally Decentralized Reinforcement Learning (arXiv 2505.07291)", "2025-05-12")
GV = ("arxiv_2507.07765_distributed_governance", "Distributed and Decentralised Training: Technical Governance Challenges in a Shifting AI Landscape (arXiv 2507.07765)", "2025-07-10")
MT = ("mittr_china_ai_datacenters_unused", "China built hundreds of AI data centers to catch the AI boom. Now many stand unused. (Caiwei Chen, MIT Technology Review, 26 Mar 2025)", "2025-03-26")
FL = ("epoch_frontier_labs_dont_use_most_compute", "Frontier labs don't use most AI compute (yet) (Josh You, Epoch AI Gradient Updates, 20 May 2026)", "2026-05-20")
OS = ("epoch_openai_compute_spend", "Most of OpenAI's 2024 compute went to experiments (Josh You, Epoch AI data insight)", "2025-10-10")

# (id, src, quantity, item, value, low, high, unit, unc, grade, source_type, locator, quote, notes)
ROWS = [
    ("PZAC-001", E1, "Sevilla's conclusion: internet-decentralized training is technically feasible at frontier scale; decentralized developers unlikely to amass frontier compute this decade", "decentralized training / feasibility", "", "", "", "", "qualitative", "C", "research organisation commentary (opinion piece)", "introduction",
     "I conclude that while decentralized training is growing fast (around 20x per year) and technically feasible at frontier scale, it’s unlikely that decentralized developers will amass frontier amounts of compute this decade.",
     "Supports the feasibility leg of the all-compute case; the second half (scale) concerns volunteer networks, not a state-backed owner. Gradient Updates carry the author's view, not Epoch's (stated on the page)."),
    ("PZAC-002", E1, "DiLoCo penalty: 1 to 8 nodes equals a 1.5x decrease in training compute; naive extrapolation to 10,000 nodes 6x", "decentralized training / compute penalty of splitting a run into islands", "1.5", "1.5", "6", "x training compute for equal performance", "stated range", "B", "research organisation commentary (opinion piece)", "section 'Decentralized data parallelism'",
     "In particular, increasing from 1 to 8 nodes is equivalent to a 1.5x decrease in training compute (see table 4 and 11 of Charles et al, 2025 ). Naively, this suggests that scaling to 10,000 nodes would require 6x as much FLOP as centralized training for the same performance.",
     "The size of the penalty for splitting pretraining across islands: effective compute 1/1.5 = 0.67 at 8 islands, about 0.17 at 10,000 (naive). Read from Charles et al. 2025 (PZAC-008) at small model sizes; the gap shrinks with model size there."),
    ("PZAC-003", E1, "INTELLECT-2: the decentralized RL inference network used 4x more compute than the training nodes", "RL post-training / rollout share of compute", "4", "", "", "x training-node compute", "point", "B", "research organisation commentary (opinion piece)", "section 'Decentralized RL training'",
     "This allowed for a decentralized inference network that used 4x more compute than the training nodes.",
     "RL rollouts (inference) can run on many small, loosely connected nodes and carry most of an RL run's compute."),
    ("PZAC-004", E1, "Frontier companies unlikely to pursue internet-decentralized training", "decentralized training / who uses it", "", "", "", "", "qualitative", "C", "research organisation commentary (opinion piece)", "conclusion",
     "Frontier companies are unlikely to pursue internet decentralized training, since they can afford to build more efficient data centers.",
     "Against: the frontier developer prefers large clusters when it can get them."),
    ("PZAC-005", E2, "A 10 GW training run split over 23 sites and 4,800 km of fiber: at most 5 days added to a 100-day run, network under 1% of data-centre cost", "multi-site (distributed) training / overhead", "0.05", "", "", "share of training time added", "point", "B", "research organisation report", "section 'Is the network cost feasible?'",
     "In sum, we conclude that a network 4,800km long with 6Pbps bandwidth could support a 10 GW decentralized training across 23 data centers, incurring a potential delay of training of at most 5 days and an increase in data center construction costs of less than 1%.",
     "Each site here is hundreds of MW (far above 2,000 accelerators), linked by dedicated fiber: evidence that a frontier run need not sit in one campus, not that sub-2,000-accelerator clusters are usable for pretraining."),
    ("PZAC-006", E2, "Much of a frontier cluster's compute would go to synthetic data and RL rollouts, which are easier to parallelise than pretraining", "workload mix / parallelisable share", "", "", "", "", "qualitative", "B", "research organisation report", "section 'What kind of model would we train?'",
     "In practice, much of this compute would go instead towards synthetic data generation and RL rollouts instead of pretraining, which are easier to parallelise.",
     "Supports: frontier-relevant work that does not need one tightly coupled cluster."),
    ("PZAC-007", E2, "Companies prefer single large campuses and decentralize only when no other option", "multi-site training / revealed preference", "", "", "", "", "qualitative", "B", "research organisation report", "section 'Will companies actually turn to decentralized training at scale?'",
     "We expect that companies will try to secure sites with as much power as possible, and only resort to decentralized clusters when no other option is available.",
     "Against: decentralization is a fallback with costs (reliability, engineering complexity)."),
    ("PZAC-008", DS, "DiLoCo vs data-parallel evaluation loss at 2.4B parameters: M=4 replicas +0.3%, M=8 +1.1%; at 35M: M=8 +3.9%", "decentralized training / quality penalty by replicas and model size", "1.1", "0.3", "3.9", "percent evaluation loss vs data-parallel", "stated range", "A", "preprint (primary experiment)", "Table 4",
     "DiLoCo with M = 4 goes from attaining 2% higher evaluation loss for N = 35M parameters to only a 0.26% higher evaluation loss at N = 2.4B parameters.",
     "Primary for PZAC-002's 1.5x; the penalty falls with model size (Finding 1)."),
    ("PZAC-009", DL, "DiLoCo on 8 workers performs as well as fully synchronous training while communicating 500x less", "decentralized training / bandwidth", "500", "", "", "x less communication", "point", "A", "preprint (primary experiment)", "abstract",
     "DiLoCo on 8 workers performs as well as fully synchronous optimization while communicating 500 times less.",
     "C4 dataset, small models."),
    ("PZAC-010", SD, "Streaming DiLoCo: billion-scale training at similar quality with two orders of magnitude less bandwidth", "decentralized training / bandwidth", "100", "", "", "x less bandwidth", "point", "A", "preprint (primary experiment)", "abstract",
     "we show experimentally that we can distribute training of billion-scale parameters and reach similar quality as before, but reducing required bandwidth by two orders of magnitude.", ""),
    ("PZAC-011", I1, "INTELLECT-1: 10B model, 1T tokens, up to 112 H100s across five countries; 83% compute utilization across continents, 96% within the US", "decentralized training / utilization", "0.83", "0.83", "0.96", "share of time computing", "stated range", "A", "technical report (primary)", "section 1",
     "We achieve an overall compute utilization of 83% across continents and 96% when training exclusively on nodes distributed across the entire United States",
     "Small islands (8-GPU-class nodes up to 14 at a time) at 6e22 FLOP, about 1,000x below the frontier (PZAC-001's source)."),
    ("PZAC-012", I2, "INTELLECT-2: inference workers are the majority of compute in decentralized RL and can run on consumer-grade GPUs", "RL post-training / hardware of rollouts", "", "", "", "", "qualitative", "A", "technical report (primary)", "section 1, list of properties",
     "Inference workers, which constitute the majority of compute in this setup, can run on consumer-grade GPUs.", ""),
    ("PZAC-013", GV, "Several frontier models already trained across multiple data centres; export controls remain relevant", "distributed training / practice", "", "", "", "", "qualitative", "B", "preprint (policy analysis)", "abstract and section 1",
     "Several frontier models have already been trained by combining compute from multiple data centres",
     "Distributed (one owner, several large sites) as distinct from decentralised (many owners over the internet)."),
    ("PZAC-014", MT, "Chinese local outlets: up to 80% of China's newly built computing resources unused (early 2025)", "China / idle share of new compute", "0.8", "", "0.8", "share", "upper bound", "C", "news (relaying Jiazi Guangnian and 36Kr)", "para 3",
     "report that up to 80% of China’s newly built computing resources remain unused.",
     "Against counting every chip at full value: much of China's scattered capacity was idle and badly placed; relayed figure, an upper bound."),
    ("PZAC-015", MT, "Only a few top Chinese tech companies draw heavily on compute for training; many smaller players gave up pretraining", "China / who trains", "", "", "", "", "qualitative", "B", "news", "section 'The DeepSeek reckoning'",
     "Only a few top tech companies in China are now drawing heavily on computing power to train their AI models.",
     "The same article: inference demand needs low latency near tech hubs; data centres built for pretraining in the west of China lost clients."),
    ("PZAC-016", FL, "The five best-resourced frontier developers probably had less than half of world AI compute at end-2025", "US / frontier-lab share of all AI compute", "0.5", "", "0.5", "share of world AI compute", "upper bound", "C", "research organisation commentary (tentative estimate)", "section 'Most AI compute probably doesn't go to frontier AI'",
     "This means that the five most resource-rich AI developers in the world probably had access to less than half of global AI compute at the end of last year .",
     "Definition consistency: the West core counts every chip installed in the US; a frontier-developer filter like China's FU definition would remove a large share on the US side too."),
    ("PZAC-017", OS, "OpenAI 2024 compute: about $5 billion R&D (training and research) and about $2 billion inference", "frontier lab / inference share of compute spend", "2", "1.8", "2", "USD billion (2024)", "point", "B", "research organisation data insight (relaying The Information, NYT)", "opening paragraph",
     "This reportedly included around $5 billion in research and development compute, including all training and research compute, and around $2 billion in inference compute.",
     "Inference about a quarter of a frontier lab's 2024 compute; work a frontier owner can move to smaller clusters."),
]


def norm(s):
    s = unicodedata.normalize("NFKC", s)
    s = s.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    s = re.sub(r"-\s*\n\s*", "-", s)
    return re.sub(r"\s+", " ", s).strip().lower()


def main(txt_dir, out):
    man = {r["file"].rsplit(".", 1)[0]: r for r in csv.DictReader(open(CAP / "MANIFEST.csv"))}
    rows = []
    for cid, (stem, title, date), q, item, v, lo, hi, unit, unc, grade, st, loc, quote, notes in ROWS:
        text = norm((Path(txt_dir) / f"{stem}.txt").read_text())
        assert norm(quote) in text, (cid, quote[:60])
        m = man[stem]
        rows.append(dict(claim_id=cid, quantity=q, item=item, value=v, low=lo, high=hi, unit=unit, uncertainty_type=unc, as_of=date[:7], source_title=title,
                         url=m["url"], date=date, page_or_figure=loc, quote=quote, quote_en="", source_type=st, provenance="independent", grade=grade,
                         derivation="", depends_on="", verifier_status="unverified", verifier_notes="",
                         supersedes="", notes=f"{notes} Capture: captures_2026-12-17_pilz/allcompute/{m['file']} sha256 {m['sha256']} retrieved {m['retrieved']}.".strip()))
    with open(out, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=COLS)
        w.writeheader()
        w.writerows(rows)
    print(len(rows), "rows")


if __name__ == "__main__":
    main(*sys.argv[1:3])
