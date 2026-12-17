set -e
cd /mnt/d/capture/test-260-ack-dtb-only
for f in stock-0.dtb stock-0-with-overlay-2.dtb ack-0.dtb; do
    echo "### $f"
    for path in /chosen /memory /memory@80000000 /memory@0 /reserved-memory /firmware/android/fstab; do
        printf '%s: ' "$path"
        fdtget -p "$f" "$path" 2>/dev/null | paste -sd, || true
    done
    for p in '#address-cells' '#size-cells'; do printf '%s=' "$p"; fdtget -tx "$f" / "$p"; done
    printf 'memory reg: '
    fdtget -tx "$f" /memory reg 2>/dev/null || echo absent
done