# #MEDIA32 fastbootd 刷入尝试 2/3 失败（2026-12-16）

- 尝试 2：`fastboot -s TB371FC-UNIT-A -S 32M flash system_a system-media32.img`
  - 输出（`fastboot-flash-system_a-attempt2.log`）：`Resizing 'system_a' OKAY`；`Invalid sparse file format at header magic`；`Sending sparse 'system_a' 1/40 (32764 KB) FAILED (AdbWriteEndpointSync failed: 信号灯超时时间已到 (121))`；耗时 5.91s。
- 处置：再次以 `pnputil /remove-device USB\VID_18D1&PID_D00D\TB371FC-UNIT-A` + `pnputil /scan-devices` 重枚举，`getvar is-userspace` 恢复为 `yes`（0.075s）。
- 尝试 3：`fastboot -s TB371FC-UNIT-A -S 1M flash system_a system-media32.img`
  - 输出（`fastboot-flash-system_a-attempt3.log`）：`Resizing 'system_a' OKAY`；分片 1/1274 `Sending` OKAY (0.028s)、`Writing` OKAY (0.082s)；分片 2/1274 `Sending` OKAY (0.029s)、`Writing` OKAY (0.023s)；分片 3/1274 `Sending` FAILED (`AdbWriteEndpointSync failed ... (121)`)，总耗时 6.06s。
- 判断：fastbootd 仅在接收约 2MB 数据后 USB 写端点停滞；与 `D:/capture/dot-182-fastboot-stability/HANDOFF-2026-12-03-DOT-182.md` 记录的 fastbootd USB 不稳定/不可依赖一致，重枚举仅恢复通信，不能可靠完成 1.33GB 逻辑分区写入。已停止 fastbootd 路径，不重复盲刷。
- 现状（需复核）：设备仍在 fastbootd；`system_a` 已被 fastbootd resize 为 `0x4F4A4000` = 1,330,266,112 B（等于候选 raw 大小），内容被部分写入，不能直接启动；下一步改走同机原 TWRP（recovery_a）root ADB，在只读核对 `blockdev --getsize64 /dev/block/mapper/system_a`、`dm/name=system_a`、未挂载、串号/槽位后，经 Gemini 复核再按精确 SHA-256 写入候选 raw 并回读校验；异常按 RC9 回退（并考虑恢复原始分区大小 0x250000000）。
