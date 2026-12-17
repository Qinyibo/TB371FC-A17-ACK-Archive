set -euo pipefail
out=/mnt/d/capture/test-280-no-early-usb-bind
repo=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/TB371FC-ack156-qualification
base=/mnt/d/capture/test-277-ordinary-no-dsi-delay/test-277-normal-no-dsi-delay.img
old=/mnt/d/capture/test-276-persistent-storage-preflight
archive=$(cat "$old/wsl-workspace.txt")
work=$(mktemp -d /var/tmp/tb371fc-no-early-usb.XXXXXX)
python3 -B "$repo/tools/ack-workflow/nonblocking-cdc-init.py" "$archive/ramdisk/init" "$work/init.nonblocking"
python3 -B "$out/stage-280.py" "$work/init.nonblocking" "$out/init.no-early-usb"
sh -n "$out/init.no-early-usb"
python3 -B "$repo/tools/ack-workflow/repack-initramfs.py" "$archive/parts/ramdisk" \
    /var/tmp/tb371fc-222-fbe-quota.kgMWlt/usr/gen_init_cpio "$work/ramdisk.gz" --replace "init=$out/init.no-early-usb"
gzip -dc "$work/ramdisk.gz" | cpio --quiet -i --to-stdout init | cmp - "$out/init.no-early-usb"
sed -e 's/1346ca68f73ca231878100f24a6b1c24f232b3dbc773af6fe36abda257d90889/36a4a8ac6adf77a2beaf16e58971b5ed1575501a9ec104ad2d1d76104cbf9e04/' "$old/pack-with-ramdisk.py" > "$work/pack.py"
python3 -B "$work/pack.py" "$base" "$work/ramdisk.gz" "$out/test-280-normal-no-early-usb.img" | tee "$out/SHA256SUMS"
(cd "$out"; sha256sum -c SHA256SUMS)