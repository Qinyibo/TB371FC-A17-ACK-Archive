#!/bin/bash
set -euo pipefail
base=/mnt/d/capture
stock=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-20/new-chat-6/outputs/tb371fc-overnight-20261128/run-a-001/recovery-original.img
mk=/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg
work=$(mktemp -d /var/tmp/tb371fc-183-fdt-compare.XXXXXX)
for sample in direct original; do
    case "$sample" in
        direct) img="$base/test-183-ack-direct-ufs-probe/tb371fc-direct-ufs-probe.img";;
        original) img="$stock";;
    esac
    echo "=== $sample ==="
    python3 -B "$mk/unpack_bootimg.py" --boot_img "$img" --out "$work/$sample" |
        grep -E '^(os |page |boot header|boot image header|recovery dtbo|dtb size|.* load address)'
    file "$work/$sample/kernel"
    if grep -q . "$work/$sample/dtb"; then
        fdtget -p "$work/$sample/dtb" /
        for key in qcom,msm-id qcom,board-id qcom,pmic-id compatible; do
            printf '%s ' "$key"
            if [[ "$key" == compatible ]]; then
                fdtget -ts "$work/$sample/dtb" / "$key" || true
            else
                fdtget -tx "$work/$sample/dtb" / "$key" || true
            fi
        done
        od -An -tx1 -N16 "$work/$sample/dtb"
    fi
done
printf 'Temporary unpacked location %s\n' "$work"
