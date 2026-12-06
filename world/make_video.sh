#!/usr/bin/env bash
# Render "The atomic age" in parallel chunks and encode. Usage: world/make_video.sh [workdir] [nproc]
set -euo pipefail
WORK=${1:-/tmp/world_frames}; NP=${2:-4}
mkdir -p "$WORK" out
read N NAME W H < <(python3 world/render.py info)
pids=()
for i in $(seq 0 $((NP-1))); do
  python3 world/render.py range $((N*i/NP)) $((N*(i+1)/NP)) "$WORK/w_$i.raw" & pids+=($!)
done
for p in "${pids[@]}"; do wait $p; done
X="-c:v libx264 -preset slow -profile:v high -movflags +faststart -colorspace bt709 -color_primaries bt709 -color_trc bt709"
cat $(for i in $(seq 0 $((NP-1))); do echo "$WORK/w_$i.raw"; done) | \
ffmpeg -y -loglevel error -f rawvideo -pix_fmt rgb24 -s ${W}x${H} -r 30 -i - \
  -filter_complex "[0:v]split=2[a][b];[a]scale=1080:1350:flags=lanczos,format=yuv420p[v1];[b]format=yuv420p[v2]" \
  -map "[v1]" $X -crf 17 out/${NAME}_1080x1350.mp4 \
  -map "[v2]" $X -crf 18 out/${NAME}_2160x2700.mp4
rm -f "$WORK"/w_*.raw
