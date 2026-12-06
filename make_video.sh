#!/usr/bin/env bash
# Render one variant in parallel chunks and encode.
# Usage: VARIANT=all|nuclear|coal|renewables ./make_video.sh [workdir] [nproc]
set -euo pipefail
WORK=${1:-/tmp/europe_frames}; NP=${2:-4}
mkdir -p "$WORK" out
read N NAME _ < <(python3 src/render.py info)
read W H < <(python3 -c "import sys; sys.path.insert(0,'src'); from frame import W,H; print(W,H)")
pids=()
for i in $(seq 0 $((NP-1))); do
  a=$((N*i/NP)); b=$((N*(i+1)/NP))
  python3 src/render.py range $a $b "$WORK/chunk_$i.raw" & pids+=($!)
done
for p in "${pids[@]}"; do wait $p; done
if [ "${LAYOUT:-}" = wide ]; then SW=1920; SH=1080; else SW=1080; SH=1350; fi   # LAYOUT=wide -> 16:9; PACE=3.5 -> long cut
X="-c:v libx264 -preset slow -profile:v high -movflags +faststart -colorspace bt709 -color_primaries bt709 -color_trc bt709"
cat $(for i in $(seq 0 $((NP-1))); do echo "$WORK/chunk_$i.raw"; done) | \
ffmpeg -y -loglevel error -f rawvideo -pix_fmt rgb24 -s ${W}x${H} -r 30 -i - \
  -filter_complex "[0:v]split=2[a][b];[a]scale=${SW}:${SH}:flags=lanczos,format=yuv420p[v1];[b]format=yuv420p[v2]" \
  -map "[v1]" $X -crf 17 out/${NAME}_${SW}x${SH}.mp4 \
  -map "[v2]" $X -crf 18 out/${NAME}_${W}x${H}.mp4
rm -f "$WORK"/chunk_*.raw
