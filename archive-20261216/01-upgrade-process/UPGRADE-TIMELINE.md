# 升级时间线 · 从原厂到 A17 当前态

每阶段均给出仓内权威文档指针（`docs/PORTING/` 位于仓库根目录的 `docs/PORTING/`，在 `exp/a17-qpr2-batch3` 分支上；capture 文本在 `../capture-text/`）。结论严格区分已验/候选/受阻，不把历史窗口拼成当前通过。

## 阶段 0 · 原厂与历史基线（对照样本，非当前系统）

- 设备 Lenovo TB371FC / SM8250，bootloader product `spinel`，历史 A 槽、bootloader fastboot（`docs/PORTING/01-DEVICE-FACTS.md`）。
- 历史 ColorOS 16 R5：system Android 16 / SDK 36，vendor Android 11 / SDK 30、FCM 5，boot header v2，无 `vendor_boot`/`init_boot` 分区；R108/KB50 为 `4.19.325-perf+`。
- OriginOS iter35 样本：system Android 16 / SDK 36、vendor API 30/FCM 5，boot v2；与 R5 对比 kernel/DTB/DTBO 一致、ramdisk/system/vendor 不同。
- 旧私有仓基线分支与本机镜像哈希见 `docs/PORTING/02-SOURCE-MANIFEST.md` 第 2 节。

## 阶段 1 · 离线取证与组合决策（2026-11-20）

- 锁定 9 个公开源码提交（Linux 6.18.64、ACK android16-6.12 / android17-6.18、TB371FC 4.19 等），见 `../01-upgrade-process/SOURCE-MANIFEST-LOCKED.md`。
- 决策矩阵：排除原 4.19 模块直接用于 6.12/6.18（vermagic/modversions）、排除套用 GKI 的 vendor_boot/init_boot 布局（设备无此分区）、A16+A17 内核组合排除（`docs/PORTING/04-ANDROID-KERNEL-DECISION.md`）。
- Linux 6.18.64 参考构建 `BUILD_ONLY`：Image.gz + SM8250 参考 DTB + 1418 模块哈希齐全（`docs/PORTING/07-BUILD-BASELINE.md`）。

## 阶段 2 · kexec 探索（2026-11-25 ~ 11-28）

- TWRP 读回与暖快照、UI 恢复：`docs/PORTING/14,15,16,17`。
- kexec RAM 入口与 framebuffer 检查点：`18,19,20`；QEMU 仿真：`21`。
- 结论：kexec 仅作探索通道，最终路线转向原生 UFS boot（阶段 3）。

## 阶段 3 · ACK 6.18.65 原生 UFS 启动（2026-11-28 ~ 12-05）

- LOS23 / Android 16 首轮点亮与逐项硬件验收（test 067–128 冻结隔离）：`docs/PORTING/30–44`、`TEST-079*`…`TEST-093*`、`TEST-157*`…`TEST-168*`。
- 原生 UFS boot 全硬件化：`52`（UFS 原生）、`53`（有线 USB/ADSP）、`54`（SLPI 传感器）、`55`（POGO 键盘触控板）、`56–57`（冷启动传感器/自动旋转/手写笔）、`58–59`（144Hz 面板）、`60–61`（Venus H.264/HEVC）、`62`（息屏 USB 断连修复）、`63`（四扬声器 QS 冷启动）、`64`（Hall/合盖与 cpufreq）、`65`（USB OTG/exFAT）、`66`（板载 mic/USB 音频）、`67`（DPU 144Hz）、`68–69`（双摄与后摄 AF）、`71`（Goodix 指纹/QSEECOM）、`72–74`（PD/PPS/CTN730）、`75`（s2idle 审计）、`76–83`（Venus Codec2/DMA-BUF/DMAHEAP 迭代）、`84`（UFS 稳定性审计）。
- 关键知识沉淀：`ACK-KNOWLEDGE.md`（构建目录、工具链、上机/采集路径）、`ACK-ORDINARY-BOOT-REVIEW.md`、`BOOT-AND-USB-NATIVE-PLAN.md`、`UFS-NATIVE-BOOT-AUDIT.md`、`TEST-162-ACK-USB-NBD.md`。

## 阶段 4 · A16 整机化（2026-12-06 ~ 12-08）

- 同步与集成 QS 扬声器：`TB371FC-SYNC-2026-12-06.md`、`TB371FC-INTEGRATED-QS-STATUS.md`；分支 `collab/tb371fc-sync-20261206`、`collab/integrated-qs`、`collab/qs-standalone`（本仓全部保留）。
- Venus/Codec2 与 DMAHEAP 收敛：`76–83` 系列文档与 `patches/diagnostic/codec2-*`。

## 阶段 5 · Android 17 RC 迭代（2026-12-09 ~ 12-11）

- RC1–RC11 逐轮构建/刷写/验证：`../capture-text/TB371FC-20261209-A17-RC1/` … `TB371FC-20261210-A17-RC9/`（含回退基线 RC9 raw/sparse，见 RELEASE 清单）。
- A17 专线：Wi-Fi（`A17-2026-12-11-WIFI.md`）、QS ALSA（`A17-2026-12-11-QS-ALSA.md`）、应用网络（`A17-2026-12-11-APP-NETWORK.md`）、QSEECOM heap（`A17-2026-12-12-QSEECOM-HEAP.md`）；音频/电源专项在 `capture-text/TB371FC-20261211-CODEX-A17-WIFI/` 与 `TB371FC-20261212-POWER-01/`。

## 阶段 6 · 长跑攻坚与逐题收敛（2026-12-12 ~ 12-16）

- 2026-12-15 P0 长提示词（`capture-text/TB371FC-20261215-P0/TB371FC-A17-LONG-RUN-V3.8-UNATTENDED-20261216.md`）与 V3.8 台账（`../02-project-docs/V3.8.md`）确立无人值守、逐题单变量、证据门禁。
- 已验三镜像（详见 `../00-current-state/CURRENT-VERIFIED-STATE.md`）：
  - #04 QMP01：QMP combo 返回值/pipe_clk/common 资源守恒，boot_a 单变量刷入并回读一致；无坞窗口通过，带坞 DP 复测待条件。
  - PNO01：原生软件 PNO vendor（Wi-Fi 资源覆盖层）。
  - #MEDIA32：`TARGET_DYNAMIC_64_32_MEDIASERVER` 使 64 位 mediaserver 稳定运行，静默解码冒烟通过；Git 提交 `06eacc849`。
- 隔离候选（未刷写，见 CURRENT 文档表格）：#01 LPM02、#03 DWC3 诊断、#09 CHG02、#10 SMB1396 v2（`enable=0`）、#36 DP v2、#47 InputDispatcher。
- 其余题号状态见 `../02-project-docs/TASKS.md`（修订 229 快照）。

## 阶段 7 · #48 F2FS 事件与原生恢复（2026-12-16，当日闭环）

- 14:57 已验组合正常启动；约运行 1.5 小时后（主机约 16:21）`/data` 写入先报 EIO，16:36 `system_server` SIGBUS（SQLite WAL），其后 Zygote 每约 5 秒因 `Error changing dalvik-cache ownership : I/O error` 崩溃循环，停留在启动动画。
- 只读抢救（重启前）：debugfs 显示 F2FS `CP: Error`（checkpoint 错误停机，`/data` 仍 rw 挂载、`errors=continue`）；SCSI `ioerr_cnt=0x3`、UFS 健康在线；4MiB dmesg 环形缓冲被崩溃循环覆盖，最初触发行已丢失（#43 无跨重启 pstore）。
- TWRP 只读核验：TWRP 3.7.1（4.19 内核 + fsck.f2fs 1.14.0/2020）无法建立 dm-default-key 解密映射、版本与 ACK 6.18/A17 不兼容 → 明确拒绝运行旧 fsck（含 dry-run），零写入退出。
- 原生恢复：正常重启回 A17 后，ACK 6.18.65 内核经 `f2fs_recover_fsync_data`（check_only: 0，checkpoint `1b93da1e`）前滚恢复，`CP: Error → CP: Good`，256KiB fsync 探针通过，进入桌面。
- 基线修正（重要）：全新启动且 dmesg 从 0 秒起无 SCSI/UFS 报错时 `ioerr_cnt` 仍为 `0x3` 且写入窗口内不变 → 定性为正常开机探测基线（>0x3 才算新增错误）；首次触发诱因重点转疑 UFS 休眠恢复（Hibern8/autosuspend）、ICE/fscrypt 密钥状态或 F2FS 后台 GC/checkpoint，待复发取证。完整记录：`../capture-text/TB371FC-20261216-OpenCode/device-bootloop-1216/`（含 `bootloop-incident-20261216.md` 与 `reboot-android-20261216/RESULT.md`）。
