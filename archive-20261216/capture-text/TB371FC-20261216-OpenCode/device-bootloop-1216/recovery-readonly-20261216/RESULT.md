# TWRP 只读核验结果（2026-12-16）

## 进入路径
- 主机 17:56 左右：设备停在 Bootloader Fastboot（`TB371FC-UNIT-A fastboot`、`product: spinel`、`current-slot: a`、`unlocked: yes`、`is-userspace: no`、`battery-voltage: 4228`）。
- 执行 `fastboot reboot recovery` 返回 OKAY。
- 约 26 秒后 `adb devices -l` 出现 `TB371FC-UNIT-A recovery product:twrp_TB371FC model:TB371FC`；TWRP 版本 `3.7.1_12-0`（`ro.twrp.version`），ADB 为 root 可读。

## 1. 挂载状态（只读）
- `/proc/mounts` 中**没有 `/data`**，也没有 `sda15`、`dm-46`。
- `/metadata`（`/dev/block/sda11`）为 `ext4 rw`（TWRP 常规挂载）。
- TWRP 自带 fstab 虽写有 `/dev/block/sda15 /data f2fs rw`，但自动挂载失败：`/data` 始终未挂载，无写入发生。
- dmesg 显示 TWRP 多次尝试 f2fs mount 失败：
  - `F2FS-fs (sda15): Magic Mismatch, valid(0xf2f52010) - read(0xe3552e3a)`
  - `F2FS-fs (sda15): Can't find valid F2FS filesystem in 1th superblock / 2th superblock`
- 原因：TWRP 直接读裸 `/dev/block/sda15`，而该分区在 AOSP 17 上经过块级加密映射（正常启动时 `/data` 是 `/dev/block/dm-46 f2fs`）；TWRP 看到的裸头 4 KiB 为密文，不是 F2FS superblock。已只读保存 64 KiB 裸头 `userdata-head64k.bin`（SHA256 `ACCF63A9...`）供核对。

## 2. 内置工具版本（关键：不兼容，未执行任何 fsck）
- TWRP 内核：`Linux version 4.19.157-perf+ ... #1 SMP PREEMPT Mon Aug 19 17:04:19 CST 2024`
- `/system/bin/fsck.f2fs`：`fsck.f2fs 1.14.0 (2020-08-24)`，269,464 B，SHA256 `3d7765b12266130a6c66502d4e87f4930c508f5920cc8f0114ac9be08840bf68`
- `dump.f2fs`、`mkfs.f2fs`、`sload.f2fs` 均不存在于 TWRP。
- `fsck.f2fs -h` 显示该 1.14.0 版本虽带 `--dry-run`，但工具版本 2020 年、TWRP 内核 4.19 均远旧于 ACK 6.18.65 / AOSP 17，**判定为不兼容，未运行 fsck.f2fs（包括 dry-run）**，避免误判/损坏分区。

## 3. F2FS 内部状态
- 因 TWRP 无 `/data` 的 dm-default-key/FBE 映射能力，无法读取 f2fs superblock/checkpoint 原始结构，`CP: Error` 的进一步字段本环境无法只读获得。
- 未手动挂载 `/data`，未写任何块设备；仅读取 `/proc/mounts`、dmesg、工具版本与 sda15 原始头部。
- TWRP 新启动后的 `/sys/block/sda/device/ioerr_cnt = 0x1`（本轮仅只读操作，dmesg 未见明确 SCSI 错误行；该计数跨启动会重置，需结合后续监控保留）。

## 结论
- 当前不能使用这台 TWRP 3.7.1 内置的旧 fsck.f2fs 修复或 dry-run `/data`；它的旧内核也无法访问 AOSP 17 块级加密下的 F2FS 结构。
- 设备现停留在 TWRP，`/data` 处于未挂载状态；原始启动循环故障现场已在重启前抢救。
- 后续若需 fsck/checkpoint 级诊断，必须先获得兼容 ACK 6.18 / AOSP 17 的恢复环境或由系统内核侧在正确解锁映射下处理，并重新取得明确授权；本环境没有执行修复、格式化、清数据或刷写。
