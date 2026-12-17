#!/usr/bin/env bash
set -euo pipefail
cd /root/ms/src
sed -n '14,46p' techpack/display/msm/sde/sde_hw_sspp.c
sed -n '/^struct sde_hw_pipe {/,/^};/p' techpack/display/msm/sde/sde_hw_sspp.h
grep -n 'config.*TRACING\|CONFIG_TRACING\|CONFIG_KPROBE_EVENTS' /root/ms/out-ksu/.config || :
