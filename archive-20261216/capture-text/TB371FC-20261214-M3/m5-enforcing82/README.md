# m5-enforcing82 · vendor policy candidate for Enforcing cold boot

## Contents

- `vendor-m5-enforcing82.raw`
  - size 109,203,456 B
  - SHA-256 `048fb8123ac4c04578bdf51381405fc36adffe071ec29291d9c759d3947a9cce`
  - partition target capacity 580,661,248 B
- Build job: `/mnt/aosp17/tb371fc-m3-23.P5Q9BtRP/m5-enforcing82`
- Base overlay chain includes `m5-enforcing81/upper` and previous layers.

## Policy changes since vendor81

- `file_contexts` now labels the by-name block devices that were falling
  through to generic `block_device`:
  - `userdata` → `userdata_block_device`
  - `metadata` → `metadata_block_device`
  - `super` → `super_block_device`
  - `boot_a` / `boot_b` → `boot_block_device`
- This addresses the vold `sda15` (userdata) and `hal_bootctl_default`
  `sde11` (boot_a) denials seen in the permissive early-boot log.
- The labeling is policy-only; no partition contents were written.

## Gate results

- `vendor_sepolicy.cil` / `precompiled_sepolicy` built successfully.
- `sepolicy_neverallows` Neverallow check passed.
- `check-vendor.py`: load order boot 101, vendor rc 14, optional []; vendor entries 673, unlabeled 0, matching modules 14.
- `elf.py`: EM_AARCH64 aligned 169, 4K-only 26, Android eBPF 1, firmware 8.
- `check-with-live.sh`: `COMPATIBLE`.
- `fsck.erofs`: OK; raw size within partition limit.

Not yet flashed. Intended validation: flash under Boot73 permissive, verify
labels on `/dev/block/sda15`, `/dev/block/sda6`, `/dev/block/sda11`,
`/dev/block/sde11`, then boot Boot74 enforcing.

Still expected from static AVC review (not fixed by this candidate):
`hal_bootctl_default` on whole-disk `sde`/`sdb` generic block_device
(platform neverallow forbids granting this in vendor), and qseecomd
persist-data labels, plus platform-domain DT firmware file reads.
These will be triaged from pstore if enforcing still hangs.
