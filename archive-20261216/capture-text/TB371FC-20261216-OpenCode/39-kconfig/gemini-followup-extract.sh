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
    grep -Rns -A12 -B2 -E "^(menu)?config ${sym}\b" "$SRC"/kernel "$SRC"/mm "$SRC"/fs "$SRC"/drivers "$SRC"/net "$SRC"/security "$SRC"/crypto 2>/dev/null | head -35 || true
  done
} > "$OUT/kconfig-audit.txt"
cat "$OUT/kconfig-audit.txt" | head -200
