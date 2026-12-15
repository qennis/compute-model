"""The per-row specs of the .md-handoff re-derivation (D-RS-MDSWEEP-01): which captured claims each re-derived row cites, its values after, its grade
cap and its reason. Read by pipeline.restructure.mdsweep. A value that differs from the row's before-value follows the recorded
advocate / skeptic ruling (D-RS-MDSWEEP-01a..)."""

from __future__ import annotations

HK01 = (
    "https://global.hk01.com/%E5%8D%B3%E6%97%B6%E4%B8%AD%E5%9B%BD/60382475/%E9%9F%A9%E5%9B%BD%E5%8D%8A%E5%AF%BC%E4%BD%93%E8%AE%BE"
    "%E5%A4%87%E5%95%86%E5%9C%A8%E5%8D%8E%E8%90%A5%E6%94%B6%E8%B7%8C%E9%80%BE40-%E4%B8%AD%E4%BC%81%E8%AE%BE%E5%A4%87%E8%87%AA%E7%BB"
    "%99%E7%8E%87%E5%8D%87%E7%A0%B4%E4%BA%94%E6%88%90"
)


# quotes re-cut to the captured text (the page as captured; a dataset row as it stands in the capture): eid -> fields
QUOTE = {
    "Q4-2-004": dict(
        quote="Ascend 910C at VNET Bayin Ulanqab on 2025-07-01T00:00:00.000Z,2025-07-01,Ascend 910C,27568",
        value="27568",
        low="",
        high="",
        note="Epoch's dataset as captured on 2026-12-09: the site's first dated Ascend 910C row (27,568); "
        "the earlier row's 161,296 at 2025-12 is a later timeline point of the same site.",
    ),
    "Q4-2-007": dict(
        quote="H20 at Alibaba Zhangbei on 2026-01-03T00:00:00.000Z,2026-01-03,H20,213211",
        value="213211",
        low="",
        high="",
        note="Epoch's dataset as captured on 2026-12-09.",
    ),
    "Q4-3-036": dict(quote="88,768 hours versus 283,271 hours for A100 GPUs"),
    "Q7-A-086": dict(quote="美国 36,699.55 11.63%", note="the US row of Tongfu's planned-equipment table (brand country, RMB 10k, share)."),
    "Q7-A-088": dict(
        quote="Kulicke and SoffaPte（K&S）、ASM、",
        note="the bonder row of Tongfu's foreign / domestic supplier table; the same table names DISCO and TSK for grinders and Besi and ASM for die attach.",
    ),
    "Q7-C-011": dict(quote="主要用于2.5D、3D 先进封装硅通孔及集成电路领域深槽刻蚀"),
    "Q7-C-009": dict(quote="主要用于先进封装工艺中Ti、Cu 等材料的沉积"),
    "Q7-C-113": dict(quote="合计市场份额占比超过70%"),
}


def _new(**k) -> dict:
    base = dict(
        quantity="",
        item="",
        value="",
        low="",
        high="",
        unit="",
        uncertainty_type="",
        as_of="",
        source_title="",
        url="",
        date="",
        page_or_figure="",
        quote="",
        quote_en="",
        source_type="",
        provenance="",
        grade="",
        derivation="",
        depends_on="",
        verifier_status="unverified",
        verifier_notes="",
        supersedes="",
        notes="",
        capture_id="",
    )
    base.update(k)
    return base


def load(spec, NEW: dict) -> None:
    """Register every row's spec and the new claims it needs."""
    NEW["MDS-N01"] = _new(
        quantity="NCSA Delta A100 GPUs replaced for failure, per GPU-quarter",
        item="conv.rho_phys (replacement rate, A100)",
        value="0.00091",
        unit="per quarter",
        uncertainty_type="point (derived: 4 / 448 / (895 / 91.31))",
        as_of="2025",
        source_title="Story of Two GPUs: Characterizing the Resilience of Hopper H100 and Ampere A100 GPUs (NCSA Delta), arXiv 2503.11901v4",
        url="https://arxiv.org/html/2503.11901v4",
        date="2025",
        page_or_figure="section 2.1 (Delta specifications); GPU Failure and Replacement",
        quote="During the measurement period (895 days) of A100 GPUs, four A100 GPUs were replaced due to GPU’s failure to boot-up.",
        source_type="peer-reviewed / preprint (operator data)",
        provenance="independent",
        grade="A",
        derivation="4 replaced / 448 A100 GPUs (section 2.1: 'with 448 A100 GPUs') / (895 days / 91.31 days a quarter) = 0.00091 a quarter. "
        "H100: 2 replaced / 608 / (146 / 91.31) = 0.0021 a quarter (n = 2; same paper).",
        notes="D-RS-MDSWEEP-01: the replacement rate the research handoff named without a claim id (NCSA Delta), read from the capture.",
        capture_id="C-115a108b2a988ff4",
    )
    NEW["MDS-N02"] = _new(
        quantity="Blue Waters K20X GPUs replaced over the system's production life",
        item="conv.rho_phys (replacement rate, K20X)",
        value="0.00083",
        unit="per quarter",
        uncertainty_type="point (derived: 123 / 4,228 over April 2013 - 2021, about 35 quarters)",
        as_of="2021",
        source_title="Bode et al., Blue Waters System and Component Reliability, Cray User Group 2021",
        url="https://cug.org/proceedings/cug2021_proceedings/includes/files/pap102s2-file1.pdf",
        date="2021",
        page_or_figure="section on GPU failures; system description",
        quote="123 in more than 4,200 parts, or less than 3%",
        source_type="conference paper (operator data)",
        provenance="independent",
        grade="A",
        derivation="123 / 4,228 GPUs ('4,228 GPUs') over production from April 2013 ('started in April 2013') through 2021 (about 35 "
        "quarters) = 0.029 / 35 = 0.00083 a quarter.",
        notes="D-RS-MDSWEEP-01: the replacement rate the research handoff named without a claim id (Blue Waters), read from the capture.",
        capture_id="C-f82d443ab5553c0d",
    )
    NEW["MDS-N04"] = _new(
        quantity="Blue Waters: share of GPU failures that required replacing the GPU",
        item="conv.rho_phys (repair vs replacement)",
        value="0.33",
        unit="share",
        uncertainty_type="approximate ('nearly one third')",
        as_of="2021",
        source_title="Bode et al., Blue Waters System and Component Reliability, Cray User Group 2021",
        url="https://cug.org/proceedings/cug2021_proceedings/includes/files/pap102s2-file1.pdf",
        date="2021",
        page_or_figure="section on GPU failures",
        quote="third of the failures required replacement of the GPUs,",
        source_type="conference paper (operator data)",
        provenance="independent",
        grade="A",
        derivation="'Nearly one third of the failures required replacement of the GPUs, whereas the remaining failures could be properly "
        "managed with a reboot' (two-column PDF: the phrase is split across a line; the contiguous part is quoted). Applied to "
        "captured fault-event rates: Fire-Flyer 0.0084 x 0.33 = 0.0028, Acme 0.0109 x 0.33 = 0.0036 per quarter (D-RS-MDSWEEP-01a).",
        notes="D-RS-MDSWEEP-01a: the replaced share of GPU failures, read from the capture (K20X fleet).",
        capture_id="C-f82d443ab5553c0d",
    )
    NEW["MDS-N03"] = _new(
        quantity="EAR 744.6 servicing and support restrictions bind U.S. persons",
        item="hbm.pre_cut (non-US servicers)",
        value="",
        unit="",
        uncertainty_type="qualitative (rule scope)",
        as_of="2026-10-01",
        source_title="15 CFR 744.6 as in effect on 2026-10-01 (eCFR point-in-time)",
        url="https://www.ecfr.gov/api/versioner/v1/full/2026-10-01/title-15.xml?part=744&section=744.6",
        date="2026-10-01",
        page_or_figure="744.6 heading; (b), (c)(2)",
        quote="Restrictions on specific activities of “U.S. persons.”",
        source_type="regulation (eCFR point-in-time)",
        provenance="official",
        grade="A",
        notes="D-RS-MDSWEEP-01: the scope of 744.6 (U.S. persons), read from the capture; Japanese, Korean and Singaporean servicers "
        "are not U.S. persons, so the rule does not pre-cut their service at China's HBM lines.",
        capture_id="C-58b10d330b124abe",
    )

    # ---------------------------------------------------------------- Q4 conversion
    spec(
        "conv.fu.idle_usable",
        ["Q4-2-046", "Q4-2-041"],
        cap="D",
        why="""No primary source states the share of the frontier-usable (FU)
        fleet's idle capacity that can stand in for compute a cut removed: an explicit judgement. Captured bounds: China Mobile's
        intelligent-compute network runs above 90% use (MDS-001), so idle FU capacity is small; the documented idle pool is in
        thousand-card centres below 30% use (MDS-002), outside the FU fleet. Within the FU fleet the idle units are the same class of
        chip but stand in only through rental or merged workloads. Nothing captured states the share on the row's basis, so the
        range rule moves nothing: kept.""",
    )
    spec(
        "conv.scattered_usable",
        ["Q4-2-041", "Q4-2-046"],
        cap="D",
        why="""No primary source states the share of the scattered
        (sub-FU) pool's idle capacity usable for frontier work: an explicit judgement. Captured bound: a thousand-card centre with rack
        fill below 50% and use below 30% (MDS-002, one unnamed insider, testimony): small clusters can serve inference, not frontier
        training; against the large operators' near-full use (MDS-001). Kept.""",
    )
    spec(
        "conv.fu.use_share",
        ["Q4-2-046", "Q4-2-041", "Q4-3-028", "Q4-3-037", "Q4-2-040"],
        cap="",
        why="""Judgement on captured
        evidence: China Mobile reports in-network resource use above 90% (MDS-001, B; one operator's whole intelligent-compute network,
        not the FU fleet); A100 rents rose 8.6% (MDS-003) and Alibaba Cloud raised AI compute prices 5-34% (MDS-004): scarcity; a
        demand-side model needs only about 0.56M H100e installed (MDS-005, C, a model): the low. One B source not on the row's basis
        does not move a central under the range rule (debate D-RS-MDSWEEP-01a).""",
    )
    spec(
        "conv.fu.use_share_end",
        ["Q4-2-046", "Q4-2-041"],
        cap="D",
        why="""No primary source states the FU fleet's use share in
        2030: an explicit judgement. Captured bound: the large operators already run above 90% (MDS-001), the scattered pool below 30%
        (MDS-002, outside FU). Kept.""",
    )
    spec(
        "conv.fu.share_new.T2k",
        ["Q4-3-030", "Q4-2-026", "Q4-2-004", "Q4-2-043"],
        cap="D",
        why="""No primary source states the
        share of new domestic output that lands in FU clusters at 2,000 accelerators: an explicit judgement on captured anchors. State-
        funded centres under 30% built must remove or not buy foreign chips (MDS-006, Reuters relayed, testimony), pulling domestic
        output into state and operator centres of every size; Huawei reports more than 300 Atlas 900 A3 SuperPoDs deployed (MDS-007)
        and Epoch tracks Ascend clusters at named operator sites (MDS-008); China Telecom runs four fully domestic 10k-card clusters
        (MDS-009). These place a large part, not all, of the domestic flow in big clusters; none states the share. Kept.""",
    )
    spec(
        "conv.rho_phys",
        ["MDS-N01", "MDS-N02", "MDS-N04", "Q4-3-036", "Q4-3-025", "Q4-3-001", "Q4-3-002"],
        cap="",
        why="""Judgement on
        captured primary records: replacement for failure 0.00091 a quarter (NCSA Delta A100, MDS-N01; H100 0.0021 on n = 2) and
        0.00083 (Blue Waters K20X over about 35 quarters, MDS-N02); fault-event rates are 1.6-25 times higher (Delta memory errors
        MDS-010, Fire-Flyer MDS-011, Llama 3 MDS-012, Acme MDS-013) and bound the high with an unmeasured repair share; no Ascend or
        Chinese-fleet loss rate is captured. Pooled Delta 6 / 5,364 GPU-quarters = 0.0011: the central 0.001 stands on measured
        replacement. Blue Waters' replaced share of GPU failures, about one third (MDS-N04), times the Fire-Flyer and Acme fault rates
        gives 0.0028-0.0036: the high widens 0.003 -> 0.004 (debate D-RS-MDSWEEP-01a).""",
        v=("0.0005", "0.001", "0.004"),
    )
    spec(
        "conv.stock_growth_q",
        ["Q4-2-004", "Q4-2-026"],
        cap="D",
        why="""No primary source states the age profile of China's AI-chip
        stock: the growth rate g of a geometric age spread is an explicit judgement. Captured anchors: Epoch's tracked China sites
        are dated 2025-2026 (MDS-008), Huawei's SuperPoD deployments are from 2025 (MDS-007): a young stock, so g well above 0
        (an even spread) is supported in direction; nothing captured fixes the level. Kept (the earlier age fit, from a research
        table of vintages, is not captured evidence and informs nothing here).""",
    )
    spec(
        "nonfab.licensed.fu_share.T2k",
        ["Q4-2-020", "Q4-2-007", "Q4-1-026"],
        cap="D",
        why="""No primary source states the share of
        licensed Nvidia imports that lands in FU clusters: an explicit judgement. Captured bounds: the internet industry buys nearly
        69% of China's accelerated-server market by value, all vendors (MDS-014, IDC; not the row's basis: licensed Nvidia buyers are
        concentrated among the internet majors); Epoch tracks 213,211 H20 at Alibaba Zhangbei (MDS-015); the tech majors ordered about
        100,000 A800 in one year (MDS-016). Ruling of the debate D-RS-MDSWEEP-01a.""",
    )
    spec(
        "nonfab.smuggled.fu_share.T2k",
        ["Q4-2-023", "Q6-3-030"],
        cap="D",
        why="""No primary source states where smuggled chips sit:
        an explicit judgement, the widest in the FU share. Captured bounds: an analyst puts DeepSeek's access at about 50,000 Hopper
        GPUs (MDS-017, testimony class analyst), a frontier lab holding grey-market chips; a Taiwan indictment shows smuggling by the
        server (56 of 130 seized, MDS-018), small lots that land in scattered pools. Kept.""",
    )
    spec(
        "nonfab.rented.fu_share",
        ["Q6-1-038"],
        cap="D",
        kind="construction",
        why="""Fixed at 1 by the FU definition: compute rented
        abroad by frontier labs counts as frontier-usable at every threshold. A construction, not a quantity a source measures; the
        captured record shows such leases are campus-scale (Tencent-Oracle, about 100,000 chips, MDS-019). Kept.""",
    )
    # ---------------------------------------------------------------- Q6 non-fab
    spec(
        "nonfab.licensed.growth_q_ration",
        ["Q6-2-024", "Q6-2-033"],
        cap="D",
        why="""No primary source states a quarterly growth rate
        for licensed imports under rationing: an explicit judgement. Captured record: every move has been a step by order (new state-
        funded centres must use domestic chips, MDS-020; the CAC told ByteDance and others to stop buying Nvidia chips, MDS-021), so
        flat with a downward drift. Kept.""",
    )
    spec(
        "nonfab.rented.termination_yr",
        ["Q6-1-011", "Q6-1-019", "Q6-1-038"],
        cap="D",
        why="""No primary source states a rate at which
        operators end leases to Chinese renters: an explicit judgement. Captured record: one observed cut (Bridge Data Centres re-let
        Megaspeed's 68.4 MW, MDS-022), Nvidia's tightened vetting excluded more than half of its earlier Asian buyers (MDS-023), and
        US rules allow overseas cloud leases (MDS-019). Kept.""",
    )
    # ---------------------------------------------------------------- Q7 HBM back end: vendor shares
    spec(
        "hbm.bond.share_sgnl",
        ["Q7-A-086", "Q7-A-088", "Q7-A-032"],
        cap="D",
        why="""No China HBM-line observation of bonder
        vendors exists: an explicit judgement. Captured bounds: Tongfu's planned 2026 equipment names ASM and Besi among its bonder
        brands and puts Singapore-filed brands at 11.6% of planned value (MDS-030, MDS-031, a filing, not HBM lines); Hanmi shipped
        several TC bonders to a Chinese firm (MDS-032, testimony). Kept.""",
    )
    spec(
        "hbm.bond.share_us",
        ["Q7-A-086", "Q7-A-088"],
        cap="D",
        why="""No China HBM-line observation: an explicit
        judgement. Captured bounds: Tongfu names K&S among its bonder brands (MDS-031) and US brands are 11.6% of its planned value
        (MDS-030, not HBM lines). Kept.""",
    )
    spec(
        "hbm.metro.share_us",
        ["Q7-A-086", "Q7-A-088", "Q7-B-066"],
        cap="D",
        why="""No China HBM-line observation of metrology
        vendors: an explicit judgement. Captured bounds: Tongfu's inspection examples are KLA and Camtek (MDS-031); US brands are 11.6%
        of its planned value (MDS-030); Camtek reports its Asia-Pacific sales mainly in China (MDS-034), so the Israeli share is real
        and the US share is not the whole. Kept.""",
    )
    spec(
        "hbm.thin.share_jp",
        ["Q7-A-088", "Q7-C-102"],
        cap="",
        why="""Judgement on captured evidence: Tongfu names DISCO
        and TSK as its grinder brands (MDS-031); the customs line for grinding machines (84861020) is for boules or wafers, so Japan's
        72-86% share of its imports (the derivation's customs recheck, 2022-2026, every reading inside the range) maps to HBM thinners
        only at C; Hwatsing's thinning market is small (MDS-036). Kept.""",
    )
    spec(
        "hbm.tsv.share_jp",
        ["Q7-C-033", "Q7-C-011", "Q7-C-077"],
        cap="D",
        why="""No vendor is observed at any Chinese TSV line: an
        explicit judgement. Captured bounds: domestic deep-silicon TSV etch is in volume use (AMEC Primo TSV, MDS-037; NAURA's 12-inch
        deep-silicon etch for 2.5D/3D TSV, MDS-038); CXMT's lines are 40-50% domestic tools (MDS-039, testimony). Kept.""",
    )
    spec(
        "hbm.tsv.share_us",
        ["Q7-C-033", "Q7-C-011", "Q7-C-077"],
        cap="D",
        why="""No vendor is observed at any Chinese TSV line: an
        explicit judgement. Captured bounds as hbm.tsv.share_jp (MDS-037, MDS-038, MDS-039): the US share of the imported remainder is
        not stated. Kept.""",
    )
    for c in ("JP", "KR", "SG"):
        spec(
            f"hbm.pre_cut.{c}",
            ["MDS-N03"],
            cap="",
            why=f"""Judgement on captured text: the servicing and support restrictions of
            EAR 744.6 bind U.S. persons only (MDS-N03), so {c} servicers' work at China's HBM lines is not cut before a new control;
            no captured vendor statement says otherwise. Kept at 0.""",
        )
    # ---------------------------------------------------------------- Q7 domestic substitution
    spec(
        "hbm_bond.A_rel_start",
        ["Q7-C-016", "Q7-C-086", "Q7-C-072"],
        cap="D",
        why="""No record states domestic bonder deliveries
        relative to imports at an HBM line: an explicit judgement. Captured bounds: Quick (Kuaike) is still sampling its bonders with
        customers (MDS-040); a domestic TCB tool claims volume shipments for other packages, not HBM (MDS-041); China lost share in
        bonding tools (MDS-042). Kept.""",
    )
    spec(
        "hbm_bond.delta_tool_q",
        ["Q7-C-016", "Q7-C-086", "Q7-C-107"],
        cap="D",
        why="""No record states the lag from a cut to extra
        domestic bonder deliveries: an explicit judgement. Captured bounds: no domestic TC bonder on an HBM line (MDS-040, MDS-041);
        Piotech's first-unit cycle from demand to acceptance (MDS-043, front-end deposition, an analogue). Kept.""",
    )
    spec(
        "hbm_bond.qual_lag_q",
        ["Q7-C-016", "Q7-C-107"],
        cap="D",
        why="""No record states a domestic bonder's qualification lag at an
        HBM line: an explicit judgement bounded by Piotech's first-unit validation cycle (MDS-043, an analogue) and Quick's sampling
        (MDS-040). Kept.""",
    )
    spec(
        "hbm_depo.A_rel_start",
        ["Q7-C-001", "Q7-C-009", "Q7-C-034", "Q7-C-082"],
        cap="D",
        why="""No record states domestic deposition
        deliveries relative to imports at HBM lines: an explicit judgement. Captured bounds: Piotech's PE-ALD tools ship to customers
        (MDS-044); NAURA's advanced-packaging PVD (MDS-045); ACM's TSV plating in volume sales (MDS-046); deposition localisation
        about 27% nationally (MDS-047, C, an installed-base share). Kept.""",
    )
    spec(
        "hbm_metro.alpha_tool",
        ["Q7-C-113", "Q7-C-047", "Q7-C-085"],
        cap="D",
        why="""No record states the share of lost metrology
        imports a domestic tool replaces: an explicit judgement. Captured bounds: KLA, AMAT and Hitachi hold over 70% of China's
        inspection market and Skyverse's share was small (MDS-048, A, a filing); Skyverse's TSV copper-fill void metrology is in line
        validation at leading customers (MDS-049); national tool self-sufficiency 21% in 2025 (MDS-050). Kept.""",
    )
    spec(
        "hbm_metro.delta_tool_q",
        ["Q7-C-047", "Q7-C-107"],
        cap="D",
        why="""No record states the lag to extra domestic metrology
        deliveries: an explicit judgement bounded by Skyverse's line validation (MDS-049) and Piotech's first-unit cycle (MDS-043,
        analogue). Kept.""",
    )
    spec(
        "hbm_metro.qual_lag_q",
        ["Q7-C-047", "Q7-C-107"],
        cap="D",
        why="""No record states a domestic metrology tool's qualification
        lag at an HBM line: an explicit judgement bounded by MDS-049 and MDS-043 (analogue). Kept.""",
    )
    spec(
        "hbm_thin.A_rel_start",
        ["Q7-C-022", "Q7-C-102"],
        cap="",
        why="""Judgement on captured evidence: Hwatsing's 12-inch thinner
        completed its first validation and ships to memory and packaging customers (MDS-051); the domestic thinning market is about
        RMB 3bn in 2025 (MDS-036, with Hwatsing's share small), so A = s / (1 - s) at a single-digit domestic share. Kept.""",
    )
    spec(
        "hbm_tsv.A_rel_start",
        ["Q7-C-033", "Q7-C-011", "Q7-C-082"],
        cap="D",
        why="""No record states domestic TSV-tool deliveries
        relative to imports at HBM lines: an explicit judgement. Captured bounds: AMEC and NAURA deep-silicon TSV etch in production
        elsewhere (MDS-037, MDS-038); etch localisation about 31% nationally (MDS-047, an installed-base share). Kept.""",
    )
    spec(
        "hbm_tsv.alpha_tool",
        ["Q7-C-033", "Q7-C-011", "Q7-C-082"],
        cap="D",
        why="""No record states the share of lost TSV
        imports a domestic tool replaces: an explicit judgement. Captured bounds: domestic TSV etch in production (MDS-037, MDS-038);
        etch localisation 31% (MDS-047, a share of the installed base, not of a cut). Kept.""",
    )
    spec(
        "hbm_tsv.qual_lag_q",
        ["Q7-C-033", "Q7-C-011", "Q7-C-107"],
        cap="D",
        why="""No record states a domestic TSV tool's
        qualification lag at an HBM line: an explicit judgement; tools in production elsewhere (MDS-037, MDS-038) and Piotech's
        first-unit cycle (MDS-043, analogue) bound it. Kept.""",
    )


def load_more(spec, NEW: dict) -> None:
    """Batch 2 (D-RS-MDSWEEP-01d): fold rows and conv.growth_late_share. Appended after load() so the MDS-J ids stay stable."""

    def ep(nid, q, cid, url, title, value, deriv, date):
        NEW[nid] = _new(
            quantity="days from a US measure to its US concession (a dated fold episode)",
            item="fold.q_fast (one episode)",
            value=value,
            unit="days",
            uncertainty_type="point (dates read from the capture)",
            as_of=date,
            source_title=title,
            url=url,
            date=date,
            quote=q,
            source_type="law-firm alert / news (relaying official acts)",
            provenance="independent",
            grade="C",
            derivation=deriv,
            notes="D-RS-MDSWEEP-01d: one fold episode, dated from the capture.",
            capture_id=cid,
        )

    ep(
        "MDS-N05",
        "immediately terminating the denial order issued on April 15, 2018",
        "C-5f8789f1260374b2",
        "https://sanctionsnews.bakermckenzie.com/commerce-department-terminates-zte-denial-order-issued-april-15-2018/",
        "Baker McKenzie Sanctions News: Commerce Department terminates ZTE denial order issued April 15, 2018",
        "53",
        "Trigger: the ZTE denial order of 15 Apr 2018 (this capture); fold: the settlement announced 7 Jun 2018 (MDS-N06): 53 days = 0.58 quarter.",
        "2018-07-13",
    )
    ep(
        "MDS-N06",
        "On June 7, 2018, the US Department of Commerce announced",
        "C-f60f211c627c82b7",
        "https://sanctionsnews.bakermckenzie.com/commerce-department-reaches-new-settlement-with-chinas-zte-to-suspend-denial-order/",
        "Baker McKenzie Sanctions News: Commerce Department reaches new settlement with China's ZTE to suspend denial order",
        "53",
        "15 Apr 2018 (MDS-N05) to 7 Jun 2018 = 53 days = 0.58 quarter.",
        "2018-06-07",
    )
    ep(
        "MDS-N07",
        "in a press conference at the G20 Summit in Osaka, Japan on June 29, 2019",
        "C-e626b52be96519bf",
        "https://www.internationaltradeinsights.com/2019/07/trump-administration-and-bis-announce-willingness-to-issue-huawei-export-"
        "licenses-criteria-for-issuing-such-licenses-still-unclear/",
        "International Trade Insights: Trump administration and BIS announce willingness to issue Huawei export licenses",
        "44",
        "Entity List 'effective May 16, 2019' (same capture) to the Osaka statement of 29 Jun 2019 = 44 days = 0.48 quarter (a partial fold).",
        "2019-07",
    )
    ep(
        "MDS-N08",
        "rescind a restrictive licensing requirement on exports to China imposed in late May and June",
        "C-3101c5690d237acf",
        "https://www.thestandard.com.hk/world/article/305946/As-trade-war-truce-with-China-holds-US-lifts-curbs-for-chip-design-software-and-ethane",
        "The Standard (Reuters): As trade-war truce with China holds, US lifts curbs for chip design software and ethane",
        "33",
        "Imposed late May and June 2025, lifted by 2-3 Jul 2025 (the article is dated 03-07-2025 HKT): about 30-35 days = 0.33-0.38 quarter.",
        "2025-07-03",
    )
    NEW["MDS-N08"].update(low="30", high="35")
    ep(
        "MDS-N09",
        "The fees originally went into effect on Oct. 14, 2025",
        "C-18ba64eb26bf7b02",
        "https://www.hklaw.com/en/insights/publications/2025/11/ustr-port-fee-suspension-what-you-need-to-know",
        "Holland & Knight: USTR port fee suspension, what you need to know",
        "18",
        "In effect 14 Oct 2025; rollback 'first announced in a Fact Sheet published by the White House on Nov. 1, 2025' (same capture): "
        "18 days = 0.20 quarter.",
        "2025-11",
    )
    spec(
        "fold.q_fast",
        ["MDS-N05", "MDS-N06", "MDS-N07", "MDS-N08", "MDS-N09"],
        cap="",
        why="""Judgement on captured dated folds:
        ZTE 53 days (0.58 q; MDS-N05, MDS-N06), Huawei 44 days (0.48 q, a partial fold; MDS-N07), EDA / ethane about 30-35 days (0.33-0.38
        q; MDS-N08), USTR port fees 18 days (0.20 q; MDS-N09): median about 0.43 q, every episode inside the range. Kept by the debate
        D-RS-MDSWEEP-01d: an episode is one realisation of the fast mode, not an estimate of it, and the four captured episodes are half
        of the record the value rested on; the other four (H200 easing, affiliates-rule stay, Entity List partial fold, 2025 licence
        suspensions) are not captured yet. Grade C, no longer B.""",
    )
    spec(
        "fold.q_fast_u",
        [],
        cap="D",
        kind="construction",
        why="""A uniform draw by construction (0|0.5|1): the fold event happens
        where the draw falls below its probability row. A copula device, not a quantity any source measures; no evidence.""",
    )
    spec(
        "conv.growth_late_share",
        ["Q4-4-003", "Q4-4-008"],
        cap="D",
        keep_old=True,
        why="""A full-range placeholder (0|0.33|1); no
        primary source states the share of the per-chip growth rate that continues after the break year: an explicit judgement.
        Captured bounds: Huawei's roadmap doubles compute from the Ascend 950 to the 960 (MDS-053) and pulls the 960DT forward to
        2027Q1 (MDS-054): growth continues in direction; nothing captured states its level after the break. The analyst yield paths
        the earlier note cited are not captured and inform nothing here.""",
    )
