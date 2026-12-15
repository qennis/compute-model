"""pipeline.corpus.transcribe: the quality checks that decide whether a call's audio may be deleted (no model, no audio)."""

from __future__ import annotations

from pathlib import Path

from pipeline.corpus import transcribe as T


def _segs(n: int, step: float = 10.0, text: str = "we saw strong demand for lithography systems in the quarter today") -> list[dict]:
    return [{"start": i * step, "end": i * step + step, "text": f"{text} {i}"} for i in range(n)]


def test_a_complete_call_passes():
    c = T.quality(_segs(360), 3600.0)  # an hour, 12 words every 10 s = 72 words a minute
    assert c["all_ok"] and c["coverage_ok"] and c["rate_ok"] and c["gaps_ok"] and c["loops_ok"]


def test_a_transcript_that_stops_early_keeps_the_audio():
    c = T.quality(_segs(180), 3600.0)  # ends at 30 minutes of 60
    assert not c["coverage_ok"] and not c["all_ok"]


def test_a_long_silent_stretch_fails():
    segs = _segs(100) + [{"start": 2000.0 + i * 10, "end": 2010.0 + i * 10, "text": f"later remarks {i} on demand"} for i in range(160)]
    c = T.quality(segs, 3600.0)
    assert c["max_gap_s"] >= 300 and not c["gaps_ok"] and not c["all_ok"]


def test_a_repetition_loop_fails():
    segs = _segs(355) + [{"start": 3550.0 + i, "end": 3551.0 + i, "text": "Thank you."} for i in range(5)]
    c = T.quality(segs, 3600.0)
    assert c["max_repeat"] == 5 and not c["loops_ok"] and not c["all_ok"]


def test_japanese_is_counted_in_characters():
    segs = [
        {"start": i * 10.0, "end": i * 10.0 + 10, "text": "当社の半導体製造装置の受注は中国向けを中心に堅調に推移しました" * 2 + str(i)} for i in range(360)
    ]
    c = T.quality(segs, 3600.0)
    assert c["cjk_chars"] > c["words"] and c["rate_ok"] and c["all_ok"]


def test_no_duration_never_counts_as_covered():
    assert not T.quality(_segs(360), None)["all_ok"]


def test_names_keep_the_label_as_printed():
    assert T.parse_name(Path("/x/MATCH_transcripts/asml/FY2025Q4__asml_webcast_audio.mp3")) == ("asml", "FY2025Q4")


def test_english_uses_turbo_and_japanese_large_v3():
    assert T.model_tag(T.model_for(None)) == "large-v3-turbo"
    assert T.model_tag(T.model_for("ja")) == "large-v3"
