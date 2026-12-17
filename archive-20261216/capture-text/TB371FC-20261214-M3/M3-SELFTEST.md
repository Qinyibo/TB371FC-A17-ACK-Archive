# TB371FC · M3 夜间自检 · 2026-12-14

平板留在 Boot20 + Vendor21。没有写分区、改应用、发声、请求亮屏或开启摄像头。没有用新镜像的离线结果代替实机结果。现场只需看 [ONSITE.md](ONSITE.md)。

## 本次实际观察

| 环节 | 结论 | 原始记录 |
|---|---|---|
| PC USB 供电 | 熄屏空闲 44%，3.870 V，电流 −342 mA，电池 19.6 °C。PM8150B online=1，SMB1396 电荷泵 online=0。双向传输时曾接近零净电流，不能拿电脑 USB 推断墙充功率。 | [现场](night-device.log) |
| 熄屏 USB | Android 已枚举 high-speed，主机至平板 9.80 MiB/s，反向 15.86 MiB/s，双向各 2,208,460,800 字节且同 SHA-256。读取当前 Vendor21 已知长度 21 次，接收端只计算 SHA，不产生设备文件。前后同一次启动、DPMS Off。 | [原始日志](usb-transfer.log) · [方法](usb-silent.py) |
| 网络 | USB 测试期间 WLAN up，系统 VALIDATED，域名解析正常，ping 3/3，HTTP HEAD 200。系统无 curl，使用自带 nc 测 80 端口，没有把它报成 HTTPS、Jelly 或深睡唤醒通过。 | [现场](night-device.log) |
| 挂起恢复 | 这次开机统计成功 0，失败 1。此前挂起在 DWC3 返回 -16，回卷时 spi14.0 的触控固件复位失败。单看 last_failed_dev 会颠倒因果。另有 QCA6390 固件读取 AVC，当前 permissive。触控候选只做过隔离编译，不在包内。 | [时序](night-device.log) · [触控实验](evidence/touch-pm.diff) |
| CPU 与稳定性 | 八核在线，原生 cpustatsd 运行；同一 system_server，内核 oops、硬锁、软锁和 RCU stall 计数均为 0。2 次 WARN 同源于 icc_debugfs_client_init 调用 debugfs_create_str 创建测试节点，不作零告警结论。旧机仍报 fuseMedia 与 dmabufStats 加载错误。 | [现场](night-device.log) |
| 热管理 | 26 路温度可读，5 个散热设备，未观察到限频动作。电池温度独立记录，不作 SKIN 传感器。未做热压测。 | [现场](night-device.log) |
| 显示 | 手势与两份板级 RRO 已启用，最小和峰值均为 144。可用自由窗口能力声明。屏幕熄灭时不验证物理刷新、触控、实际桌面窗口和亮度曲线。 | [现场](night-device.log) |

USB 传输只测当前 ADB。Windows 的 adb shell -T 对 0..255 重复 4096 次的二进制标准输入只收到 26 字节，恰好停在 0x1A。主机发送方向改用 Base64 传输并在设备解码，速度含编解码和 SHA 开销。反向使用 exec-out 原始字节。两次都是连续流，不能外推为 USB3、NCM、Fastboot 或 UFS 写速，也不能归因此前所有 USB 断流。

## 配置与离线门禁

- 18,421 项符号核对。正式候选保持 NUMA 和 NR_CPUS=512，不混平台裁剪。290 条规则覆盖 223 项保留、19 项新增、48 项人工评估，阻断项为零。1 项正例和 12 项反例通过。核对 [规则](evidence/check.tsv)、[反例](evidence/regression.log)、[配置差异](evidence/board-vs-c208.diff)。
- 两个不同路径构建目录的 Image.gz、配置、Module.symvers、114 个交付模块及 boot v2 相同。100 个首阶段、14 个 Vendor 模块，同批 6,523 项导入 CRC 无误。使用统一 clang 与 pahole 1.22，pahole 对 DW_TAG_label 仍有提示。此为跨目录复核，未声称三仓从零冷编复现。见 [内核](evidence/kernel.log)、[模块](evidence/module-comparison.tsv)。
- 旧模块与新内核存在 2,780 项不匹配，114 个旧模块全不匹配。绝对不要把这份内核和现机 Vendor21 混用。新旧两组的 DTB 相同。
- Kconfig 独立对照没有进候选。关 NUMA 且 NR_CPUS=8 联动 [18 项](evidence/topology.diff)，裁 48 个其他平台联动 [2,054 项](evidence/platforms.diff)，开 BPF_LSM 仅 [1 项](evidence/lsm.diff)。只做配置展开与规则对照，没有给这些变体复用模块作兼容结论。
- 新配置含 PM_WAKELOCKS、UCLAMP_TASK/GROUP、MGLRU、LZ4/ZSTD、THP madvise、KPROBE_EVENTS、FUSE_BPF、UHID、exFAT。现机仍是旧内核，SwapTotal 为 0，apps 的 memory.high 和 memory.swap.high 均为 max。平台 init 脚本及 mmd 的 50% 配置需后续 system 构建，未改 system。当前 LMKD 运行，可读 PSI，尚未验证压力下行为。
- 内存按实测 MemTotal 7,637,860 KiB，协作者 LOS 7,701,464 KiB，相差 63,604 KiB。保留区未调整，目前没有对侧完整内存图证明差值归属。
- 默认 config_enableAutoPowerModes=false，DeviceIdle 轻度和深度均关闭。A17 默认资源注释要求考虑应用推送机制，当前未确认等效推送能力，暂未打开。Android Doze 与内核 s2idle 分开验收。
- USB 控制器绑定单 USB2 PHY、固定 peripheral，Type-C 为 sink/device。另做了 [静态拓扑实验](usb-topology-check.dtsi)，[5 对端点双向核验](evidence/usb-check.log)，变更限定 25 个节点，保留 PDO 与设备角色。反编译再编译存在原有 dtc 警告，未交付实验 DTB。DP 候选仍需增加 4 个模块，网卡 6 个，UVC 3 个。[依赖及 CRC](evidence/usb-modules.log) 仅证明能找到相应构建输出，未承诺 OTG 或外接显示。
- 最大音量破音只做离线分析。[只调整媒体外放曲线的方案](evidence/offline-speaker-headroom.patch) 顶端预留 6 dB，尚未落盘到设备，未证实根因。没有动功放 MTP。

## A17 Vendor25

Kati 文件表 591 项，新增的属性只有 use_fixed_timestamp=true。一次重建构建图后增量 144 步。Vendor25 两次独立打包的 sparse 和 raw 各自 cmp 一致。630 个条目均有标签，checkvintf 返回 COMPATIBLE，14 个 .ko 与清单一致。Vendor 根内 167 个应用处理器 ELF 里 150 个满足 16 KiB 对齐，17 个沿用已批准的原厂传感器库。音频 APEX 65 个，Gatekeeper APEX 15 个均为 16 KiB 对齐。相对 M3 Vendor23，文件内容、权限、属主和标签的变化仅 overlay/TB371FCFramework.apk。保留导航、144 Hz 峰值和设置开关，增加功耗估计模型。按 MM8013 设计容量取 10,000 mAh，新模型对照原厂表匹配 17 + 18 + 20 个实机频点，排除 3,187,200 kHz。没有改动充电限值。实际计量准确度待上机。

[打包校验](evidence/vendor-verify-25.log) · [资源与策略](evidence/vendor-post-25.log) · [同输入两次镜像](evidence/same-image-check.log) · [实机末次回读](final-device.log)

**声明核查仍有两个问题**。现机声明 android.software.virtualization_framework，但 dmesg 显示 HYP mode not available，也没看到 /dev/kvm。A17 base_system.mk 引入 com.android.virt，先核对产品层开关及真实后端。设备树产品使用现有 FBE 的软件 KeyMint，AOSP 该模块 required 引入 android.hardware.hardware_keystore_V4.xml。不能凭 feature=400 判定已有硬件密钥保护。这两项留 M4 核实，未变更加密实现、删除能力声明或触碰数据。

## 制品索引

以下为 Ubuntu-24.04 内路径。不要把候选按版本号先后直接刷入。两个回退文件已通过平板按精确长度回读复核。

| 组合 | 字节 | SHA-256 | 文件 |
|---|---:|---|---|
| 现机 Boot20 |31338496|565217dcfd7585098814e79d49db6c3afa0b2728a502f0547663f12a872b5f59|/mnt/d/capture/TB371FC-20261212-POWER-01/unified-1213/board-1213/boot-source/native-ssc-11/boot-afe20.img|
| 现机 Vendor21 |105164800|7bee1e31878baf7cc16d9cfa40b0a8cc7e0e6711b50485fba96e1fb91e6829a3|/mnt/d/capture/TB371FC-20261212-POWER-01/unified-1213/board-1213/boot-source/native-ssc-11/vendor-a17-21.raw|
| 旧 ABI，仅 WLAN 标签和策略差异 |105164800|a4ca08bc42d508c15d14af46d956a9e0ad309729c8d492b6ccf68c3b51b8c916|/mnt/aosp17/tb371fc-wlan24.1VsfpCnZ/vendor.raw|
| 新 ABI，Boot |31592448|c21504541e882fceb34b446357e0524d59d71a3fac5710c8c5badf3d19115ebb|/mnt/aosp17/tb371fc-m3-23.P5Q9BtRP/release/boot/boot.img|
| 新 ABI，Vendor23 |105209856|9338e6f6d033891150550c56db0fc4f50dfb773543189d095b3695fca10389dd|/mnt/aosp17/tb371fc-native23.k7rzv1Ee/vendor.raw|
| 新 ABI，Vendor25 加功耗表 |105193472|daba69dbf111297ccb9d389da1ae6efed9dfe29fa012e99ed60e6ea55b8579e7|/mnt/aosp17/tb371fc-native25.ScCbLdec/vendor.raw|

下一轮先验证旧 ABI 的 WLAN 策略，再核对新内核和新模块的配对迁移门禁，暂不把功耗表、USB 拓扑或触控实验夹入首次 ABI 对照。每次写入前重新检查现场状态、回退锚点和差异。本轮工作树保留变更，基线提交 79e6a3990。没有提交未验候选，没有推送。
