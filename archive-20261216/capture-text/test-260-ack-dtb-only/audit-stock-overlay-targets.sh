set -euo pipefail
cd /mnt/d/capture/test-260-ack-dtb-only
output=stock-overlay-2-target-audit.tsv
printf 'symbol\tstock path\tACK mapping at same path\n' > "$output"
for symbol in $(fdtget -p stock-overlay-2.dtbo /__fixups__); do
    path=$(fdtget -ts stock-0.dtb /__symbols__ "$symbol")
    verdict=absent
    if fdtget -p ack-0.dtb "$path" >/dev/null 2>&1; then
        verdict=path-only
        old_comp=$(fdtget -ts stock-0.dtb "$path" compatible 2>/dev/null || true)
        new_comp=$(fdtget -ts ack-0.dtb "$path" compatible 2>/dev/null || true)
        old_reg=$(fdtget -tx stock-0.dtb "$path" reg 2>/dev/null || true)
        new_reg=$(fdtget -tx ack-0.dtb "$path" reg 2>/dev/null || true)
        if [[ -n $old_comp && -n $old_reg && $old_comp == "$new_comp" && $old_reg == "$new_reg" ]]; then verdict=matching-compatible-and-reg; fi
    fi
    printf '%s\t%s\t%s\n' "$symbol" "$path" "$verdict" >> "$output"
done
awk -F '\t' 'NR>1 {count[$3]++} END {for (kind in count) print kind,count[kind]}' "$output" | sort
awk -F '\t' 'NR>1 && $3 != "absent" {print}' "$output"