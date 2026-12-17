# Boot76 · enforcing + 屏幕控制台调试镜像（2026-12-14）

## 目的

Boot74 在 enforcing 冷启卡死且 pstore 为空。之后做了 pstore 持久化验证：
在 permissive 启动中向 `/dev/kmsg` 写唯一标记并热重启（`adb reboot`），下一轮启动
`/sys/fs/pstore` 仍为空；dmesg 确认 ramoops 已注册（`ramoops: using 0x100000@0x9e400000`）。
因此当前设备无法依赖 pstore 跨重启取日志，改用屏幕控制台获取早期 AVC/启动日志。

## 镜像

- 基线：`boot73/boot-pd73.img`
- cmdline 修改：`androidboot.selinux=permissive` 改为 `androidboot.selinux=enforcing`，
  并追加 `devtmpfs.mount=0 console=tty0`。kernel / DTB / ramdisk 字节不变。
- `boot-enforcing76-debug.img`
  - size 31,608,832 B
  - SHA-256 `bd2efa1e9be1b739f755edfb00e77ed3b01569fc4c6e837982b0af1e6f4daffb`

## 说明

- Boot75 已证明 `devtmpfs.mount=0 + console=tty0` 在 permissive 下能正常启动，因此 Boot76
  的差异只有 `enforcing`。
- 若 enforcing 卡死，屏幕会保留内核控制台最后的 init/SELinux 日志，用于定位。
- 预期配合 vendor84（新增 init relabelto、hal_bootctl、filesystem self-associate、
  vendor_persist_data_file/qseecomd 规则）使用。
