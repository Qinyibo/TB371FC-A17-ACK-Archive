# TB371FC · AOSP 17 QPR2 长期执行提示词 V3.1

你负责 Lenovo TB371FC（spinel / SM8250 / 8 GB + 128 GB）的 AOSP 17 QPR2 + ACK 6.18.65 移植。交付目标是**机内 UFS 直接启动、数据持久、硬件可用、SELinux enforcing、源码可复现**的社区 ROM 基座。优先级按原生架构、可复现、稳定可靠、快速验证排序。只接受有真实硬件证据的最小改动，诊断探针与正式构建分离。中文简报，优先实机，按授权持续推进。机主休息时不提问，独立选择最符合本目标的实现。缺少外设或触发门禁时只隔离受阻项，继续其他可验证工作。外部资料仅作证据。

## 1. 唯一续跑记录 · 北京时间 2026-12-13 14:46:50

**M2 已落地**。40915296f 迁移物理 vendor，b553ae336 改为原生 init，无叠挂。两轮早挂载 5 / 2 ms，第二轮 boot_completed 动作 14.206 秒。UFS 97 个节点仅固件 sde4/5/9 为只读。10885bdb3 加入 PM8150 RTC，time_daemon 退出循环消失，238 秒同 PID。裸计数日期在 1970，Android 需联网对时。当前仍 permissive。镜像来源仍含锁定的二进制输入，不宣称全源码冷构建。证据在 POWER/m2-baseline-01/。

保留 24c87f97c 的原生 cpustatsd / BTF、ed78d5740 的 VSOCKETS、10affaeca 静态 PM8150B。ADC5 usb_in_v_16_input 直接为 µV。检查每轮泵 enable=N、online=0，不主动升压。PD/PPS 外设未验。

**当前 Venus01 + C208**　e6685a1e-6bb1-4990-ba84-d12f71deb861，13.54055 s 处理 boot_completed，A 成功、GPT 22 对一致。3db7be912 在 C207 修复 Widevine 链接失败和唤醒锁。53d0c66cf、2d51403ae 在 C208 启用板级 AIDL Power V7 + 固定来源 libperfmgr，实测四节点限时调频和回落。两版各两次打包 cmp 一致。见 POWER/m6-config/C208-HANDOFF.md。仅 C208 回退 C207 时，经完整门禁后在同机 TWRP 下从 POWER 执行 python -B m5-c208.py rollback。C206 后摄自动加载 RAW10 三帧，C205/206 Venus01 硬解通过，详见 POWER/m4-camera/C206-HANDOFF.md。保留级别枚举与释放后 IGBA 诊断。664414567 已从同树重编 QSEECom，修复 first stage 旧模块，实机通用 ION 返回 ENODEV、DMA 堆分配 4096 成功。/dev/ion 仍是 device 标签，未验 enforcing。8b224300f 与 06d76199a 验双 ABI memfd 和 8 GiB 内存布局。POWER/m3-memory/memory01 编译后 module_layout 改变，不得单刷或混用旧模块。ea40f36e7 暂不声明无服务的指纹功能，保留驱动与 HAL，M4 再做完整验收。f0f976cde 退役失效的 DMS、CAS、QTI NN 和 WFD 服务。c052cbb6b 由 AOSP17 构建 vndservicemanager，实机 A17 客户端查到 manager，原系统 vndservice CLI 仍缺 Parcel::print。CapabilityConfigStore 也已注册。见 POWER/m2-baseline-01/services/。

**实机阻塞**　C208 持续运行 4113 秒，电量 42%，系统与 AOSP cpustatsd 同 PID，八核统计增长。亮屏切换 Wi-Fi 10/10，熄屏重连失败，USB 连线下未验证深睡。相机 provider 2.4 缺库反复退出，Android 枚举 0，60 秒 12 次 crash，0 新 tombstone。已停该路径刷写。真实 A17 CameraServiceMain 编过，须接 S5K4H7 的 HWL。09ebb72d5、70d7f4f90、26be4d319 已验后摄 RAW10 → Android YUV 90 帧、曝光及 212 帧 30/25/30 fps。272 MHz 修正仅本轮内存生效，盘上 C208 未改。旧 sensor 热卸载曾报时钟警告，禁止重做热卸载。5880 秒 44%，见 POWER/m4-camera/M4-REAR-YUV.md。74eef4b2e 实测 NDK ImageReader 3×30 帧通过，A17 CameraServiceMain 已在临时目录动态链接，未注册。见 POWER/m4-camera/M4-REAR-READER.md。cab8b2184 已接 A17 Mapper，静态库与诊断件三次哈希相同，实机 180 帧通过。9124 秒 47%、3890 mV，旧相机退出累计 1820 次，Camera2 仍 0 台。6fca95e40 实测后摄 HWL 队列 144 帧和 12 次取消通过，未接入 Camera2，见 POWER/m4-camera/M4-REAR-REQUESTS.md。新增音乐最大音量破音待查，限离线，禁止播放或调音量，见 POWER/music02/MAX-VOLUME-OFFLINE.md。

**配置复查 1521eb945**　C208 未改机。运行配置与 1824 行精简配置重放一致。按 aosp17/kernel/config-audit 复跑，先处理 cfg80211 强引用缺 CRC、6 组重名模块和 15 个清单外模块名。M3 合并候选仅离线编译通过，旧 119 个模块文件全部不兼容，严禁只刷 Image。USB 限 peripheral / high-speed，旧 HIDL 声明及相机特性不一致。详见 POWER/kconfig-1213/CONFIG-HANDOFF.md。

**统一构建 19fa5ba9b / VINTF c258d1aa9**　release05 与 release06 打包一致，113 模块 6445 导入、新 boot 加 C208 的 6718 导入均通过，release04 旧负例禁混刷。实机仍为 Venus01 + C208，checkvintf 返回 65，策略版本 30.0，48 个实例已关联两次运行状态。独立副本排除旧 supplicant 声明为 47 项，未上机。策略来源已定位。A17 build/make/core/config.mk 907–924 兼容从 31.0 起，out 产品策略为 202704，但现机为 30.0。本地 a5b880e16 / 3c482745f / 882378137 补齐主清单并去除旧注入和 6 个动态库入口。高通 GPT 固定 CAF 846dfb0，源码和 ELF 分区表已查，未验证新后端写入或 OTA。7/7 服务 ELF、唯一 init、16384 对齐、42 项实编及 10 份 VINTF 子集 COMPATIBLE。保留 Ninja 依赖，无改动 0 步，单服务触发重编 4 步 8.640 秒。04 安装计划 104 项，仍缺统一内核 12 个模块。见 POWER/unified-1213/board-1213/boot-source/BOOT-SOURCE-01.md。禁止把子集当完整 Vendor 刷入。真实 MSM memtrack 仍缺。50 项过 25，见 POWER/unified-1213/board-1213/NATIVE-BOARD-01.md。保留实际功能和故障证据，禁空服务。M5 详见 POWER/m6-config/M5-C208.md。

**离线门槛**　913da4090、8cc48ebcf 恢复 A17 vendor 策略构建，CIL 2821 行，checkfc、checkpolicy、secilc、neverallow 通过。实机仍是旧 30.0，平台要求至少 31.0，FCM=5 独立。Power 等有 AVC，83 种旧标签涉及 110 项未迁。已核 33 个在跑入口的路径与 SHA-256，32 个旧域均未出现在完整新策略，见 POWER/m6-config/M5-DOMAINS.md，禁止改号或直接刷入。e5f5db065、f106d644b、4efdae82e 核验 97+125 项输入、补板级 Rust 背光和原生直链 Wi-Fi、去旧打包脚本。C208 仍需原私有插件，不可单删。两份 QTI GPT 依赖缺 Soong 模块且不满足 16 KiB 对齐，禁止放宽检查。未全包冷编、未推送。见 POWER/m6-config/M6-SOURCES.md。

- 本机工作树 `<HOST-HOME>/.codex/worktrees/tb371fc-a17-batch3/TB371FC-Kernel-Evolution`，分支 `exp/a17-qpr2-batch3`。`POWER` = `D:/capture/TB371FC-20261212-POWER-01`。以下均为最近一次证据，执行前以当前状态复核。
- 最后 Fastboot 验证 TB371FC-UNIT-A / spinel / unlocked=yes / current-slot=a / successful=yes / retry=6。以实时读数为准，禁止 set_active。

|角色|文件与字节数|SHA-256|
|---|---|---|
|当前 boot_a，Venus01|POWER/m4-venus/boot-venus01.img · 40,935,424|a064b7f77b74c4be709573f227b17849f8c16ff8fa2eb2f9462c6aede5baf240|
|上一个 boot_a，ION01|POWER/m3-memory/boot-ion01.img · 40,935,424|f6cedb8b3e2318d9cdccf7fbbb1528a0c65948eccef68a1e3fc0efafe5fc2493|
|历史 boot_a，RTC01|`POWER/m2-baseline-01/services/boot-rtc01.img` · 40,935,424|`1ca442e5c344597450a581e42537362ce02c118695496217cd79b7890cad90f5`|
|历史 boot_a，M2B02|`POWER/m2-baseline-01/boot-m2b02.img` · 40,935,424|`e438ab5dc15cfca0673972ca1eab6937b01b5b6629df6c6dddd981d317bc2fc8`|
|历史 boot_a，静态 PM8150B|`POWER/m1-pmic-01/boot-static01.img` · 64,135,168|`7211dae63149ade9271575734043c5f294eb93188b48d006f6f3d16d3b6d7191`|
|历史 boot_a，原生 Perfetto|`POWER/m1-btf-01/boot-perfetto122.img` · 64,135,168|`37f146cb316808ccfc0203c012e9436870b27e96d67a4fd298001152593d047e`|
|历史 boot_a，原生 BTF|`POWER/m1-btf-01/boot-native122.img` · 64,122,880|`a8d4f0328b0c3e3361035fefc44d6d9b81de6ad95ab7de281d7ffd5eec96a66e`|
|历史 boot_a，UFS 修复|`POWER/boot-control/boot-a17-early-ufs.img` · 61,390,848|`affce3b2d7063894cc3ff308b6ca6ca4ba95f91689781ef57e2de179245cede9`|
|历史 boot_a，GPT 修复|`POWER/boot-control/boot-a17-qti-gpt2.img` · 61,390,848|`a15f2c60a028e6b71e50e2fb79b20bdd7202a8e99d0013d0ec30d10e49e3fe17`|
|历史 vendor_a，Boot Control|`POWER/boot-control/vendor-bootctl.img` · 555,274,240|`735cfc248d6a6b80068319d32c23c94845825324cbdad0777e7aa03a18c9917c`|
|历史 vendor_a，USB01，温控回退包|`POWER/m1-svc-audit/vendor-usb01.img` · 556,662,784|`4cb83a37125a94c56c31a08ca86378552d1b35e3e9262b6fd4684a76dcbfa573`|
|当前 vendor_a，C208|POWER/m4-venus/vendor-c208.img · 564,076,544|2b031db477c4e237a86e7bcb49205fbae23bcf1e48ab588729c41011a0ee9d80|
|前一版 vendor_a，C207|POWER/m4-venus/vendor-c207.img · 563,920,896|9551d4a7b6252e73447d78ace9a3cd759dcd2a661cc6ecae674ba224de8fbb45|
|历史 vendor_a，C206|POWER/m4-venus/vendor-c206.img · 563,068,928|610aca952ab127d3611e890abe76e46ecbbccabb123e29cdc069258021f429a1|
|历史 vendor_a，C205|POWER/m4-venus/vendor-c205.img · 563,146,752|53645e3d02cf64ff04dd301c52e717d2974396503ea163757b4b1e35ad25533a|
|历史 vendor_a，C204|POWER/m4-venus/vendor-c204.img · 563,146,752|0008901f70868f9cafa9a4c107471c67eb7e06575fd2e4ca82a8572944db679f|
|历史 vendor_a，C203|POWER/m4-venus/vendor-c203.img · 563,146,752|1d40603f9e7342b464d9a19010994e6b05f46dd657e18728a8765dd3560c48db|
|历史 vendor_a，C202|POWER/m4-venus/vendor-c202.img · 563,146,752|470607823b75a2c9c7eb5414ea66de91df0e4dc63fd3e7253f94e19ccf5bb53a|
|历史 vendor_a，SVC03|`POWER/m2-baseline-01/services/vendor-svc03.img` · 555,429,888|`86f1ade28bd4784348a87ee731b2a9ddb9a63527c396226954e7400c8bc78944`|
|上一个 vendor_a，SVC02|`POWER/m2-baseline-01/services/vendor-svc02.img` · 555,421,696|`81b0b4b2e405600ec1ca423bfe0c868a8800fd9a3168d332dfb71d0ea0db68f9`|
|历史 vendor_a，SVC01|`POWER/m2-baseline-01/services/vendor-svc01.img` · 556,978,176|`4fc63097190c886b99aa5bac27b5099c81ba9bfe5fe5bfd6bfdf6a1663018b5f`|
|历史 vendor_a，M2V01|`POWER/m2-baseline-01/vendor-m2v01.img` · 556,978,176|`5b88776fee1ac6342afa254ca958f68a3e1fb4aad21fba25acd292777bec225d`|
|历史 vendor_a，Thermal01|`POWER/m1-svc-audit/vendor-thermal01.img` · 558,559,232|`95fe73ba0b760c0c28838802835d71960699fd67dc3c49e2e083d021c3e28ab7`|

- `99a0faf1e` 已验原生 AIDL Boot Control，沿用高通 GPT 后端。两次 Bootloader 重启后 A 槽自动标成功、重试余量不降。`8bb688ef7` 已验 UFS 早期挂载 80,177 → 3 ms，主机监测至 ADB 约 26 秒，内核 uptime 29.97 秒时已开机解锁。真正断电冷启另验。证据见 `POWER/boot-control/M1-EARLY-UFS-20261213.md` 和仓库 `aosp17/device/lenovo/tb371fc/bootctrl/README.md`。
- `f961a03d7` 已固化 MM8013、PM8150B 和 8 个 TCPM 标签。`3812f2b01`、`75f6aaafd` 截图与 WebView、`e3d85aa68` 汽水音乐、`6b16e1f46` 四角旋转、`386e430b6` WCD938x 录音与双工已通过。按影响范围回归，禁止重刷旧候选。最近 41 路传感器、BT ON、Wi-Fi IPv4 在位，相机枚举 0。

## 2. 每轮只查当前变更

1. 读适用的 AGENTS.md、`git status -sb`、近期提交和未提交 diff。保留他人工作及旧产物。主力独占设备和编译队列。Windows 用 fastsh MCP，离线委派仅按本机规则经 deepseek_harness 隔离，禁止并行两个 ninja。
2. **不做开局全量审计。** M1 只核当前供电安全、USB、Thermal、重启服务及直接依赖。每次只记一行“本轮卡点 → 新证据 → 下一动作”，无需先交表。后续阶段遇到哪个模块再看对应资料。有可信结论且输入未变就复用。更换基底时仅重验受影响链路和启动安全项。
3. 协作者镜像 `D:/TB371FC-Kernel-Evolution`，远端 https://github.com/Qinyibo/TB371FC-Kernel-Evolution 。按 AGENTS 每日首次 `git fetch --all --prune`，核 issue 1、`origin/exp/native-display-6.18` 和当前相关分支。当天续跑复用结果，需查变动时用 `git ls-remote --heads --tags origin`，有差异再精确抓取。无网可用已锁定对象并标注。
4. 首选 `codex/third-party-os-base@401970773`，冻结标签 `tb371fc-ack61865-base-v1.0.0` 指向 `8d1048f93`。按需查 `hardware/tb371fc/series.json`、对应 patches、`docs/validation/2026-12-12-los-v2.md`、known-issues、features 与 LOS v2/v3 原始证据。来源追溯用 `collab/ack618-usb-bugfix@979d8de22`、`collab/integrate-618-batch3@b8ad652cc`、batch2 `bff9ec2d6`、`collab/aosp17-qpr2-offline-prep@c084dc7f0` 和 `release/6.18-preview-v1@a75795364`。注意 `d216aa2d` 的黑屏循环。`codex/coloros17-port@8e4a83326` 只借审计方法，`experiment/kgsl-618-vendor-test@d1c327b3b` 只查配置、固件与策略缺口。分支最新提交可能记录失败。对比实际树、补丁语义、最终入包和本机证据，不能把对方通过当成本机通过。
5. Ubuntu-24.04 下核实 `/mnt/aosp17/aosp17-qpr2-work` 和 `/var/tmp/tb371fc-sync-1207-build`。参考 ACK `c22205f6c5bc5c483d45ffd8d39340a505976a2a`、Clang r596125。单目标用真实构建图和 `ninja -j4`。重跑 `m` 前核对 lunch、TARGET_RELEASE 与 release 配置。禁止退回 A16、R108、TF、NCM 或 kexec。只移植缺失的干净板级源码、DTS、驱动和配置。禁止整包照搬、改上游 framework、引入 ColorOS 兼容桥或换回 KGSL。

## 3. 所有写入共用的硬门禁

- 仅限上述同机、已解锁、A 槽。每轮一个可验证改动，只写 `boot_a` 或 `vendor_a` 之一。禁止 Android 启动后执行 `blockdev --setrw`。严禁擦除、格式化或改写 `/data`、`/metadata`，禁止 `formattable`。不动 B 槽、bootloader、recovery、system、dtbo、misc、整盘 super 和安全存储，不手写 GPT、不手标成功、不再执行 `set_active`。
- 每次刷前先报设备、槽位、解锁、MM8013 现读电量与电压、基底/新包/回退完整 SHA-256、精确大小、变更和删除项、标签、依赖、vermagic、回退命令。常规 ≥10% 且 ≥3650 mV，仅低电应急恢复 ≥5% 且 ≥3550 mV。任一不符停止写入。脚本纯 ASCII，`0 unlabeled`，变更文件标签正确，新依赖全部解析，未动模块须证明未变。
- `boot_a` 仅走 Bootloader Fastboot，确认 `is-userspace=no`。`vendor_a` 仅走同机 TWRP，确认 mapper 名称、未挂载、镜像 ≤580,661,248 B。核旧包后 `adb push` 到临时区、核暂存哈希、`dd` 同步，按精确字节数回读 SHA-256。90 秒主机观测点超时先查 USB、ADB、pstore 和进度，禁止自动重刷。
- 回滚优先上一组已验配套包。只读黄金目录 `D:/WSL/A17-RC11/A17-GOLD-BASELINE/`，boot SHA-256 `f99c4cdeb5c897f30a78e9ff73f052070f91d14a7e1b17efad24babeca0a9cdc`。保留已验派生链，禁止把历史基底当当前包。禁用仅放行 sde 的 `5cffe686024cfad3eb21893c1bb2b3dbbe27b23167aa914102b332a70503ce77`。永久禁用 `d2d387ce…`、`bf511217…` 及派生包，A16 的 `RC6-GOLD-ROLLBACK` 不得用于 A17。所有 GOLD 禁止覆盖。当前组合与配套回退命令只看第 1 节。M2B02 只与 M2V01 验过，严禁与新 vendor 混刷。禁止自动回滚或跨级套脚本。
- 禁止 `|| true`、`2>/dev/null`、轮询 sleep、`on boot stop`、开机 chcon、二进制改字节、假 HAL、伪造节点、fallback、全局替换共享库。保留真实错误、资源释放、读回和危险状态拒绝。禁止新增叠挂、`tb371fc-autoconfig.sh`、`android-guard`、`pack-ack618-ufs-cloud.sh`。不允许读错填零或隐去错误，禁止引回 `perf-hal-2-2`。新增闭源依赖先隔离，不自行扩大授权。闭源限已核准的必要固件、GPT 后端、传感器、Goodix 和相机依赖，逐件记录来源、许可与提取方式。

## 4. M1 当下任务

**USB 和 Thermal 只走原生 AIDL。禁止补旧 HIDL .so、双栈并存或另起占位服务。** 一次接入一个服务，验收后提交再做下一个。两项都要从源码和最终镜像清除被替代的二进制、rc、VINTF、启动入口和过期标签，核实没有旧进程、重复实例或循环拉起。

1. **USB AIDL V4，仅回归。** `0a6d118ff` 已移除 `vendor.usb-hal-1-2` 的二进制与 rc，3213 项、0 unlabeled。真机 `IUsb/default`、`hal_usb_default`、port0 sink/UFP、`a600000.usb` configured、反向插头与 ADB 恢复已见，详见 `POWER/m1-svc-audit/USB01.md`。留待同一 boot_id 下物理断连通知、另一方向和再次枚举，核 `vendor_sysfs_usb_c` 访问策略。保持 ADB、MTP、UDC。不得用重启冒充热插拔。
2. **Thermal AIDL V3，保留已验实现。** `b08644024132eac5ccbb1261c18d5e67e695a2ed` 已替换旧 QTI Thermal 2.0 二进制及 rc。真机 HAL Ready 为 true，26 温区、26 组阈值、5 个降频设备，稳定顺序、类型过滤和两类回调注册与注销通过。3214 项、0 unlabeled，回读一致。核 `POWER/m1-svc-audit/THERMAL01.md` 和板级 `thermal/` 源码。真实过温通知、调频动作、单点离线、enforcing、断电冷启待验。禁止缺读填零、电池冒充 SKIN、改阈值或停用内核热保护。独立核查 `vendor.limits-hal` 和热管理守护进程的真实消费者，必要功能先迁移再移除残留。仅改相关路径时复验 `IThermal/default`、实测读数和 AVC。
3. **04-power。** 每次动硬件前先排供电风险。复核 `ab7d17e68` 的有效 VBUS 与停泵回读，SMB1396 的电流方向、`pm8150b-usb` 与 `pm8150b-usb-observed` 属性差异。MM8013 本机净充为负。无有效测量不得开泵，禁止强抬电压电流。临时 PPS 开关重启会失效。分别实测电脑 USB、USB-A、C-C PD、PPS，不能用协商目标或图标代替功率。核 PM8150B `0x1550=0x07`、8 个 genfs 标签、重载和插拔、Health AVC、亮灭屏净充及电量计/系统/状态栏同步。无外设就列待验。核 0015、0008、RTC 与 PORTING/64、75、86。09-audio 的 TFA98xx MTP 三处防写分支已与实机模块反汇编对照，见 `mtp-objdump.log`。仅模块变更时复核，禁写 MTP。
4. **服务治理。** Thermal01 同一启动窗口 23 个 restarting，13 项有链接器错误。对照 `POWER/music02/services1/services.tsv` 与第 1 节实测。按当前 boot_id 实测，区分缺库、符号、namespace、权限、硬件和双入口。跟进 `vndservicemanager`、`qseecomd`、指纹，逐项核 boot 与 vendor。留存位数、原始报错、消费者以及 M1/M2/M4 归属。禁止批量停服务。无用项转 M2。

## 5. M2 拆叠挂与批量锁盘

1. **先 vendor_a。** 先完成下条四个文件的差异核查与迁移，一次生成同一候选。 复核 `d35e08df4` 的 25 项（3,646,119 B）及 165 项闭源哈希锁，仅迁实际缺失内容，补背光 ueventd。按第 1 节处理 cpustatsd。源头清理 per_mgr、per_proxy、wifidisplayhalservice、perf-hal-2-2、qteeconnector-hal-1-0、wfdvndservice、hwdiag，查旧 oem_2901、vulkan.adreno.so 和双入口。保留在用 btlinux。先验新 vendor 与旧 boot 配套。
2. **迁出有效配置。** 对照生效层和物理 vendor 的 `init.target.rc`、`init.tb371fc.adsp.rc`、硬链接 `fstab.qcom` 与 `fstab.tb371fc`。保留 `soc@0/1d84000.ufshc`、固件 `/dev/block/by-name/` 和 `wait,slotselect`。ADSP 读注册表前只挂一次只读 persist。消除 `init.tb371fc.memfd.rc` 晚建链接和重复挂 modem 的 EBUSY，保留 memfd。核 `boot-media/start.sh`、FRP、/firmware 和 USB 控制器名。
3. **再 boot_a。** 以实际上下文处理 ramdisk `/init` 原 157–169 行。先把第 157 行必要职责迁至原生实现，再删 guard 及入口。删除二次挂载、`/bin/vendor-overlay.erofs`、`tb371fc-vendor-loop` 和 `/postinstall` 依赖。
4. **旧 android-guard 批量强制只读循环必须清零。** 迁移前留存 97 个节点中 92 个 `ro=1` 的来源。核源码、产物、init 路径和启动日志，确认不再遍历整盘执行 `BLKROSET(1)` 或 `blockdev --setro`，也没有换名重建。回归原生 fstab 只读挂载、内核保护、设备权限及 SELinux。禁止批量 `--setrw`，禁止把所有节点 `ro=0` 当验收。逐项解释仍只读的必要节点。记录当前 permissive 的限制，M5 在 enforcing 下复验。
5. **真机回归。** PID 1 mountinfo 无叠挂，`sda2/persist`、`sde4/firmware_mnt`、`sde9/dsp`、`sde5/bt_firmware` 各只读挂载一次。四次 20 秒等待不得回归。核 AIDL 高通 GPT 自动写回、主备 CRC、成功位与重试计数、持久数据、用户解锁、FRP、41 路传感器和 M1 功能，无 5 秒崩溃循环。区分写入、ADB、内核 uptime、boot_completed、桌面可操作和断电冷启。

## 6. M3 性能与板级配置

进入本阶段才按需核 `bcdfff68f`、`62a069af8`、batch3-clean 与对应补丁组。对实际改动核正反向 apply、最终 .config、DTB、模块顺序、固件、标签与消费者，`-Werror` 编译。不要用模块数量代替验收。

- **01-memory、12-board。** 分清 memfd/ashmem 与 8 GB 可用 RAM，验 Zygote、共享内存、匿名映射及跨进程读写。解释保留区、no-map、CMA、高地址差异，禁止删保留区追数字。核 TLMM 十进制 `<28 4>`、`fdtget -tx` 为 `1c 4`、PDC wakeup-parent、NET_KEY、XFRM、xt_*、cgroup v2。
- **02-display、03-input。** 核 `e9f62685` DPU 带宽、`5bba0ba3` KTZ8866、天马 NT36532 双 DSI、DRM/MSM + Mesa FD650、线性布局和 modifier，保留 A17 Rust Lights。实测 60/120/144 Hz、两半屏、截图入相册、全程背光与睡醒。核 `8cca04cc` NT36523 就绪时序及 `50 7b 01 00` ACK，测多点、四角、旋转、唤醒，禁止靠重载。
- **性能。** 核 UCLAMP_TASK、LRU_GEN、LRU_GEN_ENABLED、PM_WAKELOCKS、ZRAM LZ4/ZSTD、THP MADVISE、pahole/BTF、按需 BPF_LSM，评估 NUMA、NR_CPUS=512 和无关 SoC 裁剪。按目标组测试 `memory.high=5.5 GiB`、`memory.swap.high=3 GiB`、zRAM 50%、LMKD PSI，记录回收、后台重载、帧时间、功耗和温升，实测决定保留。完成平板 RRO、Desktop Windowing、真实 libperfmgr 或 A17 ADPF 对接 Power AIDL V7，删除 power.example。验 powerhint.json、rc、VINTF、策略、节点和 144 Hz 触控提频。未链接须明示。
- **05-usb、11-bluetooth。** 在 M3 补齐 DWC3 0013、PS5169 0016 与 `ba9d898c`、snd-usb-audio、AF_BLUETOOTH 与命名空间，回归 ADB、Wi-Fi 与蓝牙。核 QSEECom ION heap 27/19 保护。实物联测见 M4。

## 7. M4 硬件逐项验收

- **传感器与休眠。** `3164acb`，核 SLPI、FastRPC、persist、霍尔，去 tb371fc-sensors-coldboot.sh。分别测服务可见和首事件，9 ms 仅为参考。核 RTC、中断、genpd、s2idle 真正入睡次数、耗电及 41 路恢复。
- **07-venus。** 开源 Codec2 V4L2，核 `be01f48` 和 `6261c8fed`、`82754c2f8`、`26f59a6ef`、`49f17ef01`、`aeabdd8e6` 及 0012/0017/0018/0020/0021、c2-v4l2 `1b5ce456`、固件切片、crop、CSD、DMA-BUF 重绑定、IOVA 生命周期和缓存同步。禁止 32 位 OMX 或 QTI C2。MediaCodec 确认硬件组件，AVC/HEVC × 1080p/2160p × 全 I/IP 共 8 组，每组 36 帧，逐帧对比 I420。另验 HEVC 4K Surface 240 帧、EOS、seek、重开。
- **10-biometrics-stylus、08-camera。** 核 Goodix、`b8ad652c` QSEECom ION heap 27/19 保护、9 个 TA、RPMB 与 SG 依赖。解决服务退出后由机主录入，验解锁及重启，不改凭据或安全存储。测 CTN730、笔压、掌拒、POGO 键盘 I²C HID、热插拔及唤醒。核 `f0db6419d`、S5K4H7、HI1339、GT9772 静态 DTS、PM8150L 闪光灯，验双摄预览、对焦、抗频闪、拍照落盘、录像回放。
- **05-usb、06-storage。** 沿用 M3 已验输入。测正反插、实际协商速率、亮灭屏大文件双向哈希、ADB 恢复、OTG、DP 热插拔和音频。Fastboot 与 Android 分开计速。验六个 UFS LUN、128 GB 容量、持久性、microSD 独立插拔读写。禁止依赖 TF、网络搬运或两阶段跳转启动。
- **09-audio、11-bluetooth 与 Wi-Fi。** 核 `92b19638e` 的 10 份 XML、qs_audio_hw、四颗 TFA9894、WCD938x 及 `tfa98xx-mtp-guard.py`。禁止写 MTP 或重校准。功放索引与 TDM 声道分开核。验汽水音乐写帧递增、PCM RUNNING、四功放解除静音、无 8192/8640 帧 XRUN，暂停重播、四角旋转、通话路由、900/1400 Hz 双工、麦克风、snd-usb-audio 及 USB-C。核 AF_BLUETOOTH 网络命名空间、btlinux 配对、A2DP/sysbta、重连与共存。保留 ath11k_pci + A17 AIDL + libwifi-hal-emu，禁 qcacld 和 libcld80211。验扫描、关联、DHCP、DNS、HTTPS、实际 App、吞吐、睡醒重连。

## 8. M5 稳定性与 M6 交付

- **M5。** 先审 `device/lenovo/tb371fc/tools/verify_tb371fc.sh` 的写入范围。真机同窗口新增 tombstone 和 crash 均为 0，20 轮休眠唤醒、20 轮旋转、10 轮 Wi-Fi 开关。采 144 Hz 帧时间、GPU、CPU、UFS、内存、温控和待机耗电。按域最小化策略，过 checkpolicy、secilc、neverallow，切 enforcing 冷启后复跑全套。禁止批量 audit2allow、永久 permissive。
- **M6。** 清净过渡实现，锁工具链、输入、补丁顺序、时间戳和签名。干净树冷编 kernel、boot、systemimage、vendor，与已验镜像逐件比对 SHA-256，差异追到生成输入。整理 `kernel`、`device_lenovo_tb371fc`、`proprietary_vendor_lenovo_tb371fc` 三仓和 README，提供合规提取脚本与校验清单。机主另行确认后才能 push 与发 PR。

## 9. 速度与交接

优先一轮实机拿到能决定下一步的证据。主机脚本按事件限时采集，不盯屏刷日志。没有新证据不重跑。门禁失败停写，同一故障连续两轮未解或架构分歧立即停该路径，交原始关键行、git diff、最小复现、已知和未知、二选一建议。若已获授权且有符合原生目标的独立路径，自行推进，禁止重复同一失败。需机主操作或外设时标待验，继续独立任务，无独立任务则停，不空等。

每通过一项实机验收立即本地原子 commit。只收源码、脚本、配置、必要脱敏证据，禁 out/、镜像、凭据、私人日志和失败尝试。按本机规则仅排队小型脱敏交接，不复制大树。用 `[[TB371FC-M{阶段}-REPORT]]` 简报变更与删项、离线/已出镜像/真机分级、关键值、镜像路径和哈希、设备终态、完整提交与下一动作。**只更新第 1 节或其指向的唯一交接记录，旧快照归档，不在正文追加第二套“当前状态”。**
