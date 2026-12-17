set -eu
out=/mnt/d/capture/test-258-ufs-bundle-autostart
p="$out/policy-input"
tool="$(cat "$out/secilc-work-path")/tool/usr/bin/secilc"
files=("$p/system/plat_sepolicy.cil" "$p/system/mapping/30.0.cil")
for name in system/mapping/30.0.compat.cil system_ext/system_ext_sepolicy.cil \
    system_ext/mapping/30.0.cil system_ext/mapping/30.0.compat.cil \
    product/product_sepolicy.cil product/mapping/30.0.cil \
    vendor/plat_pub_versioned.cil vendor/vendor_sepolicy.cil; do
    if [ -f "$p/$name" ]; then files+=("$p/$name"); fi
done
w="$(mktemp -d /var/tmp/tb371fc-policy-check.XXXXXX)"
cd "$w"
printf '%s\n' "${files[@]}" > "$out/policy-compile-inputs.txt"
"$tool" -m -M true -G -c 30 -o baseline.sepolicy -f baseline.fc "${files[@]}" > "$out/policy-baseline-strict.log" 2>&1
sha256sum baseline.sepolicy