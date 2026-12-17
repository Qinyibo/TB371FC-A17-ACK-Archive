set -euo pipefail
out=/mnt/d/capture/test-276-persistent-storage-preflight
work=$(cat "$out/wsl-workspace.txt")
for node in /firmware/android /firmware/android/fstab /chosen; do
    printf '%s\n' "$node"
    fdtget -l "$work/parts/dtb" "$node" || true
done
printf '%s\n' 'Initramfs fstab:'
cat "$work/ramdisk/fstab.tb371fc"
file "$work/ramdisk/bin/tb371fc-android-guard"
