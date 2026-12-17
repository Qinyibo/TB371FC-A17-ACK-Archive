set -euo pipefail
out=/mnt/d/capture/test-276-persistent-storage-preflight
work=$(cat "$out/wsl-workspace.txt")
base=/firmware/android/fstab
for node in "$base/metadata" "$base/misc"; do
    fdtget -p "$work/parts/dtb" "$node"
    for prop in dev type mnt_flags fsmgr_flags; do
        fdtget -ts "$work/parts/dtb" "$node" "$prop"
    done
done
cat "$work/ramdisk/fstab.tb371fc"
file "$work/ramdisk/bin/tb371fc-android-guard"
