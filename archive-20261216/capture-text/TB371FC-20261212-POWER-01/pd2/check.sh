set -euo pipefail
args=(system-plat_sepolicy.cil system-mapping-30.0.cil system-mapping-30.0.compat.cil system_ext-system_ext_sepolicy.cil system_ext-mapping-30.0.cil system_ext-mapping-30.0.compat.cil product-product_sepolicy.cil product-mapping-30.0.cil vendor-plat_pub_versioned.cil vendor-vendor_sepolicy.cil)
for d in before after; do
  (
    cd "$d"
    if secilc -m -M true -G -c 35 "${args[@]}" -o ../strict.bin -f ../strict.fc > ../"$d.strict.log" 2>&1; then
        echo "Strict checks passed"
    else
        grep -c 'neverallow check failed' ../"$d.strict.log"
    fi
    secilc -m -M true -G -N -c 35 "${args[@]}" -o ../"$d.policy" -f ../"$d.fc"
  )
done
cmp before.strict.log after.strict.log
printf 'strict logs identical\n'
sha256sum before.policy after.policy
