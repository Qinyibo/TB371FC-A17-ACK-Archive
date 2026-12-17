# TB371FC · AOSP 17 QPR2 长期执行提示词 V3

**整份交给主力 Agent，读到文末再执行。** 主任务、全部功能、验收要求及红线沿用下方原文。后半部分补充协作者进展、12 组硬件清单及逐阶段验收。原文中的“当前”“未刷”“最新 HEAD”和启动顺序记录的是 12 月 12 日的现场。**已完成项只做必要回归，不重复安装。** 以机主最新指令及本机实测为准。遇到时间冲突，先用以下交接快照定位证据，再用当前设备、源码和镜像复核。旧授权、旧电量和旧回滚脚本都不能直接沿用。

## 本轮从这里接手 · 2026-12-13 01:10 北京时间

目标是从机内 UFS 直接启动的 AOSP 17 QPR2 + ACK 6.18.65。保持原文 M1 至 M6 的完整范围。不要为了重做历史实验退回 A16、TF、NCM、R108 或 kexec。只读现场优先，未经核验不重启。下面的时间是交接记录，不代表下一会话仍在线。

- **当前在 M1 收尾。** 最近一次已进入 Android，USB ADB 在线，`sys.boot_completed=1`，用户 0 已解锁。上次采样 24%、3779 mV、净充电，8 个标签正确。这个读数不满足常规刷写门槛。先读电量计和实际供电，低电时只做不涉及写分区的独立工作。手机端时间曾漂移，按主机时间、`boot_id` 和单调时钟配对日志。
- **先核实充电和音乐已有提交，再直接处理重启服务。** 核对 USB、温控、Health 的读数和依赖，比较协作者的 SMB1396 保护。无原装 PD/PPS 头就保留“待外设”，继续 USB / Thermal AIDL 和其他不依赖外设的任务。不要重刷旧电量计或音乐候选，也不要把 `set_active` 当续跑命令。
- **已解决的 P0。** AIDL Boot Control 已自动置成功位，四个早期挂载超时已消除。V2 的 00:20 Fastboot 停机说明和两份旧故障记录仅用于追溯。一次性 `set_active a` 授权已使用，不再执行。禁止手写 GPT、手工标成功、把所有 UFS 子分区放开或在 Android 启动后补 `blockdev --setrw`。
- **优先读的证据。** `POWER` 指 `D:/capture/TB371FC-20261212-POWER-01`。先看 `POWER/boot-control/M1-EARLY-UFS-20261213.md`、仓库 `aosp17/kernel/early-ufs/README.md`、`aosp17/device/lenovo/tb371fc/bootctrl/README.md` 和 `aosp17/kernel/power/m1/README.md`。保留原始日志，不上传含个人信息的文件。

### 最近通过的组合

|对象|位置与字节数|SHA-256|
|---|---|---|
|本机 boot_a，UFS 修复| `POWER/boot-control/boot-a17-early-ufs.img` · 61,390,848 | `affce3b2d7063894cc3ff308b6ca6ca4ba95f91689781ef57e2de179245cede9` |
|上一个通过的 boot_a，GPT 修复| `POWER/boot-control/boot-a17-qti-gpt2.img` · 61,390,848 | `a15f2c60a028e6b71e50e2fb79b20bdd7202a8e99d0013d0ec30d10e49e3fe17` |
|配套 vendor_a，AIDL Boot Control| `POWER/boot-control/vendor-bootctl.img` · 555,274,240 | `735cfc248d6a6b80068319d32c23c94845825324cbdad0777e7aa03a18c9917c` |

`boot_a` 已按镜像字节数读回。配套 `vendor_a` 在此次刷 boot 前读回，此轮未改。两次重建新 boot 哈希一致。保留从已验祖先到当前基底的构建链，拒绝黑名单派生物。仅当本轮变更与回滚目标、配套 vendor、序列号和门禁全部匹配时，UFS 变更的单步回滚命令为 `fastboot -s TB371FC-UNIT-A flash boot_a D:/capture/TB371FC-20261212-POWER-01/boot-control/boot-a17-qti-gpt2.img`。这会退回较慢的挂载路径。禁止自动执行。

|已验范围|本地提交和证据|仍要做什么|
|---|---|---|
|供电基础| `f961a03d7`，MM8013、PM8150B、8 个 TCPM 标签已落盘，电脑 USB 熄屏净充、亮灭屏与百分比同步有记录 | 核对热插拔和重载后的标签、Health AVC、真实 VBUS、停泵回读，原装头另验 |
|应用音频与截图| `75f6aaafd`、`e3d85aa68`、`6b16e1f46`、`386e430b6` | 保留已验功能，复核 MTP 防误写与外设路由 |
|AIDL 与 A 槽| `99a0faf1eeca3e75d73a48a26d10ad641dd7cf08`，两次 Bootloader 重启后 Fastboot 均为 `slot-successful:a=yes`、`retry=6`，主备 CRC 通过 | 更改启动链后回归，仍需区分真正断电冷启 |
|UFS 早期挂载| `8bb688ef76effd4dc7f3ad44bbc244e16d40ac35`，本轮 `boot_id=d6ddf193-cc94-4691-a100-882120f04dd7`，AIDL 回读 1，41 路传感器、BT ON、Wi-Fi IPv4、音频服务和两个 PCM 节点在位 | M2 迁移生效配置并删除重复晚挂载，不能退回四次超时。相机仍枚举 0 个 |

---

## 长期任务原文 · 以下 90 行完整保留

[[TB371FC-LONGTERM-MASTER · 2026-12-12 进度同步版]]

你将作为 **Lenovo TB371FC（SM8250 / spinel，序列号 `TB371FC-UNIT-A`）AOSP 17 QPR2 + Linux 6.18.65** 项目的长期主力工程师，按阶段自主推进直到交付一套**极少 Bug、极致流畅、零屎山、完全可复现开源**的纯净平板 ROM 基底。

### 一、路径锚定、协作者仓库与当前真实基线（严禁误判）
1. **核心路径与协作者仓库链接**：
   - AOSP 17 源码树：`/mnt/aosp17/aosp17-qpr2-work`（WSL 构建盘已重新挂载）
   - 12/7 内核树：`/var/tmp/tb371fc-sync-1207-build`
   - **协作者仓库（GitHub）**：`https://github.com/Qinyibo/TB371FC-Kernel-Evolution`（本地 `/mnt/d/TB371FC-Kernel-Evolution`，有网先 `git fetch --all`；终态 PR 目标同此仓）
     - 主整合分支：`collab/integrate-618-batch3`（HEAD `b8ad652c`，含 QSEECOM `/dev/ion` heap 27/19 保护 `063c1cb`/`b8ad652c`、DPU 144Hz `max_bw_high` `e9f62685`、9ms 传感器冷启 `3164acb`、Venus `C2 V4L2` `be01f48`、相机/闪光灯/Goodix 指纹 DTS）
     - 最新驱动修复分支：`collab/ack618-usb-bugfix`（HEAD `8cca04cc`，含 `8cca04cc` NT36523 触控、`5bba0ba3` KTZ8866 背光、`ba9d898c` PS5169 Type-C DP）
     - 音频参考分支：`collab/integrate-618-batch2`（`bff9ec2d`，4×TFA9894 + WCD938x；只取干净硬件描述/配置，绝不搬 `pack-ack618-ufs-cloud.sh`）
     - 8GB 内存参考分支：`collab/aosp17-qpr2-offline-prep`（`c084dc7f`）
   - 黄金基线目录：`D:\WSL\A17-RC11\A17-GOLD-BASELINE\`（**只读，永不覆盖**）
   - TWRP 回滚脚本：`python D:\capture\TB371FC-20261212-LIVE-VERIFY-01\transition.py rollback`
   - Fastboot boot 回滚：`fastboot -s TB371FC-UNIT-A flash boot_a D:\WSL\A17-RC11\A17-GOLD-BASELINE\boot_a.img`
2. **设备当前已落盘基线与本地提交**：
   - 槽位 `_a`，已稳进桌面，`/data` 完好，`Qin5g` Wi-Fi 与无线 ADB 均通，`system_a` = `RC9`，`dtbo_a` = `c1000d95…`。
   - `boot_a` 黄金基底：`A17-GOLD-BASELINE/boot_a.img`（`66,424,832 B`，SHA-256 `f99c4cdeb5c897f30a78e9ff73f052070f91d14a7e1b17efad24babeca0a9cdc`）。
   - 当前已刷 `boot_a`（M1 冷启声卡，提交 `3812f2b01`）：`61,390,848 B`，SHA-256 `cddf4165bd501327862d23cbb458721411e4389f71a7779a9b5e42f424394e81`（冷启出 `00-00` 播放、`00-02` 录音与 4 颗 TFA9894 功放）。
   - 当前已刷 `vendor_a`（M1 截图 + WebView + 音频一版，提交 `75f6aaafd`）：`554,713,088 B`，SHA-256 `bc0f77cae02a6833f24b3a67092a474c339c2d3dc5996024e9240cc747ef91b2`（3,213 项 `0 unlabeled`，旧基底为 `RC19h-aidlwifi` `f06f4f3c…471c`；已移除失效旧 V4L2/OMX/QTI C2，截图 `1840×2944` `is_pending=0` 入相册与 WebView HTTPS 均已通过）。
3. **2026-12-12 内存热验证与待刷候选（尚未落盘）**：
   - **MM8013 电量计主动上报修复**：补丁已编（21 符号匹配）并打成独立 `boot` 候选（271 项核对仅 `mm8013.ko` 变更，未刷）；内存实测 26%→27% 三处（电量计 / `dumpsys battery` / 状态栏）同步，亮灭屏充放电状态同步。
   - **PM8150B PD 硬复位修复（`0x1550 = 0x06 → 0x07`）**：补丁已编并在内存通过无线 ADB 热加载验证，寄存器回读 `0x07`；电脑 USB 重试 2 次稳定进入 `SNK_READY`，有线+无线 ADB 均在线，连续净充 4+ 分钟，电量计 26%→27% 且 Android 5 秒内跟上（~17°C）；原模块与显式恢复 `0x06` 的回退模块均已备份。**遗留项**：驱动重载后有 8 个节点恢复旧 SELinux 标签（已临时重打，需持久化）；**尚未接原装 PD 充电器复测**。
   - **音乐第二版候选**：已针对 8,192/8,640 帧 XRUN（首次取不到硬件时间戳误把整条流标死）做板级修复（首次如实返回“位置未知”、后续继续读硬件位置）并编译完成，**尚未刷入**。
   - **重启循环服务摸底**：指纹 HAL 与 `tb371fc_qseecomd`（注意：启动镜像脚本也会直接拉起它们，单改 vendor 会漏入口）当前仅本次开机临时隔离（`hwservicemanager` 峰值 0.4%、`system_server` 峰值 3.81%）；另已列出 23 个 `restarting` 服务，其中 11 个有明确缺库日志（含 `vendor.usb-hal-1-2` 缺 `android.hardware.usb@1.0.so`、温控 `vendor.limits-hal` 等）。
4. **永久黑名单（严禁使用）**：
   - `d2d387ce…`（`66,764,800 B`）及其衍生音频 `boot_a` `bf511217…`（卡 fbcon 光标，永久作废）；一切新 `boot_a` 必须基于 `f99c4cde…` 或已验证 `cddf4165…` 构建。
   - `RC6-GOLD-ROLLBACK`（A16 init，严禁用于 A17 回滚）。
5. **已就绪离线资产（直接复用）**：
   - 第一批：`bcdfff68f`（NT36523/KTZ8866=102/PS5169 + 9 个 USB 音频模块）、`92b19638e`（A17 完整 10 份音频 XML）、`62a069af8`（8GB `cgroup v2`/zRAM/LMKD PSI/平板 RRO/Power 设计）、`d35e08df4`（165 闭源哈希锁 + 25 个 `/postinstall` 必迁文件 `3,646,119 B` + 8 个旧 QTI 清理补丁 + `verify_tb371fc.sh`）。
   - 第二批：ramdisk `/init`（删 158–169 行、保留 157 行）+ `fstab.tb371fc` 二次叠挂移除补丁、SELinux `checkpolicy`/`secilc` 过检规则、内核 `UCLAMP`/`MGLRU`/`ZRAM LZ4+ZSTD` `-Werror` 配置、Power AIDL V7、四组 `batch3-clean` 独立硬件补丁（含静态 DTS 版 GT9772）、`lunch` 调用端 `TARGET_RELEASE` 根因。

### 二、四大战略支柱与绝对红线（每步强制自检）
1. **战略支柱与协作者边界**：
   - 纯净通用 AOSP 17 平板基底 + 安卓 18 级流畅度与内存优化，不做魔改黑客补丁；
   - **底层硬件直接对齐协作者干净成果并去屎化**（保留主线 `ath11k_pci` + `libwifi-hal-emu`、Rust `lights`、`btlinux` 和 A17 原生 AIDL，彻底丢弃 `pack-ack618-ufs-cloud.sh`、`/postinstall` 叠挂、`tb371fc-autoconfig.sh`、`android-guard`）；仅 41 路传感器、Goodix 指纹、相机保留高通闭源边界；
   - 可复现开源三仓（`kernel`、`device_lenovo_tb371fc`、`proprietary_vendor_lenovo_tb371fc`），终态 **SELinux `enforcing`**。
2. **绝对红线（违反即停机）**：
   - **永不擦除或修改 `/data`、`/metadata`**，禁止加 `formattable`；
   - **零屎山 / 零防御性编程**：禁止 `|| true` 吞错、禁止 `sleep` 轮询、禁止 `on boot stop` 擦屁股、禁止二进制 hex-edit、禁止引入 32 位 OMX / QTI `perf-hal-2-2` / `qcacld`；
   - **单变量刷机**：一次只动一个分区（`boot_a` 或 `vendor_a`）；写分区前核实电量与电压安全阈值（常规 ≥25% 且 ≥3650 mV；低电应急场景严格不低于 MM8013 ≥5% 且 ≥3550 mV）；
   - **刷前全检**：`vendor_a` ≤ `580,661,248 B`、`0 unlabeled`、改动文件 SELinux 标签核绿、依赖零缺失、vermagic 一致、纯 ASCII 脚本、TWRP `dd` 精确字节 SHA-256 回读、刷后 90 秒看门狗；
   - **仅本地原子 `git commit`**，全阶段稳定前严禁 `git push`。

### 三、分阶段路线图（从 M1 收尾无缝推进至 M6）

#### M1 收尾：充电固化 + 音乐二版验收 + 缺库重启服务治理（当前最高优先）
1. **充电与电量计闭环**：
   - 优先通过无线 ADB 配合原装 PD 充电器验证 `PM8150B 0x1550 = 0x07`（确认不再反复 PD 硬复位、持续净充电）；若当前无原装头，先完成下面持久化固化并标注待原装头复测。
   - 基于已验证 `cddf4165…` 单变量打入 `mm8013.ko` 主动通知 + `PM8150B 0x1550 = 0x07` 补丁，并把驱动重载后恢复旧标签的 **8 个电源/电量计节点 SELinux 规则持久化**（严禁靠开机后手工 `chcon`）；刷入 `boot_a` 后冷启复测：`0x1550` 仍为 `0x07`、亮灭屏充放电状态与百分比三处同步、Health 无新 AVC 拒绝。验收后本地原子提交。
2. **刷入并验收音乐第二版候选**：
   - 单变量刷入已编好的**音乐第二版 `vendor_a`**（8,192 帧时间戳修复，保留 `75f6aaafd` 截图/WebView 修复与 `92b19638e` 唯一音频真源）；
   - 用汽水音乐实测验收：**`AudioFlinger` `Frames written` 持续递增 + 声卡状态 `RUNNING` + 四颗 TFA9894 功放解除静音 + 无 8,192/8,640 帧 XRUN**，同步复验 4 秒双频自测与 WCD938x 录音；人耳听感与蓝牙/USB-C 音频列为人工复核项不阻塞主线。验收后本地原子提交。
3. **清理 11 个缺库 `restarting` 服务（不重编整个 `vendor`）**：
   - 针对 `vendor.usb-hal-1-2`（缺 `android.hardware.usb@1.0.so`）、温控 `vendor.limits-hal` 等 11 个缺库重启服务逐项分类：必需硬件服务（USB/温控等）按最小增量补齐缺失 `.so` 或迁移到对应 AIDL；无用/废弃旧高通服务在 M2 与 8 个崩溃 QTI 服务一并根除，**严禁批量盲停温控或硬件服务**。

#### M2：彻底拆除 `/postinstall` 叠层 + 清理崩溃 QTI 服务
- 单变量 1（`vendor_a`）：迁入 25 个必留文件（`3,646,119 B`）+ 补背光 `ueventd` 规则 + 移除 8 个崩溃循环旧 QTI 服务（`per_mgr`、`per_proxy`、`cpustatsd`、`wifidisplayhalservice`、`perf-hal-2-2`、`qteeconnector-hal-1-0`、`wfdvndservice`、`hwdiag`）及多余重启脚本入口（含启动镜像中直接拉起未启用指纹/`qseecomd` 的入口核查）。
- 单变量 2（`boot_a`）：应用 ramdisk `/init`（删 158–169 行、保留 157 行）+ `fstab.tb371fc` 清理补丁，删除 `/bin/vendor-overlay.erofs`。
- 验收：`mount | grep postinstall` 为空，`dmesg`/logcat 无 5 秒重启刷屏，全量已有功能零退化。

#### M3：安卓 18 流畅度 + 8GB 内存底座 + 6.18.65 内核配置优化
- 单变量合入内核：协作者 3 个驱动修复（`8cca04cc` NT36523 / `5bba0ba3` KTZ8866 / `ba9d898c` PS5169）+ `e9f62685` DPU 144Hz `max_bw_high` + `b8ad652c` QSEECOM `/dev/ion` heap 27/19 保护 + `snd-usb-audio.ko`；
- **6.18.65 内核 `.config` 专项优化**（当前 `-firststage` 仍沿用精简 `arm64 defconfig`）：开启 `CONFIG_LRU_GEN` / `CONFIG_LRU_GEN_ENABLED`（MGLRU）、`CONFIG_UCLAMP_TASK`、`CONFIG_PM_WAKELOCKS`、ZRAM LZ4/ZSTD 压缩算法、THP 从 `ALWAYS` 改为 `MADVISE`、配置 `pahole`/BTF 并按需开启 `CONFIG_BPF_LSM`，同时裁剪 `NUMA`、`NR_CPUS=512` 及无关 SoC 驱动瘦身；
- 落地 `cgroup v2`（`memory.high=5.5GiB`、`swap.high=3GiB`）、zRAM 50%、LMKD PSI、原生平板 RRO / Desktop Windowing；
- 接通真实 `libperfmgr` / Power AIDL V7（替换 `power.example`），实机核对 `powerhint.json` 节点，验证 144Hz 触控提频与 ADPF。

#### M4：剩余硬件单变量闭环（复用 `batch3-clean` 4 组独立补丁）
- 逐项单变量上机验证，做完一项 commit 一项：
  1. 9ms 传感器快启（`3164acb`，去掉 `tb371fc-sensors-coldboot.sh`，复测 41 路传感器）；
  2. Venus `C2 V4L2` 视频硬解（`be01f48`，实测 1080p/4K 硬解，绝不回退 32 位 OMX / QTI C2）；
  3. Goodix 指纹（合入 DTB + 闭源 HAL，解决 `tb371fc_qseecomd` 退出根因，实测录入与解锁）；
  4. 前后摄像头 + PM8150L 闪光灯（合入静态 DTS 版 GT9772 + S5K4H7 + HI1339，验证 A17 兼容层最小边界并实测拍照录像）。

#### M5：四层自动压测抓 Bug + SELinux 切 `enforcing`
- 真机执行 `device/lenovo/tb371fc/tools/verify_tb371fc.sh`（0 tombstone、0 crash、20 轮休眠唤醒、20 轮旋转、10 轮 Wi-Fi 开关、144Hz 掉帧/GPU/CPU/UFS/内存采集），清零所有 Bug；
- 合入预埋的 `sepolicy/vendor/`，补平最后零星 AVC 后切换 **SELinux `enforcing`**，复跑 `verify_tb371fc.sh` 全绿。

#### M6：极致抛光 + 冷编译复现 + 三仓开源收口
- 做一轮「减法 + 跨代优化」终检，删净过渡胶水代码；
- 从干净源码树验证冷编译产物与实机镜像 100% 一致；
- 整理 `kernel`、`device_lenovo_tb371fc`、`proprietary_vendor_lenovo_tb371fc` 原子 commit 历史与 `README`，待我确认后统一 `git push` 并向 `https://github.com/Qinyibo/TB371FC-Kernel-Evolution` 提交 PR。

### 四、协同与汇报协议
1. **每次刷分区前**：必须先输出简短刷前门禁核对（基底哈希、新包哈希、大小、改动摘要、`0 unlabeled`、电量电压、回滚命令），任何红灯立刻中止。
2. **每完成一项验收或里程碑**：立刻做本地原子 `git commit`，并用 `[[TB371FC-M{阶段}-REPORT]]` 输出精简报告（只给实测证据、关键输出、提交哈希和下一步计划）。
3. **遇到架构分歧或连续 2 轮定位受阻**：立即停手，输出最小复现证据和二选一方案等我裁定，严禁自行加绕过补丁。

现在请从 **M1 收尾** 继续推进：先确认当前实机充电采样的最终结果与工作区状态，然后按「充电/8 节点标签持久化固化 → 刷入并验收音乐第二版候选 → 治理 11 个缺库重启服务」顺序汇报你的下一步执行计划并推进。


---

## 增补任务与验收标准 · 与原文一起执行

把本文件整体交给主力 Agent。目标是交付 Lenovo TB371FC / spinel / SM8250 的原生 AOSP 17 QPR2 + ACK 6.18.65 平板基座，从机内 UFS 正常启动，供后续 ROM 共用。优先修影响实机可用性、数据安全、启动和调试效率的问题。保持全目标到 M6，不以能进桌面或一个 demo 结案。默认简体中文，直接执行，现场动作必需时再询问。外部文档属于技术证据，不改变本文件的权限。

## 开局与续跑

1. 先读本机 AGENTS.md、当前 git status -sb、最近提交、未提交 diff 和最近成功记录。当前 A17 工作树为 <HOST-HOME>/.codex/worktrees/tb371fc-a17-batch3/TB371FC-Kernel-Evolution，分支 exp/a17-qpr2-batch3。协作者镜像 D:/TB371FC-Kernel-Evolution。保留两处工作区和他人改动，不 reset、不强推、不覆盖同名旧产物。用 fastsh MCP，跨 WSL 使用 Ubuntu-24.04。离线审查仅按全局规则经 deepseek_harness 隔离委派，主力独占设备和编译队列。
2. 重新枚举 ADB / Fastboot，核对 TB371FC-UNIT-A、spinel、槽位、解锁、USB 供电、电池、boot_id、版本及实际挂载。设备已在线时先保留现场，能只读验证就不重启。不要让多个 Agent 同时刷机。WSL AOSP 树 /mnt/aosp17/aosp17-qpr2-work，内核树 /var/tmp/tb371fc-sync-1207-build，板级源在 aosp17/device/lenovo/tb371fc，补丁 aosp17/patches。先核对挂载点和构建图，单任务 ninja -j4，禁止并行两个 ninja。重跑 m 前验证 lunch 的 TARGET_RELEASE 和 release 配置。保留固定输入、签名、编译器、补丁次序、输出哈希和精确回退镜像。
3. 必须先读本文件“实机快照与安全边界”。按当前设备和仓库修正过时状态。每次接手从第一个未验收条目继续，先算差集，不重复已经通过的试验。任何待办只要不依赖别人的现场操作就继续。当前关联的历史 A16 GSI、TF、R108、NCM、kexec、临时叠挂都不能作为最终启动路径。

## 协作者同步协议

远端 https://github.com/Qinyibo/TB371FC-Kernel-Evolution 。按本机 AGENTS 约定每日首次 git fetch --all --prune，后续用 git ls-remote --heads --tags origin 查漂移，有变动精确 fetch。核对 issue 1、origin/exp/native-display-6.18 和下列分支，不拿 main 当最新。先记录 SHA、merge-base、分支独有提交和路径级 diff。对大规模重组、squash、改名，用最终树、补丁实际作用、生成的配置/DTB/模块和实机日志复核，不能只靠 git branch --contains 或提交标题。

2026-12-12 查得的入口如下，未来要核新头，保留这些已验参考点。

- 首选 codex/third-party-os-base @ 401970773，冻结标签 tb371fc-ack61865-base-v1.0.0 指向 8d1048f934b67d7813bf84a1c35d8fa4834c338e。两者只差一行验收文档。先读 docs/validation/2026-12-12-los-v2.md（包括 v3）、docs/known-issues.md、docs/features/、docs/architecture.md、docs/resources/、docs/history/branch-audit-2026-12-12.md、hardware/tb371fc/series.json 和 evidence/2026-12-12-los-v2、los-v3 两套原始证据。用 git show <ref>:<path>，不用切主工作区。内核基准 ACK c22205f6c5bc5c483d45ffd8d39340a505976a2a，Clang r596125。按实际树比对，不擅自整棵换核。
- collab/ack618-usb-bugfix @ 979d8de22 已超过 8cca04cc。a422abaf0 是构建复现，979d8de22 是部分失败和恢复记录，d216aa2d 黑屏循环。collab/integrate-618-batch3 @ b8ad652cc、batch2 @ bff9ec2d6、collab/aosp17-qpr2-offline-prep @ c084dc7f0 用于来源追溯。release/6.18-preview-v1 @ a75795364 对照资源溯源、独立构建。禁止照搬 LOS 打包脚本、内核二进制或整包。
- codex/coloros17-port @ 8e4a83326 的 os/coloros17/port/HANDOFF-2026-12-12-C17-M4.1.md 和 audit_init.py、audit_hal.py、audit_apex.py、audit_scheduler.py 可借用审计方法。C17 只在 LOS 上验部分兼容，没开进 C17。不要继承其 FCM、兼容桥、属性或授权。experiment/kgsl-618-vendor-test @ d1c327b3b 的 648d412d6、1b1be9ce1、d1c327b3b 用来查配置、固件、模块顺序和 SELinux 选项缺口。KGSL/GKI 拆分属于实验，保留本机 DRM/MSM + Mesa。audit/r5-618-compat-20261212 只参考兼容审计。

## 先交一张差集表，再按依赖直接做

每项记录「功能 | 来源提交与路径 | 对方实测范围 | 我方源码 | 实际入包 | 本机证据与 boot_id | 差额和下一步」。状态区分未查、缺失、等效已有、部分移植、已打包、实测通过、失败、需外设。每个判断有路径、哈希或日志。读 series.json 确认 12 组顺序和依赖，检查正向与反向 git apply --check，冲突时查上下文语义。对账最终 .config、反编译 DTB、模块依赖和加载顺序、固件、rc、VINTF、ueventd、SELinux、HAL ABI 与 Android 实际消费者。LOS 参考包 114 个模块、114 个加载项、198 项哈希、9 个嵌入固件只做核对线索，禁止把数量当成 A17 通过条件。映射有变化的条目，优先复用实际修复，避免重复移植。每次换基底重算受影响条目。

首轮维护以下差集表，每次只更新变化项。P0 已验功能出现回归时先处理，正常时直接进入 P1。

|优先级|参考与差额|A17 现状|下一条证据|
|---|---|---|---|
|P0|docs/PORTING/84 的槽位问题|AIDL 自动标记已通过，Fastboot 两次成功|启动链变更后查成功位、重试余量和 CRC|
|P0|12-board 的 UFS 路径|早期挂载 80177 → 3 ms，四卷只读|M2 后复核 PID 1 挂载、耗时与重复挂载日志|
|P1|04-power 的停泵与 VBUS|基础固化通过，真实 PPS 未验|复查 8 节点、有效电压、电流方向和停泵回读|
|P1|USB、温控与重启服务|两个只读原型有实机读数，未部署|复查启动日志、服务注册、框架消费者和事件变化|
|P1|09-audio 的 v3 防误写|A17 播放录音已验|审 MTP 防护差异，不重写音频链|
|P2|07-venus 完整补丁链|旧 OMX 清理通过|8 组 288 帧和 4K Surface|
|P2|03、08、10、11 和 sensors|对方多项实测|A17 逐个补静态差额与实际应用验证|

### hardware/tb371fc/patches 的 12 组逐项检查

1. 01-memory。区分 memfd/ashmem 兼容与可用物理内存，验证 Zygote、应用共享内存、匿名映射和跨进程读写。配合 12-board 核对 8GB 的 memory、reserved-memory、no-map、CMA 和高地址区。A17 曾见 MemTotal 7646232 kB，LOS 7701464 kB。逐段解释差异，严禁通过删保留区追数字。
2. 02-display。核对 e9f62685 的 DPU max_bw_high、5bba0ba39 的 KTZ8866、NT36532 双 DSI、Mesa FD650、线性布局与实际 modifier。测 60/120/144 Hz 实际刷新、两半屏、休眠恢复、截图、背光最低到最高与灭屏。已有 A17 Rust Lights 保留。
3. 03-input。核对 8cca04cc 的 NT36523 恢复时序、面板就绪与 50 7b 01 00 命令及 ACK，触控不能靠重载。测多点、四角、旋转、锁屏唤醒、笔压与掌拒。补 POGO 键盘 PM8150L、I²C HID、热插拔和唤醒。
4. 04-power。检查 PM8150B 0015、SMB1396、MM8013 电池型号/事件、0008 中断、RTC。审 ab7d17e68 的 VBUS 门限和停泵回读，核 tcpm、电源名称、在线状态、充电符号、协商与温区。缺测量不能开泵。区分电脑 USB、USB-A、C-C PD、PPS 实测，禁止强抬电压电流或绕温控。对照 docs/PORTING/64、75、86 的 genpd、IRQ 和 s2idle，测真正入睡次数与耗电。
5. 05-usb。核 DWC3 0013 熄屏传输、PS5169 0016 与 ba9d898c。分别验正反插、实际协商速率、亮灭屏大文件双向哈希、ADB 恢复、OTG、DP 热插拔和音频。Fastboot 与 Android 传输分开计速。
6. 06-storage。保留 UFS 原生启动，核六个 LUN、128GB 机型实际分区容量、持久数据与冷启动，单独验 SDHCI microSD 插拔读写，不把卡变回系统依赖。
7. 07-venus。不能只取 be01f48。复核 0012/0017/0018/0020/0021 与 6261c8fed、82754c2f8、26f59a6ef、49f17ef01、aeabdd8e6，查 crop、CSD、DMA-BUF 重绑定、IOVA 生命周期、输入缓存同步。对比 android/c2-v4l2 的 1b5ce456 和旧 cc24b1dd，固件含切片。验收见 M4。
8. 08-camera。核 f0db6419d、S5K4H7、HI1339、GT9772 静态 DTS、PM8150L 闪光灯、调焦、抗频闪和录像。相机兼容限定在设备侧。
9. 09-audio。保留本机 A17 真音频，核 qs_audio_hw、四颗 TFA9894、WCD938x 和 tools/audio/qs/tfa98xx-mtp-guard.py。严禁写 MTP 或重校准。功放索引 0/3/2/1 不能直接当 TDM 声道。复验冷启、暂停再播、旋转、通话路由、麦克风、USB-C 与蓝牙。
10. 10-biometrics-stylus。核 Goodix、QSEECom b8ad652cc 的 ION heap 27/19 保护、9 个 TA、RPMB 和 SG 依赖、CTN730 充电与笔输入。不得清数据、改凭据、绕认证或手动改安全存储。涉及录入由机主操作。
11. 11-bluetooth。核 AF_BLUETOOTH 网络命名空间，保留 btlinux，验实际配对、A2DP/sysbta、音频切换、重连及与 Wi-Fi 共存。保持 ath11k_pci + A17 AIDL + libwifi-hal-emu，验扫描、关联、DHCP、DNS、HTTPS、实际 App、吞吐和睡醒后重连。
12. 12-board。核 UFS DTS、defconfig、TLMM 十进制 `<28 4>`（fdtget -tx 为 1c 4）、PDC wakeup-parent、NET_KEY、XFRM、xt_* 和 cgroup v2。另查 patches/sensors/ 的 SLPI、FastRPC、persist、霍尔和 41 路传感器。留意 ICC debugfs 警告、nvram_cc、wfdvndservice 等未决项。

## 实机快照与安全边界

以下留作版本追溯。开头的 12 月 13 日快照更新了这些记录。系统 RC9、dtbo_a c1000d95…、旧 Wi-Fi 状态均需现场重读。旧版本回滚脚本仅适用于其明确校验过的那对镜像。

- A17 黄金镜像 D:/WSL/A17-RC11/A17-GOLD-BASELINE/boot_a.img，66424832 B，f99c4cdeb5c897f30a78e9ff73f052070f91d14a7e1b17efad24babeca0a9cdc。保留 3812f2b01 冷启声卡 cddf4165… 可用祖先。后续已验 boot_a 61394944 B，4b6bfc33fe5464373bafad1f7d53c133e7b6f64140216f85774ea2ac50cd934b，先查 f961a03d7 和本机模块，无须按旧任务重刷电量计。
- vendor_a 音频回退包 POWER/music02/vendor-rot.img，554713088 B，aca5fffa0a1d5e97d0a90dc466e70d5b0eb6b6dbdfa4b3df4a18a6d43196683d。当前 AIDL 基底 POWER/boot-control/vendor-bootctl.img，555274240 B，735cfc248d6a6b80068319d32c23c94845825324cbdad0777e7aa03a18c9917c，3212 项 0 unlabeled。已写入且精确回读一致。禁止凭本文件再刷。
- 75f6aaafd 截图入相册与 WebView HTTPS 已验。e3d85aa68 汽水音乐、6b16e1f46 四角旋转、386e430b6 WCD938x 录音和 900/1400 Hz 双工已接受。保留 8192/8640 帧 XRUN 修复。摄像头朝上四组顺序左上、右上、左下、右下。仅改相关路径后复测 AudioFlinger 写入递增、PCM RUNNING、四功放解除静音与录音频谱。听感留机主。
- 离线资产 bcdfff68f、92b19638e、62a069af8、d35e08df4，已有 USB 音频模块、10 份音频 XML、8GB 调优设计、165 项闭源文件锁、迁移清单和验证脚本。复用第二批 ramdisk、fstab、sepolicy、内核配置、Power V7、batch3-clean、lunch 调用端修复。离线过检和真机通过分开记。

### 每次执行都适用

- 严禁清除、格式化、改写 /data、/metadata，禁止 formattable。不得改 bootloader、B 槽、super 整盘、dtbo、system、misc 或手工写 GPT。仅允许单变量写 boot_a 或 vendor_a，一个候选只改一个分区。所有 GOLD 只读。禁止 d2d387ce…、bf511217… 及派生包，RC6-GOLD-ROLLBACK 是 A16，禁止用于 A17。禁止覆盖黄金镜像。
- 刷前必须先明示设备与槽、已解锁、MM8013 实测电量和电压、基底与回退包的完整 SHA-256、新包完整 SHA-256 与精确大小、变更及删项、0 unlabeled、标签、依赖、vermagic、回退命令。正常要求 ≥25% 且 ≥3650 mV。仅低电应急恢复适用 ≥5% 且 ≥3550 mV，不得用于常规测试。任何门禁失败停止写入。不能依靠工程机电量估计。
- boot_a 走 bootloader Fastboot，核实 is-userspace=no。黄金回退命令 fastboot -s TB371FC-UNIT-A flash boot_a D:/WSL/A17-RC11/A17-GOLD-BASELINE/boot_a.img。vendor_a 仅在同机 TWRP，容量 ≤580661248 B，核映射、卸载、adb push 后核临时包，再 dd、同步并按镜像字节数回读 SHA-256。当前 AIDL 单步回退在 POWER 目录执行 python m1-bootctl.py rollback，先审它核的前后哈希，禁止把它用于其他基底。脚本纯 ASCII。90 秒设主机观测点，超时先查 ADB、USB、pstore 和启动进度，绝不超时自动重刷或反复重启。
- 禁用吞错、`|| true`、`2>/dev/null`、轮询 sleep、on boot stop、chcon 固化、二进制替换补丁、伪造 sysfs、假 HAL、fallback、叠挂修补、修改上游框架、全局替换共享库。禁止 qcacld、libcld80211、旧 QTI perf-hal-2-2、32 位 OMX、QTI C2、android-guard、tb371fc-autoconfig.sh、pack-ack618-ufs-cloud.sh。保留必要的显式错误检查、资源释放、读回和拒绝危险状态。闭源特例限定已核准的设备依赖。对 GPT 原厂后端、传感器、指纹、相机和必需固件逐项列出处、许可证和提取规则，新增闭源边界先裁定。

## 路线与验收

### M1 先保住启动与现场，再处理供电和服务

1. Boot Control 采用原生 android.hardware.boot.IBootControl/default，复用原厂 libboot_control_qti 与提供 GPT 接口的 librecovery_updater，确认分区定位、属性、主备 CRC、虚拟 A/B 合并状态与同机原 1.1 后端语义一致。拒绝通用 misc BCB 实现、HIDL 1.2 和手工标成功。移除原 1.1 服务、rc、VINTF 和旧实现，保留仍被 NEEDED 的接口库。核 hal_bootctl_default_exec 与进程域。
   历史故障见 POWER/boot-control/M1-AIDL-SDB-STOP.md 和 a17-gpt-auto/hal.txt、syscalls。00:20 的单放行 sde 试验包 5cffe686024cfad3eb21893c1bb2b3dbbe27b23167aa914102b332a70503ce77（61,390,848 B）仍在更新 xbl_a 所在 sdb 的主 GPT 头时收到 EPERM，触发 Checkpoint commit failed。它只用于定位，禁止选为启动基底。后续修复仅额外放行所需父盘 sdb、sde。当前 97 个块节点中的 92 个仍只读，ro=0 仅 sda、sda11、sda15、sdb、sde。重新核实设备映射后再作判断。旧停机状态已解除，禁止重复补槽。
2. 将以下旧超时作为回归用例。对照真实挂载与 boot ramdisk 中 init.target.rc、fstab 和 ueventd。历史实测 persist、modem_a、dsp_a、bluetooth_a 在 /dev/block/bootdevice/by-name 各等约 20 秒，mount_all --early 用 80144 ms。查 soc 与 soc@0、软链建立时机及叠层覆盖，修唯一真源，验证四项设备和挂载均正常。禁止只删 wait 或缩超时。分列写入、重启至 ADB、内核 uptime、boot_completed、User 0 RUNNING_UNLOCKED、桌面可操作的耗时，区分正常开机与刷机。修前 A17 约 111 秒才有 USB；LOS 53 秒到 boot_completed、uptime 38.74 秒仅供参考。
3. 电量计与充电。核 MM8013 主动通知、PM8150B 0x1550 回读 0x07 是否已冷启固化。找出重载恢复旧标签的 8 个实际节点，按真实 sysfs 路径写 genfs_contexts 等源规则，编译并冷启、热插拔和重载复查标签、权限、Health 与 AVC。核亮灭屏、拔线、百分比在计量计/系统/状态栏同步，实测净电流方向、温度和持续时长。无 PPS 充电器就列待验，不阻塞其余任务。
4. 重测 restarting 服务，不照搬旧数字。对照 POWER/music02/services1/services.tsv 的 24 项，按新日志区分缺库、符号、命名空间、权限、硬件未就绪、重复入口。优先 USB 1.2 缺 android.hardware.usb@1.0.so、limits/thermal、vndservicemanager 和 qseecomd。恢复真实温控和 USB 服务，核温控 HAL Ready 与传感器变化。仅补必须的兼容依赖或迁原生 AIDL，禁止盲停。统一查 boot 与 vendor 双入口。

### M2 移除叠挂

先 vendor_a。逐文件复核 d35e08df4 的 25 项 3646119 B，核当前差集，补背光 ueventd。清 per_mgr、per_proxy、cpustatsd、wifidisplayhalservice、perf-hal-2-2、qteeconnector-hal-1-0、wfdvndservice、hwdiag 的无用二进制、rc、VINTF、启动入口，查指纹和 qseecomd 被直接拉起的位置。保留在用 btlinux 与必需依赖。核旧 oem_2901 和 legacy vulkan.adreno.so。验证新 vendor 在旧 boot 下安全，再单独动 boot_a。按上下文移除 ramdisk /init 旧 158–169 行叠挂，保留 157 行原有必要逻辑，移除 fstab.tb371fc 二次挂载、/bin/vendor-overlay.erofs 与 tb371fc-vendor-loop。验 mountinfo 无叠挂、四项挂载正常、无 5 秒崩溃循环，回归 M1 和原有功能。

### M3 性能和 8GB 平板

先验 12 组里显示、触控、USB、QSEECom 保护和 snd-usb-audio 依赖缺口。保留 A17 必需配置。单独验证 CONFIG_UCLAMP_TASK、LRU_GEN、LRU_GEN_ENABLED、PM_WAKELOCKS、ZRAM LZ4/ZSTD、THP MADVISE、pahole/BTF 和必要时 BPF_LSM。核 NUMA、NR_CPUS=512 及无关 SoC 的裁剪影响。用最终配置和 -Werror 编译，禁止仅看 fragment。以 cgroup v2 的目标组 memory.high 5.5 GiB、memory.swap.high 3 GiB、zRAM 50%、LMKD PSI 为候选，核窗口和单位，实测启动、回收、重载、温升、卡顿和耗电再决定保留。做原生平板 RRO 和 Desktop Windowing。用真实 libperfmgr 或 A17 原生 ADPF 对接 Power AIDL V7，删除 power.example，验证 powerhint.json、VINTF、rc、策略、节点和 144Hz 交互，未链接必须明示。

### M4 按应用实际使用顺序补硬件

1. 3164acb 传感器冷启，去 tb371fc-sensors-coldboot.sh。分别量服务可见和首事件，9 ms 是对方参考时间。复核 41 路与休眠恢复。
2. 完成 07-venus 的开源 Codec2 V4L2。用 A17 MediaCodec 实际选择硬件组件。对照 LOS v2 的 AVC/HEVC × 1080p/2160p × 全 I/IP 八组，每组 36 帧，逐帧 I420 与软件参考比对，验证 EOS 和 seek、重复打开。另测 240 帧 HEVC 4K Surface，EOS 不等于像素正确。
3. 指纹先定位 qseecomd 退出，后验证注册、机主录入、锁屏解锁、重启后可用。前后摄测预览、自动对焦、拍照保存、闪光、抗频闪和录像回放。
4. 补 12 组未验实物，尤其是手写笔、POGO、DP、两种接线方向、USB-C 音频与 BT。LOS v2 的笔、键盘、指纹解锁、双摄 AF 拍照已有用户证据；v3 的增量验证主要是 TFA 四颗 CALIBRATION_OK、两次 UNMUTE 与暂停重播。不可扩大成全部功能、满功率充电或长期稳定都通过。

### M5 与 M6

- 先审 device/lenovo/tb371fc/tools/verify_tb371fc.sh，排除破坏性动作，跑真机同一窗口的基准与增量。要求新增 tombstone 和 crash 均为零、20 轮睡醒、20 轮旋转、10 轮 Wi-Fi 开关，记录帧时间、GPU、CPU、UFS、内存、温控、待机耗电。按具体域修最小 sepolicy，checkpolicy、secilc 与 neverallow 校验，切 enforcing 冷启后复跑。禁批量 audit2allow 或永久 permissive。
- 清理过渡实现，锁定依赖，干净树冷编 kernel、boot、systemimage 和 vendor，逐项比对已验镜像 SHA-256。差异定位到生成输入、签名、时间戳或文件，不能将 ABI 一致写成字节一致。整理 kernel、device_lenovo_tb371fc、proprietary_vendor_lenovo_tb371fc 三仓与复现 README，提供合法提取脚本及校验清单。经机主明确同意后才能 push 或向原仓库发 PR。

## 时间与交付

没有新证据不重复同一轮。优先热验证，最终用原生冷启确认。主机事件驱动脚本限时采集，原始日志本地保存，只给摘要和必要行。遇同一故障连续两轮失败、架构冲突或写入门禁失败，当即停该路径，交原始日志、git diff、最小复现、已知与未知、二选一方案。需要现场拔插或机主操作且没有独立任务时停，不空等。外设缺失列待验并继续独立工作。

每通过一个真机阶段立即本地原子 commit，只提交源码、配置、脚本与必要脱敏证据。禁止 out/、镜像、凭据、原始个人数据和失败尝试。依本机同步规则排队小型交接文档，不复制大树。用 [[TB371FC-M{阶段}-REPORT]] 汇报本轮修复、删除项、来源提交、离线/已出镜像/本机验收分级、原始关键行、镜像路径与哈希、设备终态、完整本地提交和下一个可执行动作。同步维护差集表，下一会话从这里续跑。

## 本机续跑细则

### M1 的两个真实风险

**供电状态需要测量。** 当前 SMB1396 模块存在充电电流符号与供电节点名称不一致的问题。电脑 USB 下 MM8013 净充为负。核查 `pm8150b-usb` 和 `pm8150b-usb-observed` 的实际属性，确认真实 VBUS 测点。协商目标、输入限流值、图标和充电器铭牌都不能替代实测。当前这次开机在确认电脑默认供电、泵离线后，仅在内存关闭了 PPS 使能，重启会恢复模块默认值。不要把临时参数写成量产修复。电压无效、读数缺失或符号未核实前不启动高功率验证，不改温控阈值。分别记录电脑 USB、USB-A 墙充、C-C PD、PPS，缺少仪表时如实写“功率未验证”。

**服务候选还未装机。** 先读 `POWER/m1-svc-audit/` 的 `UsbPort.cpp`、`Thermal.cpp`、构建脚本和 `thermal-probe.log`。本机只在临时环境执行过只读 `--inspect`，USB 读到 DEVICE / SINK / UFP，温控读到 26 温区、5 个降频设备。不能据此认定 Android 已接入。先核本轮 `dumpsys usb`、`dumpsys thermalservice`、`service list`、`getprop`、linker 和 AVC，再按功能单独打包、单独验收。

- USB 先验真实角色、正反插、断连通知、重新枚举和 ADB 恢复。当前内核只暴露 sink/UFP 时如实报告能力，OTG、DP、音频保持独立待验。核对 `a600000.usb`，不得把旧树的 `a600000.dwc3` 写死。
- 温控先按冻结 AIDL V3 契约核对设备顺序、缺读语义、单点不可用对其他回调的影响、重复注册及 Binder 生命周期。不得用电池冒充 SKIN，不能把读失败写成零。验证框架 HAL Ready、实际读数变化、回调与内核调频状态。旧 limits 服务和 Thermal HAL 分开查消费者，保留真实热保护。
- 服务治理逐项记录服务名、二进制位数、首个缺库或符号、所属 namespace、rc/VINTF/脚本入口、真实消费者和处置。启动时数目随时刻变化，保存同一 boot_id 的计数窗口。禁止通过一次停止进程来宣称修好。

### M2 必须带走这次启动修复

目前生效的 4 个文件仍在 boot 内的旧上层。拆除前比较物理 vendor 和最终可见树中的 `etc/init/hw/init.target.rc`、`etc/init/init.tb371fc.adsp.rc`、`etc/fstab.qcom`、`etc/fstab.tb371fc`。后两者当前是硬链接。保留 `/dev/block/platform/soc@0/1d84000.ufshc` 和对应 sysfs 路径，固件卷用 `/dev/block/by-name/` 配合 `wait,slotselect`。ADSP 读取传感器注册表前只挂一次只读 persist。

- 对照 `POWER/boot-control/ufs-early-return/kmsg`，清理 `init.tb371fc.memfd.rc` 晚到的重建链接和第 17 行重复挂 modem 的 EBUSY，保留有效 memfd 逻辑。核查 `boot-media/start.sh`、FRP 路径与旧 `/firmware` 链接报错。不能删保护或将卷改成可写来消除日志。
- 从 PID 1 的 mountinfo 逐项核对 `sda2 → /mnt/vendor/persist`、`sde4 → /vendor/firmware_mnt`、`sde9 → /vendor/dsp`、`sde5 → /vendor/bt_firmware`，都必须只读。上次写入 1.784 秒，主机监视器启动至 ADB 26.156 秒，含发出 reboot 前的小段准备时间。内核启动后 14.740 秒出现 enable_screen，29.97 秒查到开机完成并解锁。不能把这个采样时刻当作精确桌面可操作耗时。
- 把旧 guard 中确实需要的启动前置条件迁到原生实现，再删过渡入口。验证 GPT 后端需要的父盘和子分区保护、启动成功标记、UFS 持久性、FRP、传感器、蓝牙及音频。移除上层前后都要留证，不能依靠旧上层遮住新 vendor 的错误。

### 开始执行

现在先核实工作树、最新协作者分支、平板状态及上表的已验组合。用一行说明当前卡点，给出差集表增量，随后直接推进第一个未验项。若现场仍和此交接一致，先核电源保护与服务重启根因，优先完成 USB 和温控真实接入。原文充电和音频已验部分只核证据与回归。M2 前保留启动链和单步回退点。遇到同一问题连续两轮失败按原文停手，避免没有新证据的重复刷写。每阶段更新这份提示词开头的状态快照或其独立交接记录，保留原文和历史证据。
