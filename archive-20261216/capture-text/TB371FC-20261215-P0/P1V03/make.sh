#!/bin/bash
set -euo pipefail
for codec in h264 hevc; do
 if [[ $codec == hevc ]]; then
  flags=(-c:v libx265 -x265-params pools=4:frame-threads=2:bframes=3:keyint=30:min-keyint=30:open-gop=0:scenecut=0:log-level=error -tag:v hvc1)
 else
  flags=(-c:v libx264 -x264-params bframes=3:keyint=30:min-keyint=30:open-gop=0:scenecut=0)
 fi
 ffmpeg -nostdin -loglevel error -f lavfi -i testsrc2=size=1918x1078:rate=30 -an -frames:v 120 "${flags[@]}" -preset veryfast -threads 4 -crf 23 -pix_fmt yuv420p "$codec.mp4"
 ffprobe -v error -select_streams v:0 -show_entries stream=codec_name,profile,width,height,has_b_frames,nb_frames,r_frame_rate,level -of csv "$codec.mp4"
 ffmpeg -nostdin -v error -threads 4 -i "$codec.mp4" -pix_fmt yuv420p -f framehash -hash sha256 "$codec.hash"
done
