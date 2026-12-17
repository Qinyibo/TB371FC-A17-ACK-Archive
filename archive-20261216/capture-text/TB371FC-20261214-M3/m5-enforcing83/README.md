# m5-enforcing83 · vendor policy candidate (not flashed)

## Contents

- `vendor-m5-enforcing83.raw`
  - size 109,203,456 B
  - SHA-256 `949bc805ad1591ea84803063255515bfc86513784ff5afee0a46e087d084e767`
- Build job: `/mnt/aosp17/tb371fc-m3-23.P5Q9BtRP/m5-enforcing83`
- Base overlay chain includes `m5-enforcing82/upper` and previous layers.

## Policy changes since vendor82

- Allow `init` to relabel the new block-device symlink types
  (`boot_block_device`, `userdata_block_device`, `metadata_block_device`,
  `super_block_device`) with the `relabelto` permission.
- Allow `hal_bootctl_default` to access the typed `boot_block_device`
  (`getattr open read ioctl`).

## Gate results

- `sepolicy_neverallows` / checkpolicy / check-vendor / ELF / VINTF / fsck.erofs gates passed.
- Not flashed; superseded by vendor84 which adds persist and firmware-mount fixes.
