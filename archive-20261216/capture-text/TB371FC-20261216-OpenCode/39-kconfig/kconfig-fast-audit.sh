#!/bin/bash
set -euo pipefail
SRC=/mnt/aosp17/tb371fc-p0-clock-1215/align01/clean/src
CFG=/mnt/aosp17/tb371fc-p0-clock-1215/align01/clean/out/.config
OUT=/mnt/d/capture/TB371FC-20261216-OpenCode/39-kconfig
mkdir -p "$OUT"
{
  echo "=== CURRENT CONFIG"
  grep -E '^(CONFIG_(MODULE_SIG|MODULE_SIG_ALL|MODULE_SIG_FORCE|BT|BT_LE|ZRAM|ZRAM_WRITEBACK|ZRAM_MULTI_COMP|DM_SNAPSHOT|DM_VERITY|DM_VERITY_FEC|DM_DEFAULT_KEY|THERMAL_NETLINK|PSTORE_PMSG|PSTORE_RAM|PSTORE_BLK|CRYPTO_ZSTD|CRYPTO_LZO|LZ4_COMPRESS|EXFAT_FS|EXFAT_DEFAULT_IOCHARSET|DM_USER|ZSMALLOC)|# CONFIG_(MODULE_SIG|BT_LE|ZRAM_WRITEBACK|ZRAM_MULTI_COMP|DM_SNAPSHOT|DM_VERITY_FEC|THERMAL_NETLINK|PSTORE_PMSG|PSTORE_BLK|DM_USER) is not set)' "$CFG" || true
  echo "=== KCONFIG SYMBOLS"
  for sym in MODULE_SIG BT_LE ZRAM_WRITEBACK ZRAM_MULTI_COMP DM_SNAPSHOT DM_VERITY_FEC THERMAL_NETLINK PSTORE_PMSG DM_USER; do
    echo "--- $sym"
    grep -Rns -A14 -B2 -E "^[[:space:]]*(menu)?config ${sym}\b" \
      "$SRC/kernel/module/Kconfig" "$SRC/net/bluetooth/Kconfig" "$SRC/mm/Kconfig" \
      "$SRC/drivers/md/Kconfig" "$SRC/drivers/thermal/Kconfig" "$SRC/fs/pstore/Kconfig" 2>/dev/null | head -40 || true
  done
} > "$OUT/kconfig-audit-fast.txt"
cat "$OUT/kconfig-audit-fast.txt"
