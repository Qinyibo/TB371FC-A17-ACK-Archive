# Enforcing 76 启动循环日志（2026-12-14）

设备：TB371FC（TB371FC-UNIT-A），slot a。
镜像：boot76（Boot73 kernel/dtb/ramdisk，cmdline enforcing + `devtmpfs.mount=0` + `console=tty0`），
vendor84。

现象：系统能启动到 ADB 和 Launcher，但随后自动重启。

关键日志：

- `vold: IsSlotMarkedSuccessful(0) failed Status(-8, EX_SERVICE_SPECIFIC): '-2: isSlotMarkedSuccessful'`
- `BootControlTB371FC: markBootSuccessful failed: -1`
- `vold: MarkBootSuccessful failed ... '-2: markBootSuccessful'`
- `Checkpoint: Error marking booted successfully`
- 下次启动读到的 reboot reason：`reboot,Checkpoint commit failed`

根因：BootControlTB371FC 在 enforcing 下无法访问
`/dev/block/sde`、`/dev/block/sdb`、`/dev/block/sdb1` 等 boot LUN 节点
（当时为 generic `block_device`，被平台 neverallow 阻挡），
导致无法标记启动成功、Checkpoint 提交失败并自动重启。

验证：同一 Boot75 permissive + 对应 vendor 下
`BootControlTB371FC: markBootSuccessful ... readback=1`，系统稳定且
`sys.boot_completed=1`。

包含文件：

- `dmesg.txt`：启动循环期间从 ADB 抓取的 dmesg。
- `logcat.txt`：同时抓取的 logcat（含 BootControlTB371FC / Checkpoint 错误）。
