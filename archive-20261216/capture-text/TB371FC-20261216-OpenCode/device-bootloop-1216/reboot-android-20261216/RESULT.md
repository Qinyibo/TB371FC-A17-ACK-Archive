# 直接重启回 Android 与早期日志核验（2026-12-16）

## 结果摘要
- 从 TWRP 3.7.1_12-0 执行正常 `adb reboot`，约 24 秒后主机重新识别到正常 Android 系统态 ADB（`TB371FC-UNIT-A device product:tb371fc`）。
- 本次启动正常完成：`sys.boot_completed=1`、`ro.boot.slot_suffix=_a`、`ro.zygote=zygote64`、`zygote64/system_server/mediaserver64` 运行、`bootanim=stopped`，Launcher（`QuickstepLauncher`）为当前焦点/ResumedActivity，PowerManager `mWakefulness=Awake`、`mScreenState=ON`。
- `/data` 已由系统自身完成 dm-default-key 解密映射并正常挂载：`/dev/block/dm-46 on /data type f2fs (rw,...,errors=continue,...)`，df 104G/已用18G/剩余87G。
- F2FS 状态恢复正常：
  - `/sys/kernel/debug/f2fs/status` 显示 `partition info(dm-46). #0, RW, CP: Good`
  - SBI 标记为 `recovered` 与 `fs_dirty recovered quota_need_flush` 周期性出现，无 `CP: Error`、无 `f2fs_stop_checkpoint`
- 读写探针成功：向 `/data/local/tmp/.bootloop_rw_probe` 写入 262,144 B、`conv=fsync`、SHA256 读取一致后删除，无 EIO。
- `ioerr_cnt` 观测：本次重启后 `/sys/block/sda/device/ioerr_cnt = 0x3`，在 uptime 45s→192s（约 100 秒监控）、包含 `/data` 读写与 sync 的窗口内保持 `0x3`，未递增；`logcat -b crash` 最新 200 行中 `Fatal signal|Abort message` 计数为 0；`/data/dalvik-cache/arm64` 正常可读。TWRP 启动时该计数为 `0x1`（可重叠为非致命 CHECK CONDITION 等启动探测响应，暂按基线观察，不据此判 UFS 故障）。
- 未执行修复、格式化、清数据、改槽位或刷写。

## 启动早期 dmesg（0 秒起，已抢在崩溃覆盖前保存）
保存目录：`D:/capture/TB371FC-20261216-OpenCode/device-bootloop-1216/reboot-android-20261216/`
- `events.log`：`REBOOT_ISSUED 2026-12-16 18:02:49.521 +08:00`；`FIRST_DEVICE_ONLINE 2026-12-16 18:03:13.196 +08:00`
- `dmesg-001.txt` ~ `dmesg-005.txt`：第一份抓取在 uptime 9.30s（ADB 一上线立即抓），随后 ~2s 间隔连续抓取至 uptime 16.32s；均为 `[0.000000]` 起始的完整早期内核日志。
- `dmesg-full-uptime70s.clean.txt`：uptime ~70s 全量 dmesg（去除 ANSI 转义）；`twrp` 阶段早期日志不再混入，boot_id 为 `7599f6bd-5f65-40fc-87dc-e693aafdf5ed`。
- 关键启动日志：
  - `5.251729 init: [libfs_mgr] Invalid f2fs superblock on '/dev/block/by-name/userdata'`（裸 sda15 为块级加密密文，正常首次探测会跳过）
  - `5.405728 F2FS-fs (dm-46): f2fs_recover_fsync_data: recovery fsync data, check_only: 0`
  - `5.406164 F2FS-fs (dm-46): Mounted with checkpoint version = 1b93da1e`
  - 本次开机早期 dmesg 中未出现 `I/O error`、SCSI CHECK CONDITION、UFS 异常或 F2FS 错误行。
- `twrp` 之后到系统启动完成期间无重启、无 panic、无 watchdog。

## 文件清单
- `dmesg-001.txt` … `dmesg-005.txt`、`dmesg-full-uptime70s.raw`/`clean.txt`
- `state-latest.txt`、`events.log`
- `mount-data.txt`、`f2fs-status.txt`、`f2fs-status-full.txt`、`ioerr-first.txt`、`ioerr-monitor.log`、`ioerr-per-disk.txt`
- `rw-probe.txt`、`postboot-service-check.txt`

## 结论与后续
- 本次直接重启成功让 AOSP 17 自身初始化链建立 dm-46、完成 F2FS fsync 数据恢复并把 checkpoint 状态从 `CP: Error` 恢复为 `CP: Good`，系统进入桌面且 `/data` 读写正常；未因重启触发数据丢失或重复崩溃。
- 首次启动 1.5 小时后触发 `CP: Error` 的底层根因仍未闭环；需要继续观察 `ioerr_cnt`（当前基线 0x3）并在任何再次异常时第一时间抓取 0s 起的 dmesg/df/f2fs 状态。若再次出现 `CP: Error` 或 `ioerr_cnt` 持续增长，停止反复重启，基于本次早期日志评估兼容 ACK 6.18/AOSP 17 的恢复环境，不自动清数据。

## 补充复核结论（2026-12-16 18:10，零侵入跟踪基线）
- `ioerr_cnt = 0x3` 重新定性为正常开机探测基线，而非上次崩溃直接元凶：本次全新启动的 dmesg 从 `[0.000000]` 起无任何 SCSI/UFS 报错行，但开机初期该计数即到 `0x3`，并在 100 秒监控与 256 KiB fsync 写入窗口内保持 `0x3` 不变；后续仅当 `ioerr_cnt > 0x3` 才视为新增 SCSI 层错误。
- 主健康指标改为 `/sys/kernel/debug/f2fs/status` 的 `CP: Good`；上次约运行 1 小时 45 分后触发 `CP: Error`，底层诱因重点怀疑 UFS 休眠恢复（Hibern8/autosuspend）、ICE/fscrypt 内联加密密钥状态或 F2FS 后台 GC/checkpoint 逻辑本身。
- 防第一现场再被覆盖（关联 #43：无跨重启 pstore，4MiB 环形缓冲会被 Zygote 崩溃循环刷掉）：后续安排长稳复测或带机工作前，建议在主机侧挂轻量只读 dmesg 实时落盘流（至少保留 `F2FS|ufshcd|scsi|dm-|ice|fscrypt` 关键行）。当前未启动该常驻流，待长稳/带机安排时启用。
- 设备现已回到干净的 A 槽 QMP01/PNO01/MEDIA32 在线态，device 锁已释放；既有离线就绪候选（如第一优先的 #03 诊断补丁）的推进节奏不受影响。
