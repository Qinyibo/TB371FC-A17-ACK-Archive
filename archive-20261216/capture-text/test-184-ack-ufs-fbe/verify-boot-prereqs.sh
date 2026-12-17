#!/bin/bash
set -euo pipefail
out=/var/tmp/tb371fc-ack-ufs-fbe.JCvGna
base=/var/tmp/ack-61865-build/out
dtb=/mnt/d/capture/test-182-ack-ufs-payloads/board.dtb
grep -E '^CONFIG_(DRM_MSM|DRM_PANEL_NOVATEK_NT36523|BACKLIGHT_TB371FC_KTZ8866|SCSI_UFS_QCOM|PHY_QCOM_QMP_UFS|DM_VERITY|MODULE_SIG|EROFS_FS|EFI_PARTITION|F2FS_FS_SECURITY|F2FS_FS|BLK_DEV_DM)=' "$out/.config"
cat "$base/include/config/kernel.release"
for module in drivers/video/backlight/tb371fc-ktz8866.ko drivers/gpu/drm/panel/panel-novatek-nt36523.ko; do
    printf '\n%s: ' "$module"
    if test -s "$base/$module"; then
        modinfo -F vermagic "$base/$module"
        modinfo -F depends "$base/$module"
        modinfo -F signer "$base/$module"
    else
        printf 'not present under base output\n'
    fi
done
fdtget -ts "$dtb" /soc@0/ufshc@1d84000 status
fdtget -tx "$dtb" /soc@0/pinctrl@f100000 gpio-reserved-ranges
fdtget -tx "$dtb" /soc@0/pinctrl@f100000 wakeup-parent
