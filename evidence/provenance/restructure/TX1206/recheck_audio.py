"""Re-transcribe exact audio windows (lane TX1206, D-RS-TX-01 item 3). Usage: recheck.py AUDIO LANG MODEL OUT.jsonl ID=hh:mm:ss-hh:mm:ss[@offset_s] ..."""
import sys, json, subprocess, tempfile, os
import mlx_whisper
audio, lang, model, out = sys.argv[1:5]
def s(t):
    h, m, x = t.split(':'); return int(h)*3600 + int(m)*60 + float(x)
with open(out, 'a') as fh:
    for spec in sys.argv[5:]:
        rid, win = spec.split('=', 1)
        off = 0.0
        if '@' in win: win, off = win.split('@'); off = float(off)
        a, b = win.split('-'); a, b = s(a) - off, s(b) - off
        with tempfile.TemporaryDirectory() as d:
            w = os.path.join(d, 'w.wav')
            subprocess.run(['ffmpeg', '-nostdin', '-loglevel', 'error', '-ss', f'{max(a,0):.2f}', '-to', f'{b:.2f}', '-i', audio, '-ac', '1', '-ar', '16000', w], check=True)
            r = mlx_whisper.transcribe(w, path_or_hf_repo=model, language=lang, condition_on_previous_text=False, temperature=0.0)
        rec = dict(id=rid, audio=os.path.basename(audio), window=win, lang=lang, model=model, text=r['text'].strip())
        fh.write(json.dumps(rec, ensure_ascii=False) + '\n'); fh.flush(); print(rec, flush=True)
