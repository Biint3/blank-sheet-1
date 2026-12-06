#!/usr/bin/env bash
# Render "Every storm since 1851" in parallel chunks and encode. Usage: storms/make_video.sh [workdir] [nproc]
# LAYOUT=portrait -> 4:5 (default is 16:9); PACE stretches the timeline.
set -euo pipefail
WORK=${1:-/tmp/storm_frames}; NP=${2:-4}
mkdir -p "$WORK" out
read N NAME W H < <(python3 storms/render.py info)
python3 -c "import sys; sys.path.insert(0,'storms'); import render; render.final_frame()"
pids=()
for i in $(seq 0 $((NP-1))); do
  python3 storms/render.py range $((N*i/NP)) $((N*(i+1)/NP)) "$WORK/s_$i.raw" & pids+=($!)
done
for p in "${pids[@]}"; do wait $p; done
if [ "${LAYOUT:-}" = portrait ]; then SW=1080; SH=1350; else SW=1920; SH=1080; fi
X="-c:v libx264 -preset slow -profile:v high -movflags +faststart -colorspace bt709 -color_primaries bt709 -color_trc bt709"
cat $(for i in $(seq 0 $((NP-1))); do echo "$WORK/s_$i.raw"; done) | \
ffmpeg -y -loglevel error -f rawvideo -pix_fmt rgb24 -s ${W}x${H} -r 30 -i - \
  -filter_complex "[0:v]split=2[a][b];[a]scale=${SW}:${SH}:flags=lanczos,format=yuv420p[v1];[b]format=yuv420p[v2]" \
  -map "[v1]" $X -crf 17 out/${NAME}_${SW}x${SH}.mp4 \
  -map "[v2]" $X -crf 18 out/${NAME}_${W}x${H}.mp4
rm -f "$WORK"/s_*.raw
