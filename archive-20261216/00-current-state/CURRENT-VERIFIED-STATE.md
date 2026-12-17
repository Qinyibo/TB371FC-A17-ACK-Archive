# 当前已验状态（一页纸）· 2026-12-16

设备：Lenovo TB371FC（spinel / SM8250），A 槽（`ro.boot.slot_suffix=_a`），Bootloader product `spinel`，
已解锁（`unlocked: yes`），`androidboot.verifiedbootstate=orange`，SELinux `permissive=1`（正式收口见 #42）。
内核：`6.18.65-tb371fc-android16-firststage`（`#4 SMP PREEMPT Fri Dec 11 12:34:53 CST 2026`，以 2026-12-16
18:03 恢复启动的 dmesg 为准）；模块 vermagic
`6.18.65-tb371fc-android16-firststage SMP preempt mod_unload modversions aarch64`。

## 已验组合（当前在机，仅此组合有效）

| 分区 | 标签 | 字节数 | SHA256 | 来源/提交 | 存放 |
| --- | --- | --- | --- | --- | --- |
| boot_a | QMP01 | 31,657,984 | `3a376b41672bd28a7bafb423257abe2fcdf22b0468c5a18b66cac09297e388e6` | #04 QMP combo 返回值/资源守恒补丁（基线 boot-kb01 仅换 `phy-qcom-qmp-combo.ko`） | Git `images/boot-qmp01/` |
| vendor_a | PNO01 | 110,534,656 | `a3e011a718688dafda9c812d358dd755025c1e47d4e49ed14d1d16550572874c` | 原生软件 PNO（提交 `a479a7c74`） | Release `images-20261216` |
| system_a | MEDIA32 | 1,330,266,112 | `c1861cbf3741c8b14115235eb17f593832d35102734425c219599d6e8a2352bf` | `TARGET_DYNAMIC_64_32_MEDIASERVER := true`（提交 `06eacc849`）EROFS 手术 | Release `images-20261216` |
| recovery_a | TWRP 3.7.1_12-0（原厂分区，100MiB） | — | 见 TWRP staged 清单 | 仅作只读核验/回退工具，**不是修复工具**（4.19 内核 + fsck.f2fs 1.14.0 过旧，见 #48） | 设备分区 |
| dtbo_a | 历史在机（未改动） | 25,165,824（staged 副本） | 见 `TB371FC-20261207-TWRP-STAGED/SHA256SUMS` | 禁止在本归档流程中改动 | Git（staged 副本）`images/twrp-staged/` |

开发线：`exp/a17-qpr2-batch3` @ `06eacc849679670a321371ac776ec5579a7845ea`
（"a17: enable native 64-bit mediaserver"）。工作树另有 3 个他人未提交文件
（`aosp17/device/lenovo/tb371fc/device.mk`、`sepolicy/vendor/file_contexts`、
`sepolicy/vendor/hal_tb371fc.te`），差异见 `../manifests/batch3-uncommitted-3files.diff`，
不得夹带进任何已验镜像。

## 在机验证清单（2026-12-16 14:57 + 18:03 恢复启动双时点）

- `sys.boot_completed=1`，`ro.zygote=zygote64`，`init.svc.zygote=running`、`media=running`、`bootanim=stopped`。
- `mediaserver64` 以 `u:r:mediaserver:s0` 运行；静默 H.264 解码 35 帧通过，无 gralloc-mapper SIGABRT/新 tombstone（#MEDIA32）。
- QMP 模块 `phy_qcom_qmp_combo ... Live`，USB/键盘/触控板在线，无 `already disabled/unprepared` 重复关钟告警（#04 无坞窗口）。
- USB + 无线双路 ADB 同启动一致（同 serial/slot/boot_id）。
- `/data`：`/dev/block/dm-46 f2fs rw errors=continue`，104G/已用18G；debugfs `RW, CP: Good`；
  256KiB fsync 读写探针通过；SCSI `ioerr_cnt=0x3` 为正常开机基线（>0x3 才算新增错误）——见 `01-upgrade-process/UPGRADE-TIMELINE.md` #48 节与 `capture-text/TB371FC-20261216-OpenCode/device-bootloop-1216/`。
- 充电泵 SMB1396 `enable=0`（#10 候选未启用，禁止启泵升压）；静默/不自动解锁为运行规则，非镜像属性。

## 回退资产（字节级，任何刷写前必须在机外保留）

| 资产 | 字节数 | SHA256（节选） | 去向 |
| --- | --- | --- | --- |
| boot-kb01（KB01 基线，QMP01 回退） | 31,657,984 | `12738a6650...` 全文见 #04 结果 | 本地 `capture-text/.../Recheck/Kbd/` 清单 + Release 可选 |
| system RC9 raw（MEDIA32 回退） | 1,328,943,104 | `95238234...` | Release `system-rc9.raw` |
| system RC9 sparse | — | `c12a1eeb...` | Release（若存在） |
| TWRP staged：boot_a / dtbo_a / vendor_a.raw | 100,663,296 / 25,165,824 / 899,739,648 | 见该目录 `SHA256SUMS` | Release（boot/vendor）+ Git（dtbo） |

精确回退命令与刷写记录见 `../01-upgrade-process/FLASH-AND-ROLLBACK.md`。

## 未刷写隔离候选（不得冒充当前状态）

| 题号 | 候选 | SHA256 节选 | 状态 |
| --- | --- | --- | --- |
| #01 | boot-lpm02（QMP01 + `snps,usb2-gadget-lpm-disable`） | `75fe5ffe...` | 隔离，未刷；`images/boot-lpm02/` 有镜像副本 |
| #03 | DWC3 IRQ/清理诊断补丁 | `daad6542...` | 隔离诊断首选，未上机 |
| #09 | CHG02 vendor | `af8ed7c3...` | 隔离，未刷（关机根因未分流） |
| #10 | SMB1396 PPS 跳过 v2 模块 | `ce97c5e9...` | 隔离，`enable=0`，禁启泵 |
| #36 | DP ctrl v2 对象 | `b068c8b3...` | 隔离，未上机 |
| #47 | InputDispatcher 横屏下拉候选 | `70a717cf...` | 未编译/未上机，待专项授权 |

全文哈希与构建证据见 `../manifests/candidates-sha256.csv`、`../manifests/images-sha256.csv` 及
`../capture-text/TB371FC-20261216-OpenCode/` 各题号 `*-result.md`。

## 题号总览（49 题，截至台账修订 229）

- 已验：#MEDIA32、#32（POGO 键盘，仅防回归）。
- 待推进（有候选/待现场）：#04、#43、#36、#05、#01、#03、#02、#06、#07、#09、#10、#08、#18、#19–#24、#37、#39、#40、#41、#48（恢复后监控复发）。
- 受阻（缺硬件/现场/授权）：#HALL、#APEX、#47、#11–#17、#25–#31、#33–#35、#38、#42、#44、#45、#46。

逐题目标、下一步与证据指针见 `../02-project-docs/TASKS.md` 与 `ISSUES.md`（脱敏快照），
以及 `../04-capture-index/INDEX.md` 的题号→证据映射。
