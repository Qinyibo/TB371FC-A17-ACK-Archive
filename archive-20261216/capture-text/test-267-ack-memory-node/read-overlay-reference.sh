set -eu
cd /mnt/d/capture/test-260-ack-dtb-only
for file in stock-overlay-2.dtbo ../test-262-neutral-overlay-ack-dtb/neutral-02.dtbo; do
  echo "$file"
  fdtget -p "$file" /
  for prop in qcom,msm-id qcom,board-id qcom,pmic-id qcom,pmic-id-size; do
    printf '%s ' "$prop"
    fdtget -tx "$file" / "$prop" 2>/dev/null || echo absent
  done
done
strings -a /mnt/d/capture/test-263-start-kernel-marker/recovery-0/device/xbl-uefi.bin | sed -n '/Load Image recovery_a/,/Exit EBS/p' | tail -45
