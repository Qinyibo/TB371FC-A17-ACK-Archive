set -e
cd /mnt/d/capture/test-260-ack-dtb-only
for f in stock-0.dtb stock-1.dtb stock-2.dtb ack-0.dtb; do
    echo "$f"
    for prop in qcom,msm-id qcom,board-id qcom,pmic-id qcom,pmic-id-size; do
        printf '%s ' "$prop"
        fdtget -tx "$f" / "$prop" 2>/dev/null || echo absent
    done
    fdtget -ts "$f" / compatible
done
fdtget -tx ack-0.dtb /soc@0/pinctrl@f100000 gpio-reserved-ranges wakeup-parent || true