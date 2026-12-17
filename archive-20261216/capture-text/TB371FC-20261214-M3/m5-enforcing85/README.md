# m5-enforcing85 · vendor policy candidate

## Contents

- `vendor-m5-enforcing85.raw`
  - size 109,203,456 B
  - SHA-256 `a5fcb86c636eb4c88631cf791dae87b8ce11ffad312f2aecc30b53f7a552b790`
- Build job: `/mnt/aosp17/tb371fc-m3-23.P5Q9BtRP/m5-enforcing85`
- Base overlay chain includes `m5-enforcing84/upper` and previous layers.

## Policy changes since vendor84

- Define vendor block type `vendor_tb_boot_lun_device` (in `hal_tb371fc.te`)
  and label the whole boot LUN nodes:
  - `/dev/block/sdb` and `/dev/block/sdb1` (xbl)
  - `/dev/block/sde` (boot_a/boot_b LUN)
- Allow `hal_bootctl_default` access to the typed nodes:
  `{ getattr open read write ioctl }`.

## Gate results

- checkpolicy / neverallow / check-vendor / ELF / VINTF / fsck.erofs gates passed.
- Flashed to `vendor_a` via TWRP with readback verified; only `vendor_a` written.

## Boot observations

- 2026-12-14 23:xx CST: Boot75 permissive + vendor85 boots (`sys.boot_completed=1`).
- New labels verified on `/dev/block/sdb`, `/dev/block/sdb1`, `/dev/block/sde`.
- `BootControlTB371FC: markBootSuccessful ... readback=1` succeeds in permissive.
- Permissive dmesg still shows two remaining `hal_bootctl_default` getattr denials
  on generic block_device nodes:
  - `/dev/block/sdc1` (xbl_b)
  - `/dev/block/sde8` (abl_a)
- vendor86 adds a dedicated vendor bootloader block type for these two nodes.
