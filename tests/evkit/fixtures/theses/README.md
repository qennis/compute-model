Hand-written fixtures (2026-10-27) in the shape of CNKI KNS8S and Wanfang pages as known from their published layout.
They are NOT copies of live pages (no live page was fetched to make them); names, titles and numbers are invented.
Phase 2's `evkit theses run --probe` checks the parsers against the live sites.

Exceptions (2026-10-27, phase 2):
- `cnki_oversea_results.html` is a LIVE page: the overseas portal's (oversea.cnki.net) thesis search results for
  '光刻机 维护 中芯国际' (class id B7ZYGRCM), saved by the probe as `raw/crawl/theses/cnki_theses_2026-10/cnki_q001_p1.html.gz`,
  ungzipped, with the subscribing institution's name replaced by '某大学（已隐去）'. It carries the always-present hidden Tencent
  slider-captcha widget (opacity 0, top -1e6 px), invisible format characters between letters and the '知网' watermark spans.
- `cnki_detail_obfuscated.html` is `cnki_detail.html` with the overseas obfuscation applied by hand (Cf characters every third
  character of the abstract, '知网' watermark spans in the abstract and title).
