#!/bin/bash
set -euo pipefail
src=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a
find "$src/drivers" -iname '*pon*' | grep -E 'qcom|spmi'
for candidate in "$src"/drivers/{input/misc,power/reset}/*{pon,pmic}*.c; do
  [[ -f "$candidate" ]] || continue
  grep -Hn -E 'pm8998-pon|devm_reboot_mode_register|regmap_update_bits' "$candidate" || true
done
for dt in /soc@0 /soc@0/spmi@c440000 /soc@0/spmi@c440000/pmic@0/pon@800; do
  fdtget -l /var/tmp/tb371fc-pstore-check.LLcztU/base/dtb "$dt" | grep -E 'spmi|pmic|pon' || true
done
repo=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/TB371FC-ack156-qualification
w=$(mktemp -d /var/tmp/tb371fc-check-guard.XXXXXX)
aarch64-linux-gnu-gcc -O2 -static -s -Wall -Wextra -Werror -DTB371FC_RETURN_AT=14 "$repo/tools/ack-workflow/android-guard.c" -o "$w/guard"
pack=$(find /var/tmp/tb371fc-pack-quota.k8GX9s -type f -path '*/checked/bin/tb371fc-android-guard' -print -quit)
sha256sum "$w/guard" "$pack"
cmp "$w/guard" "$pack"
