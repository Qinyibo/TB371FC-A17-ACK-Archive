# TB371FC 启动循环事件记录（2026-12-16）

## 摘要
- 现象：用户报告卡在启动动画；ADB 在线但 `zygote` 每约 5 秒 SIGABRT，`system_server` 无法启动。
- 直接原因：`/data`（`/dev/block/dm-46`，f2fs）进入 checkpoint 错误保护状态（debugfs status 显示 `RW, CP: Error`），后续写入全部返回 `EIO`，导致 dalvik-cache 属主修改、netd、tombstoned、batterystats 等写入失败。
- 底层线索：`/sys/block/sda/device/ioerr_cnt = 0x3`，`iotmo_cnt = 0`，`state = running`，说明 SCSI 块层记录到 3 次失败命令；UFS 当前健康（`critical_health=0`、寿命估计 a/b=`0x01/0x01`），设备未离线、无寿命告警。
- 归因：不是 `#MEDIA32` 直接导致。刷后首次启动正常约 1.5 小时（14:57 验收到 16:21 首次 EIO）；之后底层出现块级 I/O 错误并击穿 F2FS checkpoint。最初触发源（UFS 休眠/链路电源管理、ICE 内联加密、6.18.65 存储路径或介质命令失败）无法从现有日志区分，因为 4M dmesg 环形缓冲区已被 Zygote 崩溃循环日志覆盖（最早保留 uptime 9278.78s，首次 EIO 约 uptime 5400s）。

## 时间线
设备时钟比主机快约 5 小时。主机时间为推算值：
- 2026-12-16 14:51:32 主机：本次启动开机（设备时钟约 19:51:32，由 `date` 与 `/proc/uptime` 反推）。
- 2026-12-16 14:57 主机：`#MEDIA32` 刷后实测 `sys.boot_completed=1`、`mediaserver64` 运行、静默解码 35 帧通过、USB+无线双路同启动。
- 2026-12-16 16:21:32 主机（设备 21:21:32）：最早 `EIO` 出现在 `system_server`（pid 786）：`/data/system/batterystats.bin.new: open failed: EIO`；随后 `UsageStatsService`、`AppIdleHistory` 等同样 EIO。
- 2026-12-16 16:36:08 主机（设备 21:36:08）：`system_server` pid 786 tid 848 `AppOpHistoryHel` 发生 `Fatal signal 7 (SIGBUS), BUS_ADRERR`，栈在 `libsqlite.so walTryBeginRead`。
- 2026-12-16 16:36:10 主机（设备 21:36:10）：首次 Zygote `Abort message: 'Error changing dalvik-cache ownership : I/O error'`，之后每约 5 秒循环；`init.svc.bootanim=running`、`init.svc.zygote=restarting`、`system_server` 不存在。
- 2026-12-16 17:37-17:45 主机：只读抢救现场到 `pre-reboot-rescue-1741/`。
- 2026-12-16 17:49 主机：只读确认 `/sys/fs/f2fs/dm-46/errors`、`cp_status` 节点在本内核不存在；`/sys/kernel/debug/f2fs/status` 仍为 `CP: Error`。
- 2026-12-16 17:49 主机后：拉取 `/data` 小体积诊断文件；经用户批准执行 `adb reboot recovery` 进行只读核验（不修复、不清数据）。

## 关键证据片段
- `/proc/mounts`：
  - `dm-46 /data f2fs rw,...,errors=continue,...`（未被重挂为 ro，也不是 UFS 离线）
- `/sys/kernel/debug/f2fs/status`：
  - `=====[ partition info(dm-46). #0, RW, CP: Error]=====`
- `/sys/block/sda/device/`：
  - `ioerr_cnt=0x3`，`iotmo_cnt=0`，`state=running`
- `/sys/devices/platform/soc@0/1d84000.ufshc/`：
  - `critical_health=0`，`health_descriptor/life_time_estimation_a=0x01`，`life_time_estimation_b=0x01`
- `/sys/fs/pstore` 空。
- `dmesg-full.txt` 最早行 `uptime 9278.78s`，共 41,541 行；首次 EIO 约在 uptime 5400s，对应内核日志已被覆盖。
- `/sys/fs/f2fs/dm-46/errors`、`cp_status`：不存在（本内核未暴露）。
- `logcat -b crash` 最早致命崩溃为 21:36:08 `system_server` SIGBUS；21:21:32 的 EIO 位于 `logcat -b all` 主缓冲。

## 已保留的现场文件
目录：`D:/capture/TB371FC-20261216-OpenCode/device-bootloop-1216/pre-reboot-rescue-1741/`
- `SUMMARY.md`、`bootloop-incident-20261216.md`（本文件）
- `dmesg-full.txt`、`dmesg-coverage.txt`、`dmesg-strict.txt`
- `proc-mounts.txt`、`proc-self-mountinfo.txt`、`df-data.txt`
- `f2fs-debugfs-status.txt`、`f2fs-labeled.txt`、`f2fs-names.txt`、`f2fs-values.txt`
- `f2fs-dm46-errors.txt`、`scsi-counters.txt`、`scsi-ioerr-all.txt`、`ufs-health.txt`
- `earliest-eio-context.txt`、`crash-early.txt`、`logcat-earliest-timestamps.txt`
- `pre-reboot-state.txt`
- `data-salvage/dropbox.tar`（6 个 strictmode 日志）
- `data-salvage/anr-tombstones.tar`（ANR 1 个 + tombstones 32 个/toast pb）
- `data-salvage/local-tmp-logs-xml-sh.tar`（`/data/local/tmp` 下 `*.log/*.out/*.sh/*.xml` 198 项）
- 未拉取个人媒体：`/data/media/0` 下只有应用缓存目录（无 Download/Documents/DCIM/Pictures）；`/data/local/tmp` 约 858MB 主要为既有测试探针/模块/截图，仅筛选拉取文本日志与脚本。

## 恢复/后续只读核验结果（2026-12-16 17:56-18:00 主机）
- `adb reboot recovery` 后设备落在 Bootloader Fastboot（`fastboot getvar` 确认 TB371FC-UNIT-A / spinel / a 槽 / unlocked=yes / is-userspace=no / 电池 4228 mV）；`fastboot reboot recovery` 后 TWRP 3.7.1_12-0 正常启动，ADB 出现为 `recovery product:twrp_TB371FC`。
- TWRP 中 `/proc/mounts` **没有 `/data`/sda15/dm-46**；fstab 虽有 sda15→/data f2fs rw，但自动 mount 失败（`F2FS-fs (sda15): Magic Mismatch, valid(0xf2f52010) - read(0xe3552e3a)` / `Can't find valid F2FS filesystem`），未发生写入。
- 原因：TWRP 直接读裸 `/dev/block/sda15` 只看到块级加密密文；Android 正常启动时 `/data` 是 `/dev/block/dm-46 f2fs`。
- TWRP 内核 4.19.157-perf+（2024-08-19），`/system/bin/fsck.f2fs` 为 **1.14.0 (2020-08-24)**，无 `dump.f2fs`/`mkfs.f2fs`/`sload.f2fs`；判定与 ACK 6.18.65/AOSP 17 不兼容，**未运行 fsck.f2fs（含 --dry-run）**，仅只读保存工具信息、dmesg 和 sda15 头部 64 KiB。
- TWRP 新启动后 `sda/device/ioerr_cnt=0x1`（本轮仅只读，dmesg 未见明确 SCSI 错误行）。
- 详细结果：`recovery-readonly-20261216/RESULT.md`。设备目前停留 TWRP，`/data` 未挂载；未修复、未格式化、未清数据、未刷写。

## 重启回 Android 恢复结果（2026-12-16 18:02-18:06 主机）
- TWRP 中执行正常 `adb reboot`，18:02:49 发出；18:03:13（约 24 秒后）ADB 以正常 Android 系统态上线，boot_id `7599f6bd-5f65-40fc-87dc-e693aafdf5ed`。
- ADB 一上线（uptime 9.30s）立即连续抓取 0s 起 dmesg 共 5 份，并抓取 uptime ~70s 全量 dmesg：`reboot-android-20261216/dmesg-001.txt`…`005.txt`、`dmesg-full-uptime70s.clean.txt`。
- 早期 dmesg 关键行：`5.251729 init: [libfs_mgr] Invalid f2fs superblock on '/dev/block/by-name/userdata'`（裸 sda15 密文正常跳过）；`5.405728 F2FS-fs (dm-46): f2fs_recover_fsync_data: recovery fsync data, check_only: 0`；`5.406164 F2FS-fs (dm-46): Mounted with checkpoint version = 1b93da1e`；无 I/O error/SCSI/UFS 异常行，无独立 fsck.f2fs 输出。
- 系统恢复：`sys.boot_completed=1`、slot `_a`、`ro.zygote=zygote64`、`zygote64/system_server/mediaserver64` 运行、`bootanim=stopped`，Launcher `QuickstepLauncher` 为当前焦点/ResumedActivity，`mWakefulness=Awake`、`mScreenState=ON`。
- `/data`：`/dev/block/dm-46 on /data f2fs rw`，`errors=continue`；`/sys/kernel/debug/f2fs/status` 为 `RW, CP: Good`（SBI `recovered` / `fs_dirty recovered quota_need_flush` 周期切换），不再有 `CP: Error`。
- 读写探针：写入 `/data/local/tmp/.bootloop_rw_probe` 256 KiB + `conv=fsync` + sha256 读取一致 + 删除成功；`/data/dalvik-cache/arm64` 正常可读。
- `ioerr_cnt`：本次 Android 启动后 `/sys/block/sda/device/ioerr_cnt = 0x3`，uptime 45→192 秒（含 100 秒监控和写入/sync）保持 `0x3` 未递增；`logcat -b crash` 最近 200 行 fatal/abort 计数 0。
- 完整结果：`reboot-android-20261216/RESULT.md`。设备当前正常在线（USB ADB），未修复、未清数据、未刷写；首次异常根因仍待复发监控。

## 约束与状态
- 本轮所有隔离候选（`#10`、`#36`、`#09`、`#01`、`#03`、`#47`）均未刷写。
- 未改动源码工作树中 3 个他人未提交文件。
- 本事件与 `#43` 跨重启日志缺失相关：原 dmesg 已丢失，后续需主机实时转发或专项持久化授权。
