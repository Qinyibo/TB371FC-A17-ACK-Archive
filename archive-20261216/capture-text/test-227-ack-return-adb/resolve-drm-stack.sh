#!/bin/bash
set -euo pipefail
src=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a
out=$(cat /mnt/d/capture/test-222-ack-fbe-quota/kernel-out.txt)
export PATH=/var/tmp/tb371fc-ack17-lts-c22205f/clang-r596125/bin:$PATH
if [[ -e "$out/vmlinux" ]]; then
    "$src/scripts/faddr2line" "$out/vmlinux" \
       drm_atomic_helper_swap_state+0x78/0x3bc drm_atomic_helper_shutdown+0xa4/0x144 msm_kms_shutdown+0x34/0x40
fi
grep -n -A 16 -B 12 'wait_for_completion_interruptible' "$src/drivers/gpu/drm/drm_atomic_helper.c" | head -65
