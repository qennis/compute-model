"""CN corpus pull: offline tests (no network) of the title classifiers, the feed parsers, the store and the coverage builder.

Fixtures are verbatim slices of live responses captured on 2026-10-26 (cninfo titles, an HKEX row, a 互动易 row, an e互动 item).
"""

from __future__ import annotations

import csv
import json
from datetime import date

from pipeline.corpus import cn, cn_coverage, cn_net, cn_text

SNS_ITEM = """<div class="m_feed_item" style="display: flex"><input type="hidden" id="currentPage" value="1" /></div>
<div class="m_feed_item m_question" id="item-1797495"><div class="m_feed_line"></div><div class="m_feed_detail">
<div class="m_feed_cnt "><div class="m_feed_txt" id="m_feed_txt-1797495">
<a href='user.do?uid=173884' >:中芯国际(688981)</a>董秘您好，请问贵公司的三季度业绩报告什么时候披露？
</div><div class="m_feed_from"><span>2026年10月20日 12:06</span></div></div></div></div>"""

IRM_PAGE = {
    "pageNo": 1,
    "pageSize": 10,
    "total": 45,
    "totalPage": 5,
    "rows": [
        {
            "indexId": "2385967772115189760",
            "contentType": 11,
            "mainContent": "请问公司产能利用率如何？",
            "pubDate": 1792499207000,
            "attachedContent": "感谢关注，详见定期报告。",
            "attachedAuthor": "北方华创",
            "attachedPubDate": 1792543384000,
        }
    ],
}


def test_periodic_titles():
    assert cn.classify_periodic("中芯国际2024年年度报告") == ("annual_report", "FY2024")
    assert cn.classify_periodic("中芯国际2024年年度报告摘要") is None
    assert cn.classify_periodic("港股公告：2025年年报") is None
    assert cn.classify_periodic("北方华创：2023年半年度报告") == ("half_year_report", "H1-2023")
    assert cn.classify_periodic("2022年第一季度报告") == ("q1_report", "Q1-2022")
    assert cn.classify_periodic("2021年第三季度报告（更正后）") == ("q3_report", "Q3-2021")
    assert cn.classify_periodic("关于2021年年度报告的更正公告") is None
    assert cn.classify_periodic("2020年年度报告（英文版）") is None


def test_ir_titles():
    assert cn.classify_ir("002371北方华创投资者关系管理信息20250512", relation_feed=True) == "ir_activity_record"
    assert cn.classify_ir("002371北方华创业绩说明会、路演活动信息20230531", relation_feed=True) == "ir_activity_record"
    assert cn.classify_ir("关于2023年度业绩说明会召开情况的公告") == "results_briefing"
    assert cn.classify_ir("关于召开2024年半年度业绩说明会的公告") == "briefing_notice"
    assert cn.classify_ir("中芯国际关于召开2026年第二季度业绩说明会的预告公告") == "briefing_notice"
    assert cn.classify_ir("投资者关系管理制度") is None
    assert cn.classify_ir("中微公司2024年5月投资者关系活动记录表") == "ir_activity_record"


def test_ipo_titles():
    assert cn.classify_ipo_title("华虹半导体有限公司首次公开发行股票并在科创板上市招股说明书") == "prospectus"
    assert cn.classify_ipo_title("首次公开发行股票并在科创板上市招股意向书附录") is None
    assert cn.classify_ipo_title("关于2023年年度报告的信息披露监管问询函的回复公告") == "inquiry_reply"
    assert cn.classify_ipo_title("关于首次公开发行股票招股说明书的提示性公告") is None


def test_hkex_rows():
    lt = "Financial Statements&#x2f;ESG Information - [Interim&#x2f;Half-Year Report]"
    assert cn.hk_classify(lt, "2026 Interim Report") == "hk_interim_report"
    assert cn.hk_period("hk_interim_report", "2026 Interim Report", "2026-09-03") == "H1-2026"
    assert cn.hk_classify("Financial Statements&#x2f;ESG Information - [Annual Report]", "2025 Annual Report") == "hk_annual_report"
    assert cn.hk_period("hk_annual_report", "2025 Annual Report", "2026-04-08") == "FY2025"
    assert cn.hk_classify("Financial Statements&#x2f;ESG Information - [Environmental, Social and Governance Information/Report]", "2025 ESG Report") is None
    assert cn.hk_classify("Announcements and Notices - [Quarterly Results]", "x") == "hk_results"
    assert cn.hk_period("hk_results", "UNAUDITED RESULTS FOR THE THIRD QUARTER ENDED 30 SEPTEMBER 2025", "2025-11-13") == "Q3-2025"
    assert cn.hk_period("hk_results", "ANNUAL RESULTS ANNOUNCEMENT FOR THE YEAR ENDED 31 DECEMBER 2024", "2025-03-27") == "FY2024"


def test_feed_parsers():
    items = cn.sns_page_items(SNS_ITEM)
    assert len(items) == 1 and "三季度业绩报告" in items[0]["question"] and items[0]["date"] == "2026年10月20日"
    assert cn.epoch_ms_date("1792499207000") == "2026-10-20"
    text = cn_text.irm_text(json.dumps(IRM_PAGE, ensure_ascii=False).encode())
    assert "问：请问公司产能利用率如何？" in text and "答（北方华创，2026-10-21）：感谢关注" in text


def test_store_append_only(tmp_path):
    st = cn_net.Store(tmp_path / "m.csv", tmp_path / "raw", tmp_path / "f.csv")
    meta = {
        "url": "http://x/a.pdf",
        "final_url": "http://x/a.pdf",
        "http_status": 200,
        "content_type": "application/pdf",
        "firm_id": "smic",
        "doc_type": "annual_report",
        "period": "FY2024",
        "language": "zh",
        "verified_id": "v",
        "source": "cninfo",
        "title": "t",
        "pub_date": "2025-03-28",
    }
    r1 = st.put_bytes(b"%PDF-1.4 hello" * 30, meta)
    r2 = st.put_bytes(b"%PDF-1.4 hello" * 30, {**meta, "url": "http://y/a.pdf"})  # same bytes, second URL: no second copy
    assert r1["path"] == r2["path"] and r1["path"].endswith(".pdf")
    assert len(list((tmp_path / "raw" / "smic" / "annual_report").glob("*.pdf"))) == 1
    st2 = cn_net.Store(tmp_path / "m.csv", tmp_path / "raw", tmp_path / "f.csv")  # resumable: reloads the manifest
    assert st2.has_url("http://x/a.pdf") and st2.has_url("http://y/a.pdf") and st2.bytes_used() == 14 * 30
    with open(tmp_path / "m.csv", newline="") as fh:
        assert list(csv.DictReader(fh))[0]["sha256"] == r1["sha256"]
    st.put_bytes(b"%PDF-1.4 other" * 30, {**meta, "url": "http://z/b.pdf", "title": "RESULTS, 2025\nFOR THE YEAR"})
    lines = (tmp_path / "m.csv").read_text().splitlines()
    assert len(lines) == 4 and all(ln.startswith('"') and ln.endswith('"') for ln in lines)  # all quoted, one row per line
    assert '"RESULTS, 2025 FOR THE YEAR"' in lines[-1]


def test_coverage_rows():
    today = date(2026, 10, 26)
    assert cn_coverage.expected_periods("FY", today)[0] == "FY2025" and cn_coverage.expected_periods("FY", today)[-1] == "FY2018"
    assert cn_coverage.expected_periods("Q3", today)[0] == "Q3-2026"
    assert cn_coverage.not_due_yet("Q3-2026", today) and not cn_coverage.not_due_yet("H1-2026", today)
    firms = [{"id": "amec", "tier": 1, "a_tickers": ["688012.SH"], "hk_tickers": []}, {"id": "cxmt", "tier": 1, "a_tickers": [], "hk_tickers": []}]
    man = [
        {"firm_id": "amec", "doc_type": "annual_report", "period": "FY2019", "source": "cninfo"},
        {"firm_id": "amec", "doc_type": "annual_report", "period": "FY2024", "source": "cninfo"},
    ]
    rows = cn_coverage.build_rows(firms, man, [], {}, today)
    ar = {r["period"]: r for r in rows if r["firm_id"] == "amec" and r["doc_class"] == "annual_report"}
    assert ar["FY2024"]["found"] == 1 and ar["FY2018"]["reason"].startswith("before A-share listing")
    assert ar["FY2022"]["found"] == 0 and "not located" in ar["FY2022"]["reason"]
    q3 = [r for r in rows if r["doc_class"] == "q3_report" and r["period"] == "Q3-2026"][0]
    assert q3["reason"].startswith("not yet published")
    assert any(r["firm_id"] == "cxmt" and r["reason"].startswith("not listed") for r in rows)


def test_hk_results_not_report():
    lt = "Announcements and Notices - [Interim Results]"
    assert cn.hk_classify(lt, "ANNOUNCEMENT OF 2026 INTERIM RESULTS") == "hk_results"
    assert cn.hk_period("hk_results", "SMIC REPORTS UNAUDITED RESULTS FOR THE THREE MONTHS ENDED DECEMBER 31, 2018", "2019-02-14") == "Q4-2018"
    assert cn.hk_period("hk_results", "SMIC REPORTS UNAUDITED RESULTS FOR THE THREE MONTHS ENDED MARCH 31, 2025", "2025-05-08") == "Q1-2025"
    combo = "Financial Statements&#x2f;ESG Information - [Annual Report &#x2f; Environmental, Social and Governance Information&#x2f;Report]"
    assert cn.hk_classify(combo, "Annual Report 2024") == "hk_annual_report"
    assert cn.hk_classify("Announcements and Notices - [Final Results / Dividend or Distribution]", "x") == "hk_results"


def test_memory_gate_parse():
    sw = "total = 3072.00M  used = 2265.75M  free = 806.25M  (encrypted)"
    assert cn.parse_memory_state(sw, "System-wide memory free percentage: 42%") == (2265.75 / 1024, 42.0)
    assert cn.parse_memory_state("total = 6144.00M  used = 5.50G  free = 0.5G", "")[0] == 5.5


def test_roadshow_text():
    page = {
        "activity": {"id": 36009, "title": "中微公司2025年第三季度业绩说明会", "startDate": "2025-10-30 00:00:00"},
        "kind": "answers",
        "response": {
            "datas": [
                {
                    "total": 1,
                    "records": [
                        {
                            "questionContent": "公司前三季度mocvd收入多少呢？",
                            "content": "感谢关注，详见三季报。",
                            "guestName": "刘方",
                            "guestTitle": "副总经理、董事会秘书",
                            "updTime": "2025-10-30 15:30:00",
                        }
                    ],
                }
            ]
        },
    }
    t = cn_text.roadshow_text(json.dumps(page, ensure_ascii=False).encode())
    assert t.startswith("[中微公司2025年第三季度业绩说明会 2025-10-30 activity=36009]")
    assert "问：公司前三季度mocvd收入多少呢？\n答（刘方，副总经理、董事会秘书，2025-10-30 15:30）：感谢关注" in t
    assert cn.roadshow_activity_date({"startDate": "2025-10-30 00:00:00", "startTime": "1970-01-01 15:00:00"}) == "2025-10-30"


def test_skip_steps():
    called = []
    p = cn.Puller(None, None, {}, skip_steps=("periodic",))
    p.run_step({"id": "jcet"}, "periodic:600584:annual_report", lambda: called.append(1))
    assert called == [] and p.state == {}


def test_tier2_since():
    st = {
        "jcet:periodic:600584:annual_report:since2024": {"ok": True},
        "jcet:periodic:600584:annual_report:since2022": {"ok": True},
        "nexchip:periodic:688249": {"ok": True},
    }
    assert cn_coverage.tier2_since(st, "jcet", "annual_report") == 2022
    assert cn_coverage.tier2_since(st, "jcet", "q1_report") is None
    assert cn_coverage.tier2_since(st, "nexchip", "q1_report") == 0
