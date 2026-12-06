#!/usr/bin/env bash
# Render all frames in parallel chunks and encode. Usage: ./make_video.sh [workdir] [nproc]
set -euo pipefail
WORK=${1:-/tmp/europe_frames}; NP=${2:-4}
mkdir -p "$WORK" out
N=$(python3 src/render.py info | cut -d' ' -f1)
read W H < <(python3 -c "import sys; sys.path.insert(0,'src'); from frame import W,H; print(W,H)")
pids=()
for i in $(seq 0 $((NP-1))); do
  a=$((N*i/NP)); b=$((N*(i+1)/NP))
  python3 src/render.py range $a $b "$WORK/chunk_$i.raw" & pids+=($!)
done
for p in "${pids[@]}"; do wait $p; done
cat $(for i in $(seq 0 $((NP-1))); do echo "$WORK/chunk_$i.raw"; done) | \
ffmpeg -y -loglevel error -f rawvideo -pix_fmt rgb24 -s ${W}x${H} -r 30 -i - \
  -filter_complex "[0:v]split=2[a][b];[a]scale=1080:1350:flags=lanczos,format=yuv420p[v1];[b]format=yuv420p[v2]" \
  -map "[v1]" -c:v libx264 -preset slow -crf 17 -profile:v high -movflags +faststart -colorspace bt709 -color_primaries bt709 -color_trc bt709 out/europe_switches_on_1080x1350.mp4 \
  -map "[v2]" -c:v libx264 -preset slow -crf 16 -profile:v high -movflags +faststart -colorspace bt709 -color_primaries bt709 -color_trc bt709 out/europe_switches_on_2160x2700.mp4
rm -f "$WORK"/chunk_*.raw
ls -la out/
