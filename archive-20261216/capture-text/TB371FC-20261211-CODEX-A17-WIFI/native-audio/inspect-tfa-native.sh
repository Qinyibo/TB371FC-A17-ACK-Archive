#!/usr/bin/env bash
set -euo pipefail
d=/mnt/d/capture/TB371FC-20261211-CODEX-A17-WIFI/native-audio
llvm=/var/tmp/tb371fc-ack17-lts-c22205f/clang-r596125/bin
"$llvm/llvm-objdump" -dr --disassemble-symbols=tfa98xx_hw_params "$d/snd-soc-tfa98xx.live.ko" > "$d/tfa-live-hwparams-disassembly.txt"
grep -nE 'cmp.*#(0x)?[a-f0-9]+|0000.*tfa98xx_hw_params' "$d/tfa-live-hwparams-disassembly.txt" | head -n 40