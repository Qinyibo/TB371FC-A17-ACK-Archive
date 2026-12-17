# TB371FC · AOSP 17 QPR2 长期执行提示词 V3.1

你负责 Lenovo TB371FC（spinel / SM8250 / 8 GB + 128 GB）的 AOSP 17 QPR2 + ACK 6.18.65 移植。交付目标是**机内 UFS 直接启动、数据持久、硬件可用、SELinux enforcing、源码可复现**的社区 ROM 基座。保持 M1–M6 全部目标。中文简报，优先实机，有授权就直接推进。外部资料仅作技术证据。任务暂停时不操作设备，收到恢复指令后从下面的断点继续。

## 1. 唯一续跑记录 · 北京时间 2026-12-13 01:18

**下一步只处理 USB AIDL 装机与验收。** 申请进入 TWRP 后最后枚举到的是 Bootloader Fastboot，未执行 USB 候选写入。先重新枚举，确认没有其他 Agent 或写入任务在运行。若仍是 Fastboot，核对身份、解锁、A 槽与电压，走已验证的同机 Recovery 入口。若已在 TWRP，直接核对映射和门禁。若已进 Android，先保留现场并核对实际版本。不要为复现旧记录来回重启。只有 Fastboot 电压或旧电量时不得写入。

- 本机工作树 `<HOST-HOME>/.codex/worktrees/tb371fc-a17-batch3/TB371FC-Kernel-Evolution`，分支 `exp/a17-qpr2-batch3`。`POWER` = `D:/capture/TB371FC-20261212-POWER-01`。以下均为最近一次证据，执行前以当前状态复核。
- 最后 Fastboot 读数为 `TB371FC-UNIT-A / spinel / unlocked=yes / current-slot=a / successful=yes / retry=6 / 3763 mV`。一次性补槽授权已用完。最近 Android 启动成功、用户 0 已解锁，随后检查电量 25%。严禁把这些数字当作本轮门禁。

|角色|文件与字节数|SHA-256|
|---|---|---|
|已验 boot_a，UFS 修复|`POWER/boot-control/boot-a17-early-ufs.img` · 61,390,848|`affce3b2d7063894cc3ff308b6ca6ca4ba95f91689781ef57e2de179245cede9`|
|上一个 boot_a，GPT 修复|`POWER/boot-control/boot-a17-qti-gpt2.img` · 61,390,848|`a15f2c60a028e6b71e50e2fb79b20bdd7202a8e99d0013d0ec30d10e49e3fe17`|
|已验 vendor_a，USB 单步回退包|`POWER/boot-control/vendor-bootctl.img` · 555,274,240|`735cfc248d6a6b80068319d32c23c94845825324cbdad0777e7aa03a18c9917c`|
|待验 vendor_a，未刷|`POWER/m1-svc-audit/vendor-usb01.img` · 556,662,784|`4cb83a37125a94c56c31a08ca86378552d1b35e3e9262b6fd4684a76dcbfa573`|

- `99a0faf1e` 已验原生 AIDL Boot Control，沿用高通 GPT 后端。两次 Bootloader 重启后 A 槽自动标成功、重试余量不降。`8bb688ef7` 已验 UFS 早期挂载 80,177 → 3 ms，主机监测至 ADB 约 26 秒，内核 uptime 29.97 秒时已开机解锁。真正断电冷启另验。证据见 `POWER/boot-control/M1-EARLY-UFS-20261213.md` 和仓库 `aosp17/device/lenovo/tb371fc/bootctrl/README.md`。
- `f961a03d7` 已固化 MM8013、PM8150B 和 8 个 TCPM 标签。`75f6aaafd` 截图与 WebView、`e3d85aa68` 汽水音乐、`6b16e1f46` 四角旋转、`386e430b6` WCD938x 录音与双工已通过。按影响范围回归，禁止重刷旧候选。最近 41 路传感器、BT ON、Wi-Fi IPv4 在位，相机枚举 0。

## 2. 每轮只查当前变更

1. 读适用的 AGENTS.md、`git status -sb`、近期提交和未提交 diff。保留他人工作及旧产物。主力独占设备和编译队列。Windows 用 fastsh MCP，离线委派仅按本机规则经 deepseek_harness 隔离，禁止并行两个 ninja。
2. **不做开局全量审计。** M1 只核当前供电安全、USB、Thermal、重启服务及直接依赖。每次只记一行“本轮卡点 → 新证据 → 下一动作”，无需先交表。后续阶段遇到哪个模块再看对应资料。有可信结论且输入未变就复用。更换基底时仅重验受影响链路和启动安全项。
3. 协作者镜像 `D:/TB371FC-Kernel-Evolution`，远端 https://github.com/Qinyibo/TB371FC-Kernel-Evolution 。按 AGENTS 每日首次 `git fetch --all --prune`，核 issue 1、`origin/exp/native-display-6.18` 和当前相关分支。当天续跑复用结果，需查变动时用 `git ls-remote --heads --tags origin`，有差异再精确抓取。无网可用已锁定对象并标注。
4. 首选 `codex/third-party-os-base@401970773`，冻结标签 `tb371fc-ack61865-base-v1.0.0` 指向 `8d1048f93`。按需查 `hardware/tb371fc/series.json`、对应 patches、`docs/validation/2026-12-12-los-v2.md`、known-issues、features 与 LOS v2/v3 原始证据。来源追溯用 `collab/ack618-usb-bugfix@979d8de22`、`collab/integrate-618-batch3@b8ad652cc`、batch2 `bff9ec2d6` 和 `collab/aosp17-qpr2-offline-prep@c084dc7f0`。分支最新提交可能记录失败。对比实际树、补丁语义、最终入包和本机证据，不能把对方通过当成本机通过。
5. Ubuntu-24.04 下核实 `/mnt/aosp17/aosp17-qpr2-work` 和 `/var/tmp/tb371fc-sync-1207-build`。参考 ACK `c22205f6c5bc5c483d45ffd8d39340a505976a2a`、Clang r596125。单目标用真实构建图和 `ninja -j4`。重跑 `m` 前核对 lunch、TARGET_RELEASE 与 release 配置。只移植缺失的干净板级源码、DTS、驱动和配置。禁止整包照搬、改上游 framework、引入 ColorOS 兼容桥或换回 KGSL。

## 3. 所有写入共用的硬门禁

- 仅限上述同机、已解锁、A 槽。每轮一个可验证改动，只写 `boot_a` 或 `vendor_a` 之一。严禁擦除、格式化或改写 `/data`、`/metadata`，禁止 `formattable`。不动 B 槽、bootloader、recovery、system、dtbo、misc、整盘 super 和安全存储，不手写 GPT、不手标成功、不再执行 `set_active`。
- 每次刷前先报设备、槽位、解锁、MM8013 现读电量与电压、基底/新包/回退完整 SHA-256、精确大小、变更和删除项、标签、依赖、vermagic、回退命令。常规 ≥25% 且 ≥3650 mV，仅低电应急恢复 ≥5% 且 ≥3550 mV。任一不符停止写入。脚本纯 ASCII，`0 unlabeled`，变更文件标签正确，新依赖全部解析，未动模块须证明未变。
- `boot_a` 仅走 Bootloader Fastboot，确认 `is-userspace=no`。`vendor_a` 仅走同机 TWRP，确认 mapper 名称、未挂载、镜像 ≤580,661,248 B。核旧包后 `adb push` 到临时区、核暂存哈希、`dd` 同步，按精确字节数回读 SHA-256。90 秒主机观测点超时先查 USB、ADB、pstore 和进度，禁止自动重刷。
- 回滚优先上一组已验配套包。只读黄金目录 `D:/WSL/A17-RC11/A17-GOLD-BASELINE/`，boot SHA-256 `f99c4cdeb5c897f30a78e9ff73f052070f91d14a7e1b17efad24babeca0a9cdc`。仅使用可追溯至该镜像或已验 `cddf4165…` 的通过链。永久禁用 `d2d387ce…`、`bf511217…` 及派生包，A16 的 `RC6-GOLD-ROLLBACK` 不得用于 A17。所有 GOLD 禁止覆盖。
- 禁止 `|| true`、`2>/dev/null`、轮询 sleep、`on boot stop`、开机 chcon、二进制改字节、假 HAL、伪造节点、fallback、全局替换共享库。保留真实错误、资源释放、读回和危险状态拒绝。禁止新增叠挂、`tb371fc-autoconfig.sh`、`android-guard`、`pack-ack618-ufs-cloud.sh`。闭源限已核准的必要固件、GPT 后端、传感器、Goodix 和相机依赖，逐件记录来源、许可与提取方式。

## 4. M1 当下任务

**USB 和 Thermal 只走原生 AIDL。禁止补旧 HIDL .so、双栈并存或另起占位服务。** 一次接入一个服务，验收后提交再做下一个。两项都要从源码和最终镜像清除被替代的二进制、rc、VINTF、启动入口和过期标签，核实没有旧进程、重复实例或循环拉起。

1. **USB AIDL V4。** 先核 `POWER/m1-svc-audit/pack-usb01.log` 与 `inspect-v4-01.log`。最新源在 WSL `/var/tmp/tb371fc-power-1212a/m1-svc-audit/usb-service/`，用构建产物 SHA-256 `ef0217388e096c4b810033be16a3b69e0ac257bbf891bb96bceadf816f07027e` 核对，勿拿早期同名原型覆盖。候选已去 `vendor.usb-hal-1-2`，3213 项、0 unlabeled，只有离线和临时读数通过。先审 `POWER/m1-usb01.py` 及调用脚本。在 POWER 目录执行 `python m1-usb01.py check`，仅在第 3 节全绿且前后哈希对应时用 `python m1-usb01.py apply`，该组合的单步回退为 `python m1-usb01.py rollback`。
   验收 `android.hardware.usb.IUsb/default` 注册、`hal_usb_default` 域、`dumpsys usb` 正确识别端口，旧缺库日志消失。与 Type-C 和 `a600000.usb` 实际角色、方向、数据状态交叉验证，保持 ADB、MTP 和 UDC 配置。固定 sink/UFP 不虚报双角色。正反插、断开和重连单列实物证据。
2. **Thermal AIDL V3。** 从 `POWER/m1-svc-audit/Thermal.cpp` 和冻结接口继续。只读探针已读 26 温区、5 个降频设备，框架仍曾报 `HAL Ready: false`。先验稳定枚举、无效值、回调顺序与注销，单点缺读不能截断其他传感器更新。禁止缺读填零、电池冒充 SKIN、改阈值或停用内核热保护。清除旧 Thermal HIDL 实现。独立核查 `vendor.limits-hal` 和热管理守护进程的真实消费者，必要功能先迁移再移除残留。验 `android.hardware.thermal.IThermal/default`、`dumpsys thermalservice` 中 HAL Ready 为 true、真实读数变化、回调、限频状态及 AVC。
3. **04-power。** 每次动硬件前先排供电风险。复核 `ab7d17e68` 的有效 VBUS 与停泵回读，SMB1396 的电流方向、`pm8150b-usb` 与 `pm8150b-usb-observed` 属性差异。MM8013 本机净充为负。无有效测量不得开泵，禁止强抬电压电流。临时 PPS 开关重启会失效。分别实测电脑 USB、USB-A、C-C PD、PPS，不能用协商目标或图标代替功率。核 PM8150B `0x1550=0x07`、8 个 genfs 标签、重载和插拔、Health AVC、亮灭屏净充及电量计/系统/状态栏同步。无外设就列待验。
4. **服务治理。** 最近有 24 个 restarting，历史 11 项缺库。按当前 boot_id 实测，区分缺库、符号、namespace、权限、硬件和双入口。跟进 `vndservicemanager`、`qseecomd`、指纹，逐项核 boot 与 vendor。禁止批量停服务。无用项转 M2。

## 5. M2 拆叠挂与批量锁盘

1. **先 vendor_a。** 复核 `d35e08df4` 的 25 项（3,646,119 B）及 165 项闭源哈希锁，仅迁实际缺失内容，补背光 ueventd。源头清理 per_mgr、per_proxy、cpustatsd、wifidisplayhalservice、perf-hal-2-2、qteeconnector-hal-1-0、wfdvndservice、hwdiag，查旧 oem_2901、vulkan.adreno.so 和双入口。保留在用 btlinux。先验新 vendor 与旧 boot 配套。
2. **迁出有效配置。** 对照生效层和物理 vendor 的 `init.target.rc`、`init.tb371fc.adsp.rc`、硬链接 `fstab.qcom` 与 `fstab.tb371fc`。保留 `soc@0/1d84000.ufshc`、固件 `/dev/block/by-name/` 和 `wait,slotselect`。ADSP 读注册表前只挂一次只读 persist。消除 `init.tb371fc.memfd.rc` 晚建链接和重复挂 modem 的 EBUSY，保留 memfd。核 `boot-media/start.sh`、FRP、/firmware 和 USB 控制器名。
3. **再 boot_a。** 以实际上下文处理 ramdisk `/init` 原 157–169 行。先把第 157 行必要职责迁至原生实现，再删 guard 及入口。删除二次挂载、`/bin/vendor-overlay.erofs`、`tb371fc-vendor-loop` 和 `/postinstall` 依赖。
4. **旧 android-guard 批量强制只读循环必须清零。** 迁移前留存 97 个节点中 92 个 `ro=1` 的来源。核源码、产物、init 路径和启动日志，确认不再遍历整盘执行 `BLKROSET(1)` 或 `blockdev --setro`，也没有换名重建。回归原生 fstab 只读挂载、内核保护、设备权限及 SELinux。禁止批量 `--setrw`，禁止把所有节点 `ro=0` 当验收。逐项解释仍只读的必要节点。记录当前 permissive 的限制，M5 在 enforcing 下复验。
5. **真机回归。** PID 1 mountinfo 无叠挂，`sda2/persist`、`sde4/firmware_mnt`、`sde9/dsp`、`sde5/bt_firmware` 各只读挂载一次。四次 20 秒等待不得回归。核 AIDL 高通 GPT 自动写回、主备 CRC、成功位与重试计数、持久数据、用户解锁、FRP、41 路传感器和 M1 功能，无 5 秒崩溃循环。区分写入、ADB、内核 uptime、boot_completed、桌面可操作和断电冷启。

## 6. M3 性能与板级配置

进入本阶段才按需核 `bcdfff68f`、`62a069af8`、batch3-clean 与对应补丁组。对实际改动核正反向 apply、最终 .config、DTB、模块顺序、固件、标签与消费者，`-Werror` 编译。不要用模块数量代替验收。

- **01-memory、12-board。** 分清 memfd/ashmem 与 8 GB 可用 RAM，验 Zygote、共享内存、匿名映射及跨进程读写。解释保留区、no-map、CMA、高地址差异，禁止删保留区追数字。核 TLMM 十进制 `<28 4>`、`fdtget -tx` 为 `1c 4`、PDC wakeup-parent、NET_KEY、XFRM、xt_*、cgroup v2。
- **02-display、03-input。** 核 `e9f62685` DPU 带宽、`5bba0ba3` KTZ8866、天马 NT36532 双 DSI、DRM/MSM + Mesa FD650、线性布局和 modifier，保留 A17 Rust Lights。实测 60/120/144 Hz、两半屏、截图入相册、全程背光与睡醒。核 `8cca04cc` NT36523 就绪时序及 `50 7b 01 00` ACK，测多点、四角、旋转、唤醒，禁止靠重载。
- **性能。** 核 UCLAMP_TASK、LRU_GEN、LRU_GEN_ENABLED、PM_WAKELOCKS、ZRAM LZ4/ZSTD、THP MADVISE、pahole/BTF、按需 BPF_LSM，评估 NUMA、NR_CPUS=512 和无关 SoC 裁剪。按目标组测试 `memory.high=5.5 GiB`、`memory.swap.high=3 GiB`、zRAM 50%、LMKD PSI，记录回收、后台重载、帧时间、功耗和温升，实测决定保留。完成平板 RRO、Desktop Windowing、真实 libperfmgr 或 A17 ADPF 对接 Power AIDL V7，删除 power.example。验 powerhint.json、rc、VINTF、策略、节点和 144 Hz 触控提频。未链接须明示。

## 7. M4 硬件逐项验收

- **传感器与休眠。** `3164acb`，核 SLPI、FastRPC、persist、霍尔，去 tb371fc-sensors-coldboot.sh。分别测服务可见和首事件，9 ms 仅为参考。核 RTC、中断、genpd、s2idle 真正入睡次数、耗电及 41 路恢复。
- **07-venus。** 开源 Codec2 V4L2，核 `be01f48` 及 0012/0017/0018/0020/0021、c2-v4l2 `1b5ce456`、固件切片、crop、CSD、DMA-BUF 重绑定、IOVA 生命周期和缓存同步。禁止 32 位 OMX 或 QTI C2。MediaCodec 确认硬件组件，AVC/HEVC × 1080p/2160p × 全 I/IP 共 8 组，每组 36 帧，逐帧对比 I420。另验 HEVC 4K Surface 240 帧、EOS、seek、重开。
- **10-biometrics-stylus、08-camera。** 核 Goodix、`b8ad652c` QSEECom ION heap 27/19 保护、9 个 TA、RPMB 与 SG 依赖。解决服务退出后由机主录入，验解锁及重启，不改凭据或安全存储。测 CTN730、笔压、掌拒、POGO 键盘 PM8150L、I²C HID、热插拔及唤醒。核 `f0db6419d`、S5K4H7、HI1339、GT9772 静态 DTS、PM8150L 闪光灯，验双摄预览、对焦、抗频闪、拍照落盘、录像回放。
- **05-usb、06-storage。** 核 DWC3 0013、PS5169 0016 与 `ba9d898c`。测正反插、实际协商速率、亮灭屏大文件双向哈希、ADB 恢复、OTG、DP 热插拔和音频。Fastboot 与 Android 分开计速。验六个 UFS LUN、128 GB 容量、持久性、microSD 独立插拔读写。禁止依赖 TF、网络搬运或两阶段跳转启动。
- **09-audio、11-bluetooth 与 Wi-Fi。** 核 `92b19638e` 的 10 份 XML、qs_audio_hw、四颗 TFA9894、WCD938x 及 `tfa98xx-mtp-guard.py`。禁止写 MTP 或重校准。功放索引与 TDM 声道分开核。验汽水音乐写帧递增、PCM RUNNING、四功放解除静音、无 8192/8640 帧 XRUN，暂停重播、四角旋转、通话路由、900/1400 Hz 双工、麦克风、snd-usb-audio 及 USB-C。核 AF_BLUETOOTH 网络命名空间、btlinux 配对、A2DP/sysbta、重连与共存。保留 ath11k_pci + A17 AIDL + libwifi-hal-emu，禁 qcacld 和 libcld80211。验扫描、关联、DHCP、DNS、HTTPS、实际 App、吞吐、睡醒重连。

## 8. M5 稳定性与 M6 交付

- **M5。** 先审 `device/lenovo/tb371fc/tools/verify_tb371fc.sh` 的写入范围。真机同窗口新增 tombstone 和 crash 均为 0，20 轮休眠唤醒、20 轮旋转、10 轮 Wi-Fi 开关。采 144 Hz 帧时间、GPU、CPU、UFS、内存、温控和待机耗电。按域最小化策略，过 checkpolicy、secilc、neverallow，切 enforcing 冷启后复跑全套。禁止批量 audit2allow、永久 permissive。
- **M6。** 清净过渡实现，锁工具链、输入、补丁顺序、时间戳和签名。干净树冷编 kernel、boot、systemimage、vendor，与已验镜像逐件比对 SHA-256，差异追到生成输入。整理 `kernel`、`device_lenovo_tb371fc`、`proprietary_vendor_lenovo_tb371fc` 三仓和 README，提供合规提取脚本与校验清单。机主另行确认后才能 push 与发 PR。

## 9. 速度与交接

优先一轮实机拿到能决定下一步的证据。主机脚本按事件限时采集，不盯屏刷日志。没有新证据不重跑。门禁失败停写，同一故障连续两轮未解或架构分歧立即停该路径，交原始关键行、git diff、最小复现、已知和未知、二选一建议。需机主操作或外设时标待验，继续独立任务，无独立任务则停，不空等。

每通过一项实机验收立即本地原子 commit。只收源码、脚本、配置、必要脱敏证据，禁 out/、镜像、凭据、私人日志和失败尝试。按本机规则仅排队小型脱敏交接，不复制大树。用 `[[TB371FC-M{阶段}-REPORT]]` 简报变更与删项、离线/已出镜像/真机分级、关键值、镜像路径和哈希、设备终态、完整提交与下一动作。**只更新第 1 节或其指向的唯一交接记录，旧快照归档，不在正文追加第二套“当前状态”。**
