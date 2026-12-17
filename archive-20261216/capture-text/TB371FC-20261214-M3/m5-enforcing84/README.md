# m5-enforcing84 · vendor policy candidate

## Contents

- `vendor-m5-enforcing84.raw`
  - size 109,203,456 B
  - SHA-256 `c5eed66ef84074d6d0aeedd5a280e7a0f2f2b737bdbd5fc947dc33172cf25728`
- Build job: `/mnt/aosp17/tb371fc-m3-23.P5Q9BtRP/m5-enforcing84`
- Base overlay chain includes `m5-enforcing83/upper` and previous layers.

## Policy changes since vendor83

- Allow the BT/modem VFAT firmware filesystem types to self-associate
  (`allow { vendor_tb_bt_fw vendor_tb_modem_fw } self:filesystem associate`).
- Define the existing persist inode context `vendor_persist_data_file`
  (`file_type`) and allow `vendor_tb_qseecomd` read/search on it. This fixes
  the `SELinux: Context u:object_r:vendor_persist_data_file:s0 is not valid`
  warning and the qseecomd persist-data unlabeled denial.
- Note: `qseecomd` still triggers a `dac_override` capability AVC. A vendor
  allow for `dac_override` was rejected by the platform neverallow in
  `system/sepolicy/private/domain.te` and is intentionally not included.

## Gate results

- `sepolicy_neverallows` / checkpolicy / check-vendor / ELF / VINTF / fsck.erofs gates passed.
- Flashed to `vendor_a` via TWRP; readback SHA matched the image. Only
  `vendor_a` was written; no userdata/metadata/super-bootloader/B-slot writes.

## Flashing and boot observations

- 2026-12-14 23:xx CST: Flashed under Boot75 permissive.
- Permissive Boot75 booted with vendor84 (`sys.boot_completed=1`, TWRP was
  not left as active boot).
- Early AVCs before this candidate (init `relabelto boot_a`,
  firmware filesystem associate, qseecomd persist unlabeled, bootctl
  `boot_block_device` getattr) were removed.
- With Boot76 enforcing debug + vendor84, the system reached ADB and the
  launcher UI, but `BootControlTB371FC: mark_boot_successful` failed and the
  device rebooted in a loop. The remaining critical AVC is
  `hal_bootctl_default -> block_device:blk_file {read write/getattr}` on the
  whole boot LUNs `/dev/block/sde` and `/dev/block/sdb`.
- vendor85 addresses those whole-LUN accesses with a dedicated vendor block
  type; see `m5-enforcing85/README.md`.
