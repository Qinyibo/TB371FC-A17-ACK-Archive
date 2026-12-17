set -euo pipefail
out=/mnt/d/capture/test-281-native-fast-persistent
repo=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/TB371FC-ack156-qualification
fast=/mnt/d/capture/test-277-ordinary-no-dsi-delay/test-277-normal-no-dsi-delay.img
old=/mnt/d/capture/test-276-persistent-storage-preflight
persistent=$old/normal/test-276-normal.img
packer=/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg/unpack_bootimg.py
gen=/var/tmp/tb371fc-222-fbe-quota.kgMWlt/usr/gen_init_cpio
work=$(mktemp -d /var/tmp/tb371fc-fast-persistent.XXXXXX)

printf '%s  %s\n' bb415b608f478d9fbb6581c76ebe906f7eb88e9b87293b3eeee269971942394b "$persistent" \
    36a4a8ac6adf77a2beaf16e58971b5ed1575501a9ec104ad2d1d76104cbf9e04 "$fast" | sha256sum -c
python3 -B "$packer" --boot_img "$persistent" --out "$work/persistent" > "$work/persistent.txt"
python3 -B "$packer" --boot_img "$fast" --out "$work/fast" > "$work/fast.txt"
for payload in kernel dtb; do cmp "$work/persistent/$payload" "$work/fast/$payload"; done
gzip -dc "$work/persistent/ramdisk" | cpio --quiet -i --to-stdout init > "$work/init.persistent"
python3 -B "$repo/tools/ack-workflow/nonblocking-cdc-init.py" "$work/init.persistent" "$work/init.combined" --bind-in-android
sh -n "$work/init.combined"
python3 -B "$repo/tools/ack-workflow/repack-initramfs.py" "$work/persistent/ramdisk" "$gen" "$work/ramdisk.gz" --replace "init=$work/init.combined"
gzip -dc "$work/ramdisk.gz" | cpio --quiet -i --to-stdout init | cmp - "$work/init.combined"
for file in fstab.tb371fc bin/tb371fc-android-guard bin/vendor-overlay.erofs; do
    gzip -dc "$work/ramdisk.gz" | cpio --quiet -i --to-stdout "$file" > "$work/compare"
    gzip -dc "$work/persistent/ramdisk" | cpio --quiet -i --to-stdout "$file" | cmp - "$work/compare"
done
sed 's/1346ca68f73ca231878100f24a6b1c24f232b3dbc773af6fe36abda257d90889/36a4a8ac6adf77a2beaf16e58971b5ed1575501a9ec104ad2d1d76104cbf9e04/' "$old/pack-with-ramdisk.py" > "$work/pack.py"
python3 -B "$work/pack.py" "$fast" "$work/ramdisk.gz" "$out/test-281-native-fast-persistent.img" | tee "$out/SHA256SUMS"
(cd "$out"; sha256sum -c SHA256SUMS)
printf '%s\n' "$work" > "$out/wsl-workspace.txt"
