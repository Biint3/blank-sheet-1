#!/usr/bin/env bash
# Render a long 16:9 cut without storing raw frames: each chunk is encoded as it is rendered, then the
# chunks are joined.  Usage: [NARR=...] [FUTURE=1] [VARIANT=...] ./make_long.sh <src/render.py|world/render.py|rockets/render.py> [workdir] [nproc]
set -euo pipefail
R=$1; WORK=${2:-/tmp/long_frames}; NP=${3:-4}
export LAYOUT=wide PACE=${PACE:-3.5}
mkdir -p "$WORK" out
read N NAME _ < <(python3 $R info)
W=2560; H=1440
X="-c:v libx264 -preset slow -profile:v high -threads 2 -colorspace bt709 -color_primaries bt709 -color_trc bt709"
pids=()
for i in $(seq 0 $((NP-1))); do
  ( python3 $R range $((N*i/NP)) $((N*(i+1)/NP)) /dev/stdout | \
    ffmpeg -y -loglevel error -f rawvideo -pix_fmt rgb24 -s ${W}x${H} -r 30 -i - \
      -filter_complex "[0:v]split=2[a][b];[a]scale=1920:1080:flags=lanczos,format=yuv420p[v1];[b]format=yuv420p[v2]" \
      -map "[v1]" $X -crf 17 "$WORK/a_$i.mp4" -map "[v2]" $X -crf 18 "$WORK/b_$i.mp4" ) & pids+=($!)
done
for p in "${pids[@]}"; do wait $p; done
for k in a b; do
  for i in $(seq 0 $((NP-1))); do echo "file '$WORK/${k}_$i.mp4'"; done > "$WORK/$k.txt"
done
ffmpeg -y -loglevel error -f concat -safe 0 -i "$WORK/a.txt" -c copy -movflags +faststart out/${NAME}_1920x1080.mp4
ffmpeg -y -loglevel error -f concat -safe 0 -i "$WORK/b.txt" -c copy -movflags +faststart out/${NAME}_${W}x${H}.mp4
rm -f "$WORK"/[ab]_*.mp4 "$WORK"/[ab].txt
