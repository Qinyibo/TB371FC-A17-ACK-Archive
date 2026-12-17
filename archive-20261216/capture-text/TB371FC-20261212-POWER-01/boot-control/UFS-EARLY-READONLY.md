# UFS early mount audit, 2026-12-13

Scope: evidence only. No fstab or image changes. Keep Boot Control acceptance independent.
Read-only TWRP observation in ufs-signatures-twrp.log from ../ufs-signatures.py, with TB371FC-UNIT-A, slot _a. No partitions were mounted by the probe. 53ef is an ext-family magic, not a unique ext4 identifier. A FAT16 type string alone does not prove the volume is healthy.

| name | node | bytes | signature | destination in current overlay |
|---|---|---:|---|---|
| persist | sda2 | 33554432 | 53ef | /mnt/vendor/persist |
| modem_a | sde4 | 414187520 | FAT16 | /vendor/firmware_mnt |
| dsp_a | sde9 | 67108864 | 53ef | /vendor/dsp |
| bluetooth_a | sde5 | 1048576 | FAT16 | /vendor/bt_firmware |

Reference loop-235955/kmsg from prior Android boot. 775 native soc@0, 1166 rejected later soc property. 1922-1923 old soc path wait 5002 ms. 1983-1990 skipped four paths, 80164 ms early mount_all. 1997 correct soc@0 path resolved in 0 ms. 1998-2007 rw persist denied, ro mounted, registry copy exited 0. 2118 post-fs unlink denial permissive=1, 2120 modem mount without ro denied. Mount_all exit success did not prove the mounts succeeded.

See early-ufs-source.txt. Overlay init.target.rc:74-75 creates the stale link and :89 starts early mounts. Two overlay fstabs reference bootdevice. Physical vendor init.target.rc already has soc@0, but its fstab.qcom lacks the four records. The final grep for bootdevice in that physical fstab returned no matches (exit 1). Physical init.tb371fc.adsp.rc:5 mounts persist ro; the overlay copy first attempts rw. Physical init.tb371fc.memfd.rc:13-17 deletes/recreates the link too late and mounts modem_a without ro.

Post-Boot-Control acceptance: record /proc/1/mountinfo, actual by-name paths and kernel timings before changing source. One owner per mount. Keep persist read-only and available before sensor registry copy. Use slotselect on the three firmware volumes with original mount labels and masks. Keep the early Boot Control by-name path valid. Do not grant extra raw writes to fix duplicate mounts. Verify each mount source, flags, single instance, 41 sensors, audio, Bluetooth and Wi-Fi. Do not infer measured boot-time savings until another boot.
