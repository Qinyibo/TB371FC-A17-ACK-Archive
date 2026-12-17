set -euo pipefail
p=/mnt/d/capture/test-246-stock-kernel-gzip-control/runtime.dtb
out=/mnt/d/capture/test-281-native-fast-persistent/dot-adsp-probe-6
for addr in 34 35 36 37; do
  n="/soc/i2c@884000/tfa98xx@$addr"
  echo "$n"
  fdtget -p "$p" "$n" | while read -r k; do
    printf '  %s: ' "$k"
    case "$k" in compatible|status|*firmware*|*name*) fdtget -ts "$p" "$n" "$k" || true;; *) fdtget -tx "$p" "$n" "$k" || true;; esac
  done
done | tee "$out/stock-amplifier-wiring.txt"
