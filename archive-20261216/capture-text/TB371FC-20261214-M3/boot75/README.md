# Boot75 · devtmpfs.mount=0 控制镜像（2026-12-14）

## 目的

Boot74（Boot73 + `androidboot.selinux=enforcing devtmpfs.mount=0`）在冷启时约 70 秒无 USB ADB，
被怀疑可能卡在 enforcing 策略，也可能卡在 `devtmpfs.mount=0` 导致 `/dev` 不可用。
本镜像作为控制变量：保留 `devtmpfs.mount=0`，但 SELinux 保持 permissive，并增加 `console=tty0`。

## 镜像

- 基线：`boot73/boot-pd73.img`（SHA-256 `dbec30bac916058c7072bffc770e1df25ab9bfd20b0d0f4582f3910e23db3a0c`）
- 仅修改 cmdline：追加 `devtmpfs.mount=0 console=tty0`；kernel / DTB / ramdisk 与 Boot73 字节一致。
- `boot-control75.img`
  - size 31,608,832 B
  - SHA-256 `923306376dfa80d92d684f3c66572c8438ffededdccc41dfebd08221f1645c90`

## 结果

- 2026-12-14 23:xx CST：正常启动，USB ADB 在约 28 秒内出现（设备 TB371FC-UNIT-A）。
- 结论：`devtmpfs.mount=0` 本身不会导致启动卡死；Boot74 的卡死指向 SELinux enforcing。
- 重要观察：即使 cmdline 有 `devtmpfs.mount=0`，启动后 dmesg 仍有大量 `kernel -> device`
  （kdevtmpfs 创建 loop/fuse/字符设备等）AVC。说明 Android init 自己挂载了 devtmpfs，
  内核 `CONFIG_DEVTMPFS_MOUNT` 自动挂载参数不能消除 kdevtmpfs 的 AVC；此前“关闭
  devtmpfs.mount 就能解决 kdevtmpfs AVC”的判断不成立。
- 这次 permissive 启动的 vendor 仍是 vendor82。

## 待办

- 该镜像只用于区分 devtmpfs 与 enforcing，不作为最终启动镜像。
