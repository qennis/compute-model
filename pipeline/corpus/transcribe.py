"""Transcribe earnings-call audio with local Whisper, keep the transcript, and delete the audio once the transcript is good.

Method (adapted from the OpticalTransceivers project's transcribe.py): ffmpeg to 16 kHz mono WAV, then mlx-whisper
(large-v3-turbo for English, large-v3 for Japanese) in fp16 on the Apple GPU, temperature fallback, no conditioning on previous
text; section and speaker tagging from pipeline.corpus.call_tagging. MATCH's own parts: the vocabulary prompt (semiconductor
equipment), the file layout, the turbo model for English (large-v3 leaves too little free memory on a 16 GB Mac; turbo has
4 decoder layers instead of 32 and is close to large-v3 on English speech), and the owner's rule that the audio is deleted once a
good transcript is kept.

Inputs: audio saved by the browser session under ~/Projects/MATCH_transcripts/<firm_id>/<fiscal_label>__<source>.<ext> (and its
row in transcripts_pulled_west.csv, read for the source URL). The fiscal label is kept exactly as printed; nothing here turns it
into a calendar quarter.

Outputs (one per audio file, keyed by the audio's SHA-256):
- raw/filings/west/<firm_id>/transcribed/<fiscal_label>__whisper-<model>__<sha16>.json: the transcript with segments,
  timestamps, sections, the PROVENANCE warning, the audio's hash, size, duration and source, and the quality checks;
- build/corpus_text/west/<firm_id>/<sha16>.txt.gz: plain text;
- raw/manifests/transcripts_audio.csv (committed): one row per audio file: its hash, size, duration, source, the transcript's
  path and hash, the checks, and whether and when the audio was deleted.

The audio is deleted only when every check in `quality` passes; otherwise it is kept and the row says why. Before deleting,
the manifest row (with the audio's hash) is written and flushed, so the record of what was transcribed survives the file.

Run: nice -n 15 <a python with mlx-whisper> -m pipeline.corpus.transcribe [--limit N] [--keep-audio]
(PYTHONPATH=. from the MATCH root; the inbox is $MATCH_TRANSCRIPT_INBOX, default ~/Projects/MATCH_transcripts).
"""

from __future__ import annotations

import argparse
import csv
import datetime
import gzip
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from pipeline.corpus.call_tagging import speaker_announcements, tag_segments

ROOT = Path(__file__).resolve().parents[2]
INBOX = Path(os.environ.get("MATCH_TRANSCRIPT_INBOX") or Path.home() / "Projects" / "MATCH_transcripts")
PULLED_CSV = INBOX / "transcripts_pulled_west.csv"
OUT_RAW = ROOT / "raw" / "filings" / "west"
OUT_TEXT = ROOT / "build" / "corpus_text" / "west"
MANIFEST = ROOT / "raw" / "manifests" / "transcripts_audio.csv"
AUDIO_EXT = {".mp3", ".m4a", ".mp4", ".webm", ".ts", ".wav", ".aac", ".ogg", ".mov", ".m4v", ".flac"}

MODELS = {"en": "mlx-community/whisper-large-v3-turbo", "ja": "mlx-community/whisper-large-v3-mlx"}


def model_for(language_hint: str | None) -> str:
    """The Whisper model for a language hint (Japanese or English)."""
    return MODELS["ja"] if language_hint == "ja" else MODELS["en"]


def model_tag(model: str) -> str:
    """ "mlx-community/whisper-large-v3-turbo" -> "large-v3-turbo"."""
    return model.split("/")[-1].removeprefix("whisper-").removesuffix("-mlx")


PROVENANCE = (
    "MACHINE TRANSCRIPT -- lossy rendering of speech, NOT a verbatim source. A quote may match this text exactly and still "
    "misrender what was said. Any quote used in print must be checked against the audio at its segment timestamp first "
    "(the audio may have been deleted after transcription: its SHA-256 and source URL are recorded to re-obtain it)."
)
PROMPT_EN = (
    "This is a semiconductor earnings call. Terms used include ASML, EUV, DUV, High-NA, immersion lithography, etch, deposition, "
    "ALD, CVD, PVD, CMP, metrology, inspection, wafer fab equipment, WFE, DRAM, NAND, HBM, foundry, logic, advanced packaging, "
    "CoWoS, hybrid bonding, TCB, TSMC, Samsung, SK hynix, Micron, Intel, SMIC, CXMT, YMTC, Huawei, China, export controls, BIS, "
    "Entity List, backlog, bookings, gross margin, installed base, NdFeB, rare earth, gallium."
)
PROMPT_JA = "半導体製造装置の決算説明会です。EUV、露光、エッチング、成膜、洗浄、検査、HBM、DRAM、NAND、中国、輸出規制、受注、売上。"

MANIFEST_COLS = [
    "audio_path",
    "audio_sha256",
    "audio_bytes",
    "duration_s",
    "firm_id",
    "fiscal_label",
    "source_url",
    "transcript_path",
    "transcript_sha256",
    "language",
    "n_segments",
    "words",
    "checks",
    "good",
    "audio_deleted_at",
    "transcribed_at",
    "model",
    "note",
]


def sha256(path: Path) -> str:
    """SHA-256 hex digest of a file, read in 1 MiB chunks."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def probe_duration(path: Path) -> float | None:
    """The audio's duration in seconds from ffprobe, or None."""
    cp = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)], capture_output=True, text=True)
    try:
        return float(cp.stdout.strip())
    except ValueError:
        return None


def to_wav(src: Path, dst: Path) -> None:
    """Convert audio to 16 kHz mono 16-bit WAV with ffmpeg."""
    cp = subprocess.run(
        ["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(src), "-vn", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", str(dst)],
        capture_output=True,
        text=True,
    )
    if cp.returncode != 0:
        raise RuntimeError(f"ffmpeg failed on {src.name}: {cp.stderr.strip()[:300]}")


def quality(segments: list[dict], duration_s: float | None) -> dict:
    """The checks a transcript must pass before its audio may be deleted. Each is a fact about the transcript alone."""
    words = sum(len((s.get("text") or "").split()) for s in segments)
    cjk = sum(len(re.findall(r"[぀-ヿ一-鿿]", s.get("text") or "")) for s in segments)
    end = max((s["end"] for s in segments), default=0.0)
    checks: dict[str, object] = {"words": words, "cjk_chars": cjk, "last_end_s": round(end, 1), "duration_s": round(duration_s, 1) if duration_s else None}
    minutes = (duration_s or end) / 60 or 1
    # coverage: the transcript reaches the end of the recording (calls end with an operator's closing, music may trail)
    checks["coverage_ok"] = duration_s is not None and duration_s > 0 and end >= min(duration_s - 120, 0.95 * duration_s)
    # rate: speech of a call is roughly 100-200 words a minute (Japanese counted in characters, roughly 250-450 a minute)
    rate = (cjk / minutes) if cjk > words else (words / minutes)
    checks["rate"] = round(rate, 1)
    checks["rate_ok"] = (150 <= rate <= 700) if cjk > words else (60 <= rate <= 260)
    # gaps: no 5-minute stretch with no text (a dropped stretch or a hallucinated silence)
    starts = sorted(s["start"] for s in segments if (s.get("text") or "").strip())
    gaps = [b - a for a, b in zip([0.0] + starts, starts + [duration_s or end])]
    max_gap = round(max(gaps, default=0.0), 1)
    checks["max_gap_s"] = max_gap
    checks["gaps_ok"] = max_gap < 300
    # loops: Whisper's failure mode is one line repeated; no segment text may repeat 4+ times in a row
    run, worst, prev = 1, 1, None
    for s in segments:
        t = (s.get("text") or "").strip().lower()
        run = run + 1 if t and t == prev else 1
        worst, prev = max(worst, run), t
    checks["max_repeat"] = worst
    checks["loops_ok"] = worst < 4
    checks["all_ok"] = all(checks[k] for k in ("coverage_ok", "rate_ok", "gaps_ok", "loops_ok"))
    return checks


def parse_name(path: Path) -> tuple[str, str]:
    """(firm_id, fiscal_label) from <inbox>/<firm_id>/<fiscal_label>__<source>.<ext>; the label kept as printed."""
    return path.parent.name, path.stem.split("__")[0]


def source_urls() -> dict[tuple[str, str], str]:
    """Source URLs of the saved audio, keyed by (firm_id, file name)."""
    if not PULLED_CSV.exists():
        return {}
    with open(PULLED_CSV, newline="", encoding="utf-8") as f:
        return {(r["firm_id"], r["saved_as"].split("/")[-1]): r.get("source_url", "") for r in csv.DictReader(f) if r.get("saved_as")}


def manifest_rows() -> list[dict]:
    """The transcript manifest's rows ([] when there is none)."""
    if not MANIFEST.exists():
        return []
    with open(MANIFEST, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write_manifest(rows: list[dict]) -> None:
    """Write the transcript manifest atomically."""
    tmp = MANIFEST.with_suffix(".csv.part")
    with open(tmp, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=MANIFEST_COLS, quoting=csv.QUOTE_ALL, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, MANIFEST)


def write_atomic(path: Path, data: bytes) -> None:
    """Write bytes to a path through a temporary file and a rename."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), suffix=".part")
    with os.fdopen(fd, "wb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


MIN_FREE_PCT = 50  # the model needs 2-4 GB on top of whatever else runs; below this the load pushes the Mac into swap


def free_memory_pct() -> int:
    """Free memory percentage from macOS memory_pressure (0 when unreadable)."""
    out = subprocess.run(["memory_pressure"], capture_output=True, text=True).stdout.strip().splitlines()
    m = re.search(r"(\d+)%", out[-1]) if out else None
    return int(m.group(1)) if m else 0


def transcribe_one(audio: Path, language_hint: str | None) -> dict:
    """Whisper's transcription of one audio file (converted to WAV first)."""
    import mlx_whisper

    with tempfile.TemporaryDirectory() as td:
        wav = Path(td) / "audio.wav"
        to_wav(audio, wav)
        return mlx_whisper.transcribe(
            str(wav),
            path_or_hf_repo=model_for(language_hint),
            language=language_hint,
            initial_prompt=PROMPT_JA if language_hint == "ja" else PROMPT_EN,
            temperature=(0.0, 0.2, 0.4, 0.6, 0.8, 1.0),
            condition_on_previous_text=False,
            word_timestamps=False,
            verbose=None,
        )


def language_of(firm_id: str) -> str | None:
    """The call's language when the firm's market fixes it (Japanese firms brief in Japanese; English calls are detected)."""
    try:
        import yaml

        firms = yaml.safe_load((ROOT / "configs" / "corpus_ir_west.yaml").read_text())["firms"]
        return "ja" if firms.get(firm_id, {}).get("market") == "jp" else None
    except Exception:
        return None


def run(limit: int | None, keep_audio: bool) -> int:
    """Transcribe the inbox's audio not yet transcribed (up to `limit`); returns how many were transcribed."""
    rows = manifest_rows()
    done = {r["audio_sha256"] for r in rows if r.get("transcript_path")}
    urls = source_urls()
    todo = sorted(p for p in INBOX.glob("*/*") if p.suffix.lower() in AUDIO_EXT and p.is_file())
    n = 0
    for audio in todo:
        if limit is not None and n >= limit:
            break
        firm, label = parse_name(audio)
        digest = sha256(audio)
        if digest in done:
            continue
        if free_memory_pct() < MIN_FREE_PCT:
            print(f"waiting: free memory {free_memory_pct()}% < {MIN_FREE_PCT}%; {audio.name} left for a later run", flush=True)
            break
        size, dur = audio.stat().st_size, probe_duration(audio)
        started = time.time()
        lang = language_of(firm)
        model = model_for(lang)
        result = transcribe_one(audio, lang)
        segments, qa_at = tag_segments(result.get("segments") or [])
        checks = quality(segments, dur)
        now = datetime.datetime.now(datetime.UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
        payload = {
            "schema": 1,
            "PROVENANCE": PROVENANCE,
            "extractor": f"whisper:{model_tag(model)}",
            "model": model,
            "firm_id": firm,
            "fiscal_label_as_printed": label,
            "source_url": urls.get((firm, audio.name), ""),
            "audio_file": audio.name,
            "audio_sha256": digest,
            "audio_bytes": size,
            "duration_s": dur,
            "language": result.get("language"),
            "qa_boundary_s": qa_at,
            "quality": checks,
            "speaker_announcements": speaker_announcements(segments),
            "initial_prompt": PROMPT_JA if lang == "ja" else PROMPT_EN,
            "transcribed_at": now,
            "elapsed_s": round(time.time() - started, 1),
            "segments": segments,
        }
        body = json.dumps(payload, ensure_ascii=False, indent=1).encode()
        out = OUT_RAW / firm / "transcribed" / f"{label}__whisper-{model_tag(model)}__{digest[:16]}.json"
        write_atomic(out, body)
        text = "\n".join(s["text"] for s in segments)
        write_atomic(OUT_TEXT / firm / f"{digest[:16]}.txt.gz", gzip.compress(text.encode(), mtime=0))
        row = {
            "audio_path": str(audio),
            "audio_sha256": digest,
            "audio_bytes": size,
            "duration_s": dur,
            "firm_id": firm,
            "fiscal_label": label,
            "source_url": payload["source_url"],
            "transcript_path": str(out.relative_to(ROOT)),
            "transcript_sha256": hashlib.sha256(body).hexdigest(),
            "language": payload["language"],
            "n_segments": len(segments),
            "words": checks["words"],
            "checks": json.dumps(checks, sort_keys=True),
            "good": int(checks["all_ok"]),
            "audio_deleted_at": "",
            "transcribed_at": now,
            "model": model,
            "note": "" if checks["all_ok"] else "audio kept: a quality check failed",
        }
        rows.append(row)
        write_manifest(rows)  # the audio's hash is on disk before the audio can go
        if checks["all_ok"] and not keep_audio:
            audio.unlink()
            row["audio_deleted_at"] = datetime.datetime.now(datetime.UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
            write_manifest(rows)
        print(
            f"{firm} {label}: {checks['words']} words, {dur and round(dur / 60)} min, good={checks['all_ok']}, "
            f"{round(time.time() - started)} s{', audio deleted' if row['audio_deleted_at'] else ''}",
            flush=True,
        )
        n += 1
    return n


def main(argv: list[str] | None = None) -> int:
    """Command line for the transcription pass."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--limit", type=int)
    ap.add_argument("--keep-audio", action="store_true", help="never delete audio (for a test run)")
    a = ap.parse_args(argv)
    print(f"transcribed {run(a.limit, a.keep_audio)} file(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
