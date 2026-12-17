#!/usr/bin/env bash
set -euo pipefail
cd /mnt/d/capture/TB371FC-20261211-CODEX-A17-WIFI/a17-audio-probe
ffmpeg -hide_banner -loglevel error -y -f lavfi -i 'sine=frequency=880:sample_rate=48000:duration=3' -af 'volume=0.2,pan=4.0|FL=c0|FR=c0|FC=c0|BC=c0' -c:a pcm_s16le qs42.wav