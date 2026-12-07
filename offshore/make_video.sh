#!/usr/bin/env bash
# Render "Wind at sea" in parallel chunks, encoding while rendering (no raw frames kept on disk).
# Usage: offshore/make_video.sh [workdir] [nproc]     LAYOUT=wide -> 16:9 (default is 4:5)
set -euo pipefail
WORK=${1:-/tmp/offshore_frames}; NP=${2:-4}
mkdir -p "$WORK" out
[ -f offshore/base.npz ] || python3 offshore/base.py
read N NAME W H < <(python3 offshore/render.py info)
pids=()
for i in $(seq 0 $((NP-1))); do
  ( python3 offshore/render.py range $((N*i/NP)) $((N*(i+1)/NP)) /dev/stdout | \
    ffmpeg -y -loglevel error -f rawvideo -pix_fmt rgb24 -s ${W}x${H} -r 30 -i - \
      -c:v libx264 -preset fast -crf 10 -pix_fmt yuv444p "$WORK/c_$i.mkv" ) & pids+=($!)
done
for p in "${pids[@]}"; do wait $p; done
for i in $(seq 0 $((NP-1))); do echo "file '$WORK/c_$i.mkv'"; done > "$WORK/list.txt"
if [ "${LAYOUT:-}" = wide ]; then SW=1920; SH=1080; else SW=1080; SH=1350; fi
X="-c:v libx264 -preset slow -profile:v high -movflags +faststart -colorspace bt709 -color_primaries bt709 -color_trc bt709"
ffmpeg -y -loglevel error -f concat -safe 0 -i "$WORK/list.txt" \
  -filter_complex "[0:v]split=2[a][b];[a]scale=${SW}:${SH}:flags=lanczos,format=yuv420p[v1];[b]format=yuv420p[v2]" \
  -map "[v1]" $X -crf 17 out/${NAME}_${SW}x${SH}.mp4 \
  -map "[v2]" $X -crf 18 out/${NAME}_${W}x${H}.mp4
rm -f "$WORK"/c_*.mkv "$WORK/list.txt"
