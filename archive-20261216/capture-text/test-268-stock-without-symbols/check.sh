set -eu
cd /mnt/d/capture/test-268-stock-without-symbols
fdtput -r stock-no-symbols.dtb /__symbols__
dtc -q -I dtb -O dts -o before.dts ../test-260-ack-dtb-only/stock-0.dtb
dtc -q -I dtb -O dts -o after.dts stock-no-symbols.dtb
if fdtoverlay -i stock-no-symbols.dtb -o merged.dtb ../test-260-ack-dtb-only/stock-overlay-2.dtbo > overlay-check.log 2>&1; then
    echo 'Unexpected overlay success' >&2
    exit 1
fi
grep -F FDT_ERR_NOTFOUND overlay-check.log
