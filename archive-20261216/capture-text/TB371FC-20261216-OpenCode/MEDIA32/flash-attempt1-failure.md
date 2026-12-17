# #MEDIA32 刷入尝试 1 失败与恢复（2026-12-16）

- 现场：`adb reboot fastboot` 后落在 bootloader（`is-userspace:no`），改用 `fastboot reboot fastboot` 进入 fastbootd（`is-userspace:yes`，`current-slot:a`，`product:TB371FC`，`unlocked:yes`，`max-download-size:0x10000000`=256 MiB，`partition-size:system_a:0x250000000`）。
- 第一次刷入命令：`fastboot -s TB371FC-UNIT-A -S 128M flash system_a D:/capture/TB371FC-20261216-OpenCode/MEDIA32/system-media32.img`
- 输出（`fastboot-flash-system_a.log`）：
  - `Resizing 'system_a' OKAY`
  - `Invalid sparse file format at header magic`（host 自动 sparse 转换告警，后续命令生成了 10 个 sparse 分片）
  - `Sending sparse 'system_a' 1/10 (131068 KB) FAILED (AdbWriteEndpointSync failed: 信号灯超时时间已到 (121))`
- 处置：设备仍枚举为 `Android Bootloader Interface`，但 fastboot `getvar` 不响应；`pnputil /remove-device USB\VID_18D1&PID_D00D\TB371FC-UNIT-A` + `pnputil /scan-devices` 后 USB 重枚举，`fastboot -s TB371FC-UNIT-A getvar is-userspace` 实测 0.072s 返回 `yes`，设备未丢、仍在 fastbootd。
- 重枚举后状态：`is-userspace:yes`、`current-slot:a`、`partition-size:system_a:0x4F4A4000`（=1,330,266,112，candidate 大小，flash 已触发 resize）、`battery-voltage:4269` mV、`unlocked:yes`。
- 结论：尝试 1 在首个 128 MiB chunk 主机 USB 写超时，未完成刷入；`system_a` 可能处于部分写入/reshaped 状态，下一步以较小 sparse 分片（`-S 32M`）完整重刷候选，成功则重启验收，异常则按 RC9 sparse 精确回退并确认是否需 `fastboot resize-logical-partition system_a 9932111872` 还原原始大小。
