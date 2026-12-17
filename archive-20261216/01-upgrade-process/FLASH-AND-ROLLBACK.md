# 刷写与回退 · A 槽门禁与真实记录

> 规则继承自 `../02-project-docs/MASTER.md` 与 V3.8 第五节：仅 A 槽 `boot_a`/`vendor_a`（及有单独记录的 `system_a` 手术）按门禁分开刷写；禁止动 `dtbo`、B 槽、bootloader、整盘 super、misc、GPT、用户数据与 GOLD。刷前在机外保留回退镜像与 SHA256，刷后回读核对；双路 ADB 同一启动逐次重验。下文 `<DEVICE-SERIAL>` 为脱敏后的设备序列号占位。历史刷写均有当轮授权与复核记录（见各题号 `*-result.md`），本归档不因整理而新增任何刷写授权。

## 通用门禁（每镜像必做）

1. `fastboot getvar current-slot` = `a`、product=`spinel`、`unlocked=yes`、`is-userspace=no`，分区容量核对（如 `partition-size:boot_a` = `0x6000000`）。
2. 本机核镜像 SHA256 与清单一致后才允许发送；发送后设备端回读（`dd … | sha256sum`）与镜像逐字节一致才算成功。
3. 连续验证：Android `sys.boot_completed=1` + 模块/服务状态 + 对应题号冒烟；失败即按回退表停刷回滚，不连环试错。

## boot_a · QMP01（fastboot 路径，已验）

- 刷入：`adb -s <DEVICE-SERIAL> reboot bootloader` → `fastboot -s <DEVICE-SERIAL> flash boot_a boot-qmp01.img`（Sending/Writing OKAY）→ `fastboot reboot`。
- 回读：`su 0 dd if=/dev/block/by-name/boot_a bs=4096 count=7729 | sha256sum` = `3a376b41672bd28a7bafb423257abe2fcdf22b0468c5a18b66cac09297e388e6`。
- 回退：`fastboot -s <DEVICE-SERIAL> flash boot_a boot-kb01.img`（31,657,984 B，`12738a6650a52f4bfed2372624ce18945de3102bd649a99b3de47a13682147bd`）。
- 全记录：`../capture-text/TB371FC-20261216-OpenCode/04-qmp/candidate-result.md` 第 5 节。

## system_a · MEDIA32（TWRP dd 路径，已验；含失败尝试留档）

- 失败尝试（保留不删）：fastbootd 闪刷三度失败，见 `../capture-text/TB371FC-20261216-OpenCode/MEDIA32/flash-attempt1-failure.md`、`flash-attempt2-3-failure.md` 与 `fastboot-flash-system_a*.log`。结论：该机 fastbootd 路径不可靠，system_a 只走 TWRP 路径。
- 成功路径：
  1. TWRP 3.7.1_12-0 root ADB，`adb push system-media32.img` 到 `/tmp/system-media32.raw`（约 50.5s，设备端 `wc -c` 与 `sha256sum` 双核）。
  2. 双备份核对：目标 device-mapper `system_a` 的 `dm/name`、大小（1,330,266,112）、`getro=0`、serial/slot/product/verifiedbootstate/orange/twrp 版本全过（脚本 `media32-write-system_a.sh`，SHA256 前缀 `a23329d5...`，全文见同目录）。
  3. `dd bs=1048576 conv=fsync` 写入 `/dev/block/mapper/system_a` → `sync && blockdev --flushbufs` → `head -c 1330266112 /dev/block/mapper/system_a | sha256sum` 回读 = `c1861cbf3741c8b14115235eb17f593832d35102734425c219599d6e8a2352bf` → `WRITE_OK`。
  4. 切回 Android 复核回读一致 + boot_completed + mediaserver64 冒烟（35 帧）。
- 回退：RC9 raw（1,328,943,104 B，SHA256 `95238234...`，Release `system-rc9.raw`）或 sparse（`c12a1eeb...`）按同一 TWRP 路径写回并回读；回退前先备份当前 system_a 回读哈希（当轮记录在 `system-a-backup-verify.txt`）。

## vendor_a · PNO01

- 成品 `vendor-pno01.img`（110,534,656 B，`a3e011a718688dafda9c812d358dd755025c1e47d4e49ed14d1d16550572874c`，Release 资产）。刷写与回读的逐条记录在 `../capture-text/TB371FC-20261215-P0/Night-1216-0237/Recheck/PNO/` 目录内（含构建/手术清单），复现时以该目录为准，先核哈希再按其记录通道刷写、回读一致后才进入下一步；回退基线用 TWRP staged 的 `vendor_a.raw`（899,739,648 B，Release）或刷前备份并留哈希。

## TWRP staged 回退集（2026-12-07）

`capture-text/TB371FC-20261207-TWRP-STAGED/`：`boot_a.img`（100,663,296 B，Release）、`dtbo_a.img`（25,165,824 B，Git `images/twrp-staged/`）、`vendor_a.raw`（899,739,648 B，Release），完整性以该目录 `SHA256SUMS` 为准；同目录 `recovery-preflight.sh`、`rollback-preflight.sh`、`restore-original.sh`、`write-transaction.sh` 与 `verified-write.log` 为当轮事务记录，本归档原样保留。注意：staged 集是历史回退参考，不是当前已验组合（当前为 QMP01/PNO01/MEDIA32），禁止整套无核对回灌冒充当前态。

## #48 恢复（无刷写路径，供同类事件参照）

F2FS `CP: Error` 时不要用旧版 TWRP fsck（4.19 + fsck.f2fs 1.14.0，无法建立 dm-default-key 映射且版本过旧，#48 已实证拒绝执行）。正确路径：只读抢救 dmesg/挂载/F2FS 状态落盘 → （如 `/data` 有需保留数据先拉取）→ 正常重启回系统让 ACK 6.18.65 内核经 `f2fs_recover_fsync_data` 前滚恢复 → 核 `CP: Good` + fsync 探针 + `ioerr_cnt` 基线。完整记录：`../capture-text/TB371FC-20261216-OpenCode/device-bootloop-1216/`。再次触发先抓 0 秒起 dmesg，不反复重启。
