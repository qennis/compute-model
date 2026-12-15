#!/bin/bash
# Lane FADEREACH (D-RS-FADE-06 item 12): evkit captures of every URL in the three FADEEV2 source files (http tier; evkit's own
# unblock fallback after a refusal where evkit.toml enables it). One line per URL in research/FADEEV2/capture_log.csv.
cd "$(dirname "$0")/../.."
PY=~/MATCH/.venv-uv/bin/python
LOG=research/FADEEV2/capture_log.csv
[ -f "$LOG" ] || echo '"url","result"' > "$LOG"
while read -r u; do
  case "$u" in *youtube.com*) continue;; esac
  grep -qF "\"$u\"," "$LOG" && continue
  out=$(timeout 180 $PY -m pipeline.evkit.cli capture "$u" 2>&1 | grep '^{' | tr '\n' ' ' | sed 's/"/""/g')
  echo "\"$u\",\"${out:-error}\"" >> "$LOG"
done < "$1"
