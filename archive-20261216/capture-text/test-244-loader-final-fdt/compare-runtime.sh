#!/usr/bin/env bash
set -euo pipefail
d=/mnt/d/capture/test-244-loader-final-fdt
for f in "$d/stock-normal/runtime.dtb" "$d/ack-recovery/runtime.dtb" \
    /mnt/d/capture/test-242-stock-boot-v2-version-control/{216,237}-0.dtb \
    /mnt/d/capture/test-241-smb5-board-audit/stock-twrp-live.dtb; do
    if [[ ! -s $f ]]; then continue; fi
    echo
    echo "$f"
    sha256sum "$f"
    fdtget -t s "$f" / model
    for key in qcom,msm-id qcom,board-id qcom,pmic-id; do
        printf '%s: ' "$key"
        fdtget -tx -d absent "$f" / "$key"
    done
    for key in linux,initrd-start linux,initrd-end; do
        printf '%s: ' "$key"
        fdtget -tx -d absent "$f" /chosen "$key" || true
    done
    printf '%s\n' 'memory nodes:'
    fdtget -l "$f" / | grep -E '^memory($|@)' | while IFS= read -r node; do
        printf '%s: ' "$node"
        fdtget -tx -d absent "$f" "/$node" reg
    done
    printf '%s\n' 'DTB selection bootargs:'
    fdtget -ts -d '' "$f" /chosen bootargs | tr ' ' '\n' | grep -E '^androidboot\.(dtb_idx|dtbo_idx)=' || :
done
