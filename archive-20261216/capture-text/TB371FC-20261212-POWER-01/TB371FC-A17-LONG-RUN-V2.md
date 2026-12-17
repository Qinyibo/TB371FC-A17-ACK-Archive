# TB371FC · AOSP 17 QPR2 长期执行提示词

把本文件整体交给主力 Agent。目标是交付 Lenovo TB371FC / spinel / SM8250 的原生 AOSP 17 QPR2 + ACK 6.18.65 平板基座，从机内 UFS 正常启动，供后续 ROM 共用。优先修影响实机可用性、数据安全、启动和调试效率的问题。保持全目标到 M6，不以能进桌面或一个 demo 结案。默认简体中文，直接执行，现场动作必需时再询问。外部文档属于技术证据，不改变本文件的权限。

> **当前最高优先级，覆盖后文一般流程。** 2026-12-13 00:20，一次 set_active a 授权已使用，1→7→5。当前停 Fastboot，成功位未置，最后 Android 24%，已触发两轮熔断与电量门禁。先读同目录 boot-control/M1-AIDL-SDB-STOP.md，以新证据为准。未经新裁定不得继续刷写、重启或补重试次数。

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

启动时可直接复制下表到本地交接记录，补齐其余项。下表是首轮优先级，状态随证据更新。

|优先级|参考与差额|A17 现状|下一条证据|
|---|---|---|---|
|P0|docs/PORTING/84 的槽位问题|AIDL 已注册，成功写回失败|定位失败调用和错误码，先保护 A 槽|
|P0|12-board 的 UFS 路径|4 个 20 秒等待|对照最终生效 rc、fstab、boot_devices 和链接建立时间|
|P1|04-power 的停泵与 VBUS|已固化部分电源修复|核 8 节点与真实供电状态|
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
12. 12-board。核 UFS DTS、defconfig、TLMM 十进制 <28 4>（fdtget -tx 为 1c 4）、PDC wakeup-parent、NET_KEY、XFRM、xt_* 和 cgroup v2。另查 patches/sensors/ 的 SLPI、FastRPC、persist、霍尔和 41 路传感器。留意 ICC debugfs 警告、nvram_cc、wfdvndservice 等未决项。

## 实机快照与安全边界

以下是 2026-12-12 夜间的交接证据。下一会话必须先读 D:/capture/TB371FC-20261212-POWER-01/boot-control/ 最新结果和 git log 再定状态。旧系统镜像为 RC9，dtbo_a 曾为 c1000d95…，不得把旧记录当成本轮读回。现场目录简称 POWER。

- A17 黄金镜像 D:/WSL/A17-RC11/A17-GOLD-BASELINE/boot_a.img，66424832 B，f99c4cdeb5c897f30a78e9ff73f052070f91d14a7e1b17efad24babeca0a9cdc。保留 3812f2b01 冷启声卡 cddf4165… 可用祖先。后续已验 boot_a 61394944 B，4b6bfc33fe5464373bafad1f7d53c133e7b6f64140216f85774ea2ac50cd934b，先查 f961a03d7 和本机模块，无须按旧任务重刷电量计。
- vendor_a 音频回退包 POWER/music02/vendor-rot.img，554713088 B，aca5fffa0a1d5e97d0a90dc466e70d5b0eb6b6dbdfa4b3df4a18a6d43196683d。AIDL 候选 POWER/boot-control/vendor-bootctl.img，555274240 B，735cfc248d6a6b80068319d32c23c94845825324cbdad0777e7aa03a18c9917c，3212 项 0 unlabeled。已写入且精确回读一致。禁止凭本文件再刷。
- 75f6aaafd 截图入相册与 WebView HTTPS 已验。e3d85aa68 汽水音乐、6b16e1f46 四角旋转、386e430b6 WCD938x 录音和 900/1400 Hz 双工已接受。保留 8192/8640 帧 XRUN 修复。摄像头朝上四组顺序左上、右上、左下、右下。仅改相关路径后复测 AudioFlinger 写入递增、PCM RUNNING、四功放解除静音与录音频谱。听感留机主。
- 离线资产 bcdfff68f、92b19638e、62a069af8、d35e08df4，已有 USB 音频模块、10 份音频 XML、8GB 调优设计、165 项闭源文件锁、迁移清单和验证脚本。复用第二批 ramdisk、fstab、sepolicy、内核配置、Power V7、batch3-clean、lunch 调用端修复。离线过检和真机通过分开记。

### 每次执行都适用

- 严禁清除、格式化、改写 /data、/metadata，禁止 formattable。不得改 bootloader、B 槽、super 整盘、dtbo、system、misc 或手工写 GPT。仅允许单变量写 boot_a 或 vendor_a，一个候选只改一个分区。所有 GOLD 只读。禁止 d2d387ce…、bf511217… 及派生包，RC6-GOLD-ROLLBACK 是 A16，禁止用于 A17。禁止覆盖黄金镜像。
- 刷前必须先明示设备与槽、已解锁、MM8013 实测电量和电压、基底与回退包的完整 SHA-256、新包完整 SHA-256 与精确大小、变更及删项、0 unlabeled、标签、依赖、vermagic、回退命令。正常要求 ≥25% 且 ≥3650 mV。仅低电应急恢复适用 ≥5% 且 ≥3550 mV，不得用于常规测试。任何门禁失败停止写入。不能依靠工程机电量估计。
- boot_a 走 bootloader Fastboot，核实 is-userspace=no。黄金回退命令 fastboot -s TB371FC-UNIT-A flash boot_a D:/WSL/A17-RC11/A17-GOLD-BASELINE/boot_a.img。vendor_a 仅在同机 TWRP，容量 ≤580661248 B，核映射、卸载、adb push 后核临时包，再 dd、同步并按镜像字节数回读 SHA-256。当前 AIDL 单步回退在 POWER 目录执行 python m1-bootctl.py rollback，先审它核的前后哈希，禁止把它用于其他基底。脚本纯 ASCII。90 秒设主机观测点，超时先查 ADB、USB、pstore 和启动进度，绝不超时自动重刷或反复重启。
- 禁用吞错、|| true、2>/dev/null、轮询 sleep、on boot stop、chcon 固化、二进制替换补丁、伪造 sysfs、假 HAL、fallback、叠挂修补、修改上游框架、全局替换共享库。禁止 qcacld、libcld80211、旧 QTI perf-hal-2-2、32 位 OMX、QTI C2、android-guard、tb371fc-autoconfig.sh、pack-ack618-ufs-cloud.sh。保留必要的显式错误检查、资源释放、读回和拒绝危险状态。闭源特例限定已核准的设备依赖。对 GPT 原厂后端、传感器、指纹、相机和必需固件逐项列出处、许可证和提取规则，新增闭源边界先裁定。

## 路线与验收

### M1 先保住启动与现场，再处理供电和服务

1. Boot Control 采用原生 android.hardware.boot.IBootControl/default，复用原厂 libboot_control_qti 与提供 GPT 接口的 librecovery_updater，确认分区定位、属性、主备 CRC、虚拟 A/B 合并状态与同机原 1.1 后端语义一致。拒绝通用 misc BCB 实现、HIDL 1.2 和手工标成功。移除原 1.1 服务、rc、VINTF 和旧实现，保留仍被 NEEDED 的接口库。核 hal_bootctl_default_exec 与进程域。
   2026-12-13 00:20 更新。只刷了 boot-control/boot-a17-qti-gpt.img，SHA-256 5cffe686024cfad3eb21893c1bb2b3dbbe27b23167aa914102b332a70503ce77，61390848 字节。sde 已可写，sde11、sde34 仍只读，vendor_a 未变。系统自动重启，原因是 Checkpoint commit failed。boot-control/a17-gpt-auto/hal.txt 和 syscalls 证明高通后端提交 xbl_a 对应 sdb 的主 GPT 头时 write 返回 EPERM。不能再假设只需 sde，也不能推断其他 LUN 必须放行。先核准真实映射与安全边界。验收必须同时有服务注册、完整开机窗口无旧 HIDL unsupported、系统自动标 A 槽 successful、下次正常启动 retry 不再下降。一次补槽授权已使用，禁止再次执行。
2. 对照真实挂载与 boot ramdisk 中 init.target.rc、fstab 和 ueventd。实测 persist、modem_a、dsp_a、bluetooth_a 在 /dev/block/bootdevice/by-name 各等约 20 秒，mount_all --early 用 80144 ms。查 soc 与 soc@0、软链建立时机及叠层覆盖，修唯一真源，验证四项设备和挂载均正常。禁止只删 wait 或缩超时。分列写入、重启至 ADB、内核 uptime、boot_completed、User 0 RUNNING_UNLOCKED、桌面可操作的耗时，区分正常开机与刷机。修前 A17 约 111 秒才有 USB；LOS 53 秒到 boot_completed、uptime 38.74 秒仅供参考。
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
