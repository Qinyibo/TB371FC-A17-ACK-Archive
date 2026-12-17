# #48 复发与原生重启恢复（2026-12-16 晚，第二次同型事件）

## 结论（先说清）
- 上次处理（18:03 原生重启前滚恢复）只是**恢复运行、并未修复根因**；2026-12-16 晚同一开机内再次触发同型循环，证明触发源仍存在。与“修复有问题”的判断一致：恢复路径有效，根因未闭环。
- 本轮已按机主选定方案处置：证据抢救 → kmsg 直播捕获全程 → 原生重启恢复。恢复后 `CP: Good`、桌面正常、读写探针通过；根因仍待第三次触发时由直播日志第一行定位。

## 时间线（设备时钟比主机快约 5 小时；下列为设备时钟，附主机约值）
- 设备 23:03（主机 18:03）：上次 TWRP 只读核验后正常重启进入的同一开机（boot_id `7599f6bd-…`），`CP: Good`。
- 设备 23:37:46（主机约 18:37）：logcat 缓冲中最早保留的 EIO（`CriticalEventLog` 写 `/data/misc/critical-events/critical_event_log.pb` 失败），同刻输入法应用 `com.bytedance.android.doubaoime` Native crash（Bus error）——与上次 `system_server` SIGBUS 同型（写入类进程在底层返回 EIO 后总线错误）。
- 设备 23:59 前后（uptime ≥3496s，主机约 18:59 起）：Zygote 每约 5 秒 `Error changing dalvik-cache ownership : I/O error` SIGABRT 循环，环形缓冲被刷（dmesg 最早保留行 uptime 3496.18s），停留在启动动画。**没有发生内核重启**（boot_id 与 bootreason 历史均未新增，uptime 连续至 4370s）。
- 主机约 19:15：用户报告复发。立即只读抢救（`state-first.txt`、`dmesg.txt`、`logcat-all.txt`、`f2fs-status-full.txt`）并启动主机侧 kmsg 直播（`watch-kmsg.ps1`，跨重启自动重连，`kmsg-live.log`）。
- 主机约 19:18：机主选定“立即重启恢复+直播捕获”。执行 `adb reboot`，新 boot_id `1ebd21fd-…`；上线第一秒起连续抢抓 0 秒起 dmesg（`recovery-boot/dmesg-001..005.txt`）。
- 设备 5.756s：`F2FS-fs (dm-46): f2fs_recover_fsync_data: recovery fsync data, check_only: 0`；`Mounted with checkpoint version = 1b93da7c`（较上次恢复的 `1b93da1e` 已前进，说明失败前有正常 checkpoint 落盘）。uptime 16.4s 时 `boot_completed=1`。
- 恢复后 60s 监控：`boot_completed=1` 恒定、`/data` rw、`CP: Good`、256KiB fsync 探针 SHA256 一致、crash 日志 0 fatal、六块盘 `ioerr_cnt` 恒 `0x3`。

## 关键判别（两次事件对照）
- `ioerr_cnt` 两次均为开机基线 `0x3` 且事发前后未增长 → SCSI/UFS 传输层命令错误基本排除为主因。
- 挂载未变 ro（`errors=continue`，仍 rw 显示但写入全部 EIO），stop_checkpoint 保护生效；cp/gc 计数远低于上次（cp_fg=23/cp_bg=72/gc_bg=12），非长期累积耗尽，32~90 分钟内工作负载相关触发。
- 下一怀疑层级：ICE 内联加密在休眠恢复后的密钥/数据完整性、F2FS 后台 GC/checkpoint 自身逻辑（ACK 6.18.65）、UFS Hibern8/autosuspend 恢复后的静默数据错误（无 SCSI 报错的取向）。
- 直播捕获已就位（主机侧临时 watcher，路径 `recurrence-20261216/watch-kmsg.ps1`）：第三次发作时第一行内核报错将被完整保留，不再被循环覆盖。

## 证据目录
`D:\capture\TB371FC-20261216-OpenCode\device-bootloop-1216\recurrence-20261216\`
（`state-first.txt`、`dmesg.txt/.clean.txt`、`logcat-all.txt`、`logcat-crash-tail.txt`、`f2fs-status-full.txt`、`extra-state.txt`、`kmsg-live.log`、`recovery-boot/`）

## 后续
- 保持 kmsg 直播至根因定位；设备恢复后按 `ioerr_cnt>0x3` 或 `CP: Error` 再现即停，不反复重启（每次恢复都会前进 checkpoint 版本并丢失部分现场）。
- 根因确认前不做猜测性挂载参数/内核改动；如需深挖，单开 F2FS/ICE 诊断题（只读快照：`/sys/kernel/debug/f2fs/status` 全量、checkpoint 计数增量、suspend 次数与 ICE 状态的同时间线）。
