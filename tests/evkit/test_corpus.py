"""The campaign corpus (pipeline.evkit.corpus): text versions of the raw layer's archived sources and an index beside them."""

import pandas as pd

from pipeline.evkit.corpus import build
from pipeline.evkit.research import grep_lines


def test_corpus_has_each_text_version_and_an_index_outside_it(tmp_path):
    (tmp_path / "raw" / "sources" / "S-aaa").mkdir(parents=True)
    (tmp_path / "raw" / "manifests").mkdir(parents=True)
    (tmp_path / "evidence" / "tables").mkdir(parents=True)
    (tmp_path / "raw" / "sources" / "S-aaa" / "payload.html").write_text("<html><body><p>Installed base of 1,234 excimer lasers in 2025.</p></body></html>")
    (tmp_path / "raw" / "sources" / "S-aaa" / "wayback.html").write_text("<html><body><p>Archived: 1,200 excimer lasers.</p></body></html>")
    cols = "source_id,url,retrieved_at,http_status,final_url,content_type,bytes,sha256,archive_path,warc_path,archive_url,access_status,live_payload,live_sha256,wayback_path,wayback_sha256,wayback_retrieved_at,error"
    row = {c: "" for c in cols.split(",")} | dict(
        source_id="S-aaa",
        url="https://example.org/a",
        content_type="text/html",
        archive_path="raw/sources/S-aaa/payload.html",
        wayback_path="raw/sources/S-aaa/wayback.html",
    )
    pd.DataFrame([row]).to_csv(tmp_path / "raw" / "manifests" / "sources.csv", index=False)
    reg = "source_id,kind,url,url_as_cited,domain,local_path,title,source_type,provenance_type,csl_json,first_cited_by,cited_by_count"
    pd.DataFrame([{c: "" for c in reg.split(",")} | dict(source_id="S-aaa", kind="url", url="https://example.org/a", title="A page")]).to_csv(
        tmp_path / "evidence" / "tables" / "sources.csv", index=False
    )
    out = tmp_path / "corpus"
    n, skipped = build(tmp_path, out, workers=1)
    assert n == 2 and not skipped
    assert sorted(p.name for p in out.iterdir()) == ["S-aaa-v1.txt", "S-aaa-v2.txt"]
    assert "1,234 excimer lasers" in (out / "S-aaa-v1.txt").read_text()
    idx = pd.read_csv(tmp_path / "corpus_index.csv")
    assert idx.to_dict("records") == [{"source_id": "S-aaa", "url": "https://example.org/a", "title": "A page"}]
    assert len(grep_lines(out, "excimer")) == 2
