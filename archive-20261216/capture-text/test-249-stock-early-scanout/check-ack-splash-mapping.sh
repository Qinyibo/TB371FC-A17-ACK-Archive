#!/usr/bin/env bash
set -euo pipefail
d=/mnt/d/capture/test-249-stock-early-scanout
dtc -q -I dtb -O dts /mnt/d/capture/test-247-direct-keys-probe/runtime.dtb -o "$d/ack247-live.dts"
grep -n -E '9c000000|9e300000|memory@|cont.splash|disp.rdump' "$d/ack247-live.dts" | head -n 30
grep -n -E 'preserve_boot_args|record_mmu_state' /var/tmp/tb371fc-222-fbe-quota.kgMWlt/source/arch/arm64/kernel/head.S
