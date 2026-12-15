"""The capture index's hash chain holds when several processes capture into one store at once (campaigns in parallel)."""

import multiprocessing as mp
from pathlib import Path
from types import SimpleNamespace

from pipeline.evkit.capture import Store


def _writer(root: str, k: int, n: int) -> None:
    s = Store(Path(root))
    for i in range(n):
        s._index_append(
            SimpleNamespace(capture_id=f"C-{k:02d}{i:04d}", payload_sha256=f"{k}-{i}", url="https://example.org/", fetched_at="2026-10-22T00:00:00Z")
        )


def test_parallel_appends_keep_the_chain(tmp_path):
    ps = [mp.get_context("spawn").Process(target=_writer, args=(str(tmp_path), k, 40)) for k in range(4)]
    for p in ps:
        p.start()
    for p in ps:
        p.join()
    assert len(Store(tmp_path).index()) == 160  # index() raises if the chain is broken
