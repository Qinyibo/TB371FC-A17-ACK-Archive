#!/usr/bin/env bash
set -euo pipefail
p=/mnt/d/capture/TB371FC-20261211-CODEX-A17-WIFI/venus-probe
mkdir -p "$p"
cd "$p"
out=bbb_avc_176x144_300kbps_60fps
ffmpeg -hide_banner -loglevel error -y -f lavfi -i testsrc2=size=176x144:rate=60 -frames:v 60 -pix_fmt yuv420p -c:v libx264 -preset fast -tune zerolatency -x264-params 'repeat-headers=1:aud=1:keyint=60:bframes=0' -f h264 "$out.h264"
ffprobe -v error -select_streams v:0 -show_packets -show_entries packet=size -of csv=p=0 "$out.h264" | awk 'NF { printf "%d 0 %d\n", $1, int((NR-1)*1000000/60) }' > "$out.info"
test "$(wc -l < "$out.info")" -eq 60
test "$(awk '{sum += $1} END {print sum}' "$out.info")" -eq "$(stat -c %s "$out.h264")"
sha256sum "$out.info" "$out.h264"