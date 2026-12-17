# m5-enforcing81 · vendor policy candidate for Enforcing cold boot

## Contents

- `vendor-m5-enforcing81.raw`
  - size 109,203,456 B
  - SHA-256 `365150cc8bf529b9dbc941946a69fc00dc3d918c8ae6277ffe65c44fc4899a8d`
  - partition target capacity 580,661,248 B
- Source commit for policy: `8517555e9` (`tb371fc: unblock early FMQ and firmware access under Enforcing`)
- Build job: `/mnt/aosp17/tb371fc-m3-23.P5Q9BtRP/m5-enforcing81`
- Base overlay chain includes `m4_cam_fp61/upper` plus the previous m5 layers.

## Policy changes

- `hal_tb371fc.te` adds `associate` for `init` on `vendor_tb_bt_fw` / `vendor_tb_modem_fw`.
- Adds early-boot FMQ memfd tmpfs rules for `audioserver`, `system_server`, `surfaceflinger`, `mediaswcodec`, plus `system_server`/`mediaswcodec` `ion_device` getattr.
- `vendor_default_prop` read allows were not added because AOSP neverallow forbids them for these domains.
- `kcmdlinectrl` / `misctrl` allows were not added because those types are not visible to vendor policy (unknown type at `checkpolicy`).

## Gate results

- `vendor_sepolicy.cil` / `precompiled_sepolicy` built successfully.
- `sepolicy_neverallows` Neverallow check passed.
- `check-vendor.py`: load order boot 101, vendor rc 14, optional []; vendor entries 673, unlabeled 0, matching modules 14.
- `elf.py`: EM_AARCH64 aligned 169, 4K-only 26, Android eBPF 1, firmware 8.
- `check-with-live.sh`: `COMPATIBLE`.
- `fsck.erofs`: OK; raw size within partition limit.

Not yet flashed. Intended validation order: first under the permissive Boot73 boot, then with the enforcing Boot74 image.
