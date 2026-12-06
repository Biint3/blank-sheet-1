#!/usr/bin/env bash
# Render "Liftoff" in parallel chunks and encode. Usage: rockets/make_video.sh [workdir] [nproc]
set -euo pipefail
WORK=${1:-/tmp/rocket_frames}; NP=${2:-4}
mkdir -p "$WORK" out
read N NAME W H < <(python3 rockets/render.py info)
pids=()
for i in $(seq 0 $((NP-1))); do
  python3 rockets/render.py range $((N*i/NP)) $((N*(i+1)/NP)) "$WORK/w_$i.raw" & pids+=($!)
done
for p in "${pids[@]}"; do wait $p; done
if [ "${LAYOUT:-}" = wide ]; then SW=1920; SH=1080; else SW=1080; SH=1350; fi   # LAYOUT=wide -> 16:9; PACE=3.5 -> long cut
X="-c:v libx264 -preset slow -profile:v high -movflags +faststart -colorspace bt709 -color_primaries bt709 -color_trc bt709"
cat $(for i in $(seq 0 $((NP-1))); do echo "$WORK/w_$i.raw"; done) | \
ffmpeg -y -loglevel error -f rawvideo -pix_fmt rgb24 -s ${W}x${H} -r 30 -i - \
  -filter_complex "[0:v]split=2[a][b];[a]scale=${SW}:${SH}:flags=lanczos,format=yuv420p[v1];[b]format=yuv420p[v2]" \
  -map "[v1]" $X -crf 17 out/${NAME}_${SW}x${SH}.mp4 \
  -map "[v2]" $X -crf 18 out/${NAME}_${W}x${H}.mp4
rm -f "$WORK"/w_*.raw
