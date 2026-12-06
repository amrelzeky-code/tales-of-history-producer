#!/bin/bash
# Build stage: PROJ must contain script.json, spec.py and audio/sceneNN.wav.
# Usage: pipeline.sh PROJ            (run in the background; writes PROJ/build/status.log)
# Outputs (inside PROJ): video/<Title>_1080p.mp4, video/<Title>_720p.mp4, captions/<Title>.en.srt, reels/*.mp4, reels/reels.md
set -e
TK="$(cd "$(dirname "$0")" && pwd)"
PROJ="$(cd "$1" && pwd)"
B="$PROJ/build"; mkdir -p "$B" "$PROJ/video" "$PROJ/captions" "$PROJ/reels"
LOG="$B/status.log"; : > "$LOG"
TITLE=$(python3 -I -c "import json,sys; print(json.load(open(sys.argv[1]))['title'])" "$PROJ/script.json")
SAFE=$(echo "$TITLE" | sed 's/[^A-Za-z0-9]\+/_/g; s/^_//; s/_$//')
N=$(cd "$PROJ" && python3 -I -c "import sys,importlib.util; sys.path.insert(0,'$TK'); s=importlib.util.spec_from_file_location('spec','spec.py'); m=importlib.util.module_from_spec(s); s.loader.exec_module(m); print(int(round(m.TOTAL*24)))")
K=${RENDER_PARTS:-2}
echo "frames $N" >> "$LOG"
part() { python3 -I "$TK/render.py" "$PROJ" $1 $2 2>"$B/err$3.log" | ffmpeg -y -loglevel error -f rawvideo -pix_fmt rgb24 -s 1920x1080 -r 24 -i - -c:v libx264 -preset veryfast -crf 18 -threads 1 -pix_fmt yuv420p "$B/part$3.mp4" 2>>"$B/err$3.log"; echo "render$3 done" >> "$LOG"; }
for i in $(seq 0 $((K-1))); do part $((N*i/K)) $((N*(i+1)/K)) $i & done; wait
python3 -I "$TK/score.py" "$PROJ" >> "$LOG" 2>&1
ffmpeg -y -loglevel error -i "$B/mix_raw.wav" -af "loudnorm=I=-14:TP=-2:LRA=11,alimiter=limit=0.79:level=disabled,aresample=48000" -c:a pcm_s16le "$B/mix.wav"
: > "$B/list.txt"; for i in $(seq 0 $((K-1))); do BP="$B/part$i.mp4"; command -v cygpath >/dev/null && BP=$(cygpath -m "$BP"); echo "file '$BP'" >> "$B/list.txt"; done
ffmpeg -y -loglevel error -f concat -safe 0 -i "$B/list.txt" -i "$B/mix.wav" -map 0:v -map 1:a -c:v copy -c:a aac -b:a 256k -shortest -movflags +faststart "$B/master.mp4"
echo "master done" >> "$LOG"
DUR=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$B/master.mp4")
# 1080p sized to stay under ~380 MB; 720p small copy
VB=$(python3 -I -c "print(max(2500, min(8000, int(380*8*1024/float('$DUR') - 200))))")
ffmpeg -y -loglevel error -i "$B/master.mp4" -c:v libx264 -preset faster -b:v ${VB}k -maxrate $((VB*12/10))k -bufsize $((VB*2))k -pix_fmt yuv420p -c:a aac -b:a 192k -movflags +faststart "$PROJ/video/${SAFE}_1080p.mp4"
ffmpeg -y -loglevel error -i "$B/master.mp4" -vf scale=1280:720:flags=lanczos -c:v libx264 -preset faster -b:v 2000k -maxrate 2600k -bufsize 5000k -pix_fmt yuv420p -c:a aac -b:a 128k -movflags +faststart "$PROJ/video/${SAFE}_720p.mp4"
echo "encodes done" >> "$LOG"
python3 -I "$TK/captions.py" "$PROJ" "$PROJ/captions/${SAFE}.en.srt" >> "$LOG"
python3 -I "$TK/reels.py" "$PROJ" "$B/master.mp4" "$PROJ/captions/${SAFE}.en.srt" "$PROJ/reels" >> "$LOG"
ffmpeg -loglevel error -y -i "$PROJ/video/${SAFE}_720p.mp4" -vf "fps=1/20,scale=320:-1,tile=6x6" -frames:v 1 "$B/contact_sheet.jpg"
python3 -I "$TK/thumbnail.py" "$PROJ" --video "$PROJ/video/${SAFE}_1080p.mp4" >> "$LOG" 2>&1 || echo "thumbnail FAILED (see above)" >> "$LOG"
echo "thumbnail done" >> "$LOG"
echo "ALL DONE" >> "$LOG"
