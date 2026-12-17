# ROM 交接记录（TB371FC / PNO01）

**接手目标**  
接手先只读对齐在机状态，保留原始现场，按机主最新授权执行。首先处理 #47 横屏通知栏左右无法下拉（SystemUI Final→Initial 新转发、缺 displayId，需真人配合），再核对 #04 QMP PHY 超时重复关钟、#03 反插回连 ep0out 失败（标准 reset 只曾用一次做诊断，不是下一班必须重置，更不能脚本重置。先抓新现场）、#02 坞内双 Hub 共存缺失、#05 拔坞曾重启。Wi‑Fi 只记录与复核，不写脚本补开关，不宣称修复。重点核实 AOSP 原生发布配置与新装默认值，留意电量。

### 接手入口

- 主工作树 `<HOST-HOME>/.codex/worktrees/tb371fc-a17-batch3/TB371FC-Kernel-Evolution`，分支 `exp/a17-qpr2-batch3`，本地 HEAD `a479a7c7457655c5fb4fe9900ea65b5286227892`，没有 push。先查 `git status -sb` 和最新提交。保留 device.mk 的充电图片改动和 sepolicy/vendor 下 file_contexts、hal_tb371fc.te 原有未提交改动。不要覆盖其他开发者的文件。
- Ubuntu-24.04。A17 树 `/mnt/aosp17/aosp17-qpr2-work`，本班工作根 `/mnt/aosp17/tb371fc-p0-clock-1215/night-1216-0237`，Wi-Fi 实验在 `pno/pno02`，内核参考在相邻的 `../align01/clean/src`。注意旧树与实装的版本差异。
- 下文用 E 表示 `D:/capture/TB371FC-20261215-P0/`，N 表示 `E/Night-1216-0237/Recheck/`，D 表示 `E/USB3/DockWR02/`。工具目录 `D:/TB371FC/platform-tools/`。先核真机，不把旧 PID、IRQ 号或无线地址当常量。
- [原问题索引及44项证据](D:/capture/TB371FC-20261216-Gemini-Review/TB371FC-Gemini-Review-44.md) · [早班前离线检查](D:/capture/TB371FC-20261215-P0/Night-1216-0237/CHECKS.md) · [长期约束](D:/capture/TB371FC-20261215-P0/TB371FC-A17-LONG-RUN-V3.7.1-LIVE-20261215-Link02.md)。旧资料第 08、47 项和先前失败任务状态以本交接及 N 目录结果为准。

### 已核对的镜像

| 用途 | 文件 | 字节 | SHA-256 |
|---|---|---:|---|
| 在机 boot_a | [DP](D:/capture/TB371FC-20261215-P0/USB3/DockWR02/boot-dp.img) | 31657984 | `ab22a4b20df7cc7a462092ad1e68d57143e01b9769ddebd7467ba0dd8988ef5a` |
| 在机 vendor_a | [PNO01](D:/capture/TB371FC-20261215-P0/Night-1216-0237/Recheck/PNO/vendor-pno01.img) | 110534656 | `a3e011a718688dafda9c812d358dd755025c1e47d4e49ed14d1d16550572874c` |
| 上一版 vendor_a | [UG03](D:/capture/TB371FC-20261215-P0/USB3/DockWR02/vendor-ug03.img) | 110526464 | `d8b821a89d207043d572ce6943aaade25011010ef492033bfd29394e07878b0f` |
| 离线 DWC3 候选，未刷 | [EP01](D:/capture/TB371FC-20261215-P0/Night-1216-0237/03-dwc3/device/boot-ep01.img) | 31657984 | `0ee61e98fd09f07866cb551b26e04507864c1bd812c378c675abb693300524e0` |

当前候选不作为 GOLD。A 槽成功，最后核验重试余量 6。DP + PNO01 已在 TWRP 及 Android 精确回读，两次启动实机 VINTF 均兼容。保留整机原有启动与图形链。实际装机是对 UG03 单文件增量验证，产品源码声明已提交，没有做整机冷编。历史 `D/live.py`、`D/vendor-step.py` 未内置 PNO01，新任务先对照上表，不能直接按旧参数执行。

**Wi-Fi 只读检查**。在已确认同机的 Android shell 核对三项，预期分别为 true、true、mSoftwarePnoEnabled = true。若只刷镜像，第二、三项可能仍是 null、false。

```sh
cmd overlay lookup --user 0 com.android.wifi.resources com.android.wifi.resources:bool/config_wifiSwPnoEnabled
device_config get wifi software_pno_enabled
dumpsys wifi | grep -m1 '^ *mSoftwarePnoEnabled'
```

原生服务入口为 `packages/modules/Wifi/service/java/com/android/server/wifi/` 下的 `scanner/WifiScanningServiceImpl.java`、`DeviceConfigFacade.java` 和 `WifiGlobals.java`。AOSP 实际分支要求资源与 DeviceConfig 同时开启。此次单机实验记录为 `device_config put wifi software_pno_enabled true`，不是固化方案。原值 null。如机主要求撤销实验，仅在记录现场并确认仍属本次测试后用 `device_config delete wifi software_pno_enabled`。回退镜像与撤销配置相互独立。

[原异常](D:/capture/TB371FC-20261215-P0/Night-1216-0237/Recheck/PNO/wifi-screenoff-8602.txt) · [A 对照](D:/capture/TB371FC-20261215-P0/Night-1216-0237/Recheck/PNO/pno01-A-off.txt) · [B1](D:/capture/TB371FC-20261215-P0/Night-1216-0237/Recheck/PNO/pno01-B1-on.txt) · [B2](D:/capture/TB371FC-20261215-P0/Night-1216-0237/Recheck/PNO/pno01-B2-on.txt) · [B3](D:/capture/TB371FC-20261215-P0/Night-1216-0237/Recheck/PNO/pno01-B3-on.txt) · [重启后 B4](D:/capture/TB371FC-20261215-P0/Night-1216-0237/Recheck/PNO/pno01-B4-reboot.txt) · [镜像检查](D:/capture/TB371FC-20261215-P0/Night-1216-0237/Recheck/PNO/gate.log) · [实机 VINTF](D:/capture/TB371FC-20261215-P0/Night-1216-0237/Recheck/PNO/live-vintf.log)。

### 操作边界与交接状态

- 主线始终优先原生 AIDL、板级资源、硬件驱动和实际消费者。先核对本机角色提交 `cb9b77f55`、协作仓库 `D:/TB371FC-Kernel-Evolution` 的 `686190524`、`ba9d898c1`，以及 `D:/TB371FC-work/kernel-tb371fc` 的 4.19.198 定制参考。4.19 仅作设计参照。不要复用旧挂载、保活、兜底、定时重试、固定延迟或关闭功能来掩盖错误。每个假设两次无新证据就先停。
- 机主休息时禁止播放任何声音、音乐、提示音，不做大音量或真人测试。未经专项授权，不碰 system_a、dtbo、B 槽、bootloader、misc、GPT、整盘 super、数据和 GOLD。SMB1396 保持关闭。SELinux 收口及源码复现另案。不要公开无线网络、锁屏、凭据及个人内容。
- 设备操作由有权限的本地主控完成，离线 DeepSeek bridge 只能操作隔离副本。先查有线和已配对 TLS 的同机状态。掉线先留证，不重启覆盖现场。常规单变量、单分区，boot_a 仅 bootloader Fastboot，vendor_a 仅同机 TWRP 精确写入回读。检查序列号、槽位、成功位、解锁、重试余量、供电、旧新及回退 SHA 和大小、模块 ABI、VINTF、零未标记及页对齐。原权限和例外不扩大。回退到 UG03 须经 D 目录的上级两层 `vendor-a.sh` 核对当前 PNO01 与目标 UG03 的精确字节数和哈希。不要执行未审计的写入。
- [DWC3 补丁](D:/capture/TB371FC-20261215-P0/Night-1216-0237/03-dwc3/dwc3.patch) 仅让失败退出，[QMP 补丁](D:/capture/TB371FC-20261215-P0/Night-1216-0237/04-qmp/qmp.patch) 仅修强制重配失败计数。两项没证明首次 PHY 超时消失。DWC3 EP01 离线已验原包空重打、两次打包一致、DTB/ramdisk 不变，未做设备回归。禁止把两份打到同一轮。
- 三个旧网络失败任务已分批再交付。N 下 [Shade 诊断](D:/capture/TB371FC-20261215-P0/Night-1216-0237/Recheck/Shade/NEXT.md)、[USB 时间线](D:/capture/TB371FC-20261215-P0/Night-1216-0237/Recheck/USB/result.log)、[HEVC 声明核对](D:/capture/TB371FC-20261215-P0/Night-1216-0237/Recheck/HEVC/result.log) 各通过 12、7、11 项校验。只证明工具通过。桥接器仍走固定 OpenCode Go，传输超时 300 秒、请求低推理预算，凭任务 ID 查结果。见 [本班回执](D:/capture/TB371FC-20261215-P0/Night-1216-0237/Recheck/Bridge/receipts.json) 和 [耗时表](D:/capture/TB371FC-20261215-P0/Night-1216-0237/Recheck/Bridge/timing.tsv)。网络错误与 OUTPUT_LIMIT 分开处理，严禁新 key 盲重放写任务。

## 一、现场基线（先保持）
- 设备 TB371FC，spinel，SM8250‑AC。平台 ACK 6.18.65 + AOSP17 QPR2。UFS A 槽成功，当前 DP boot 未变。
- Vendor PNO01 基于 UG03，唯一新增为 TB371FCWifi.apk。条目 695→696，0 unlabeled，VINTF COMPATIBLE，121 个模块 Build ID 匹配，Venus 固件 11/11。
- 本地提交 a479a7c74 仅含 RRO 与产品声明。不宣称原厂硬件 PNO。
- 旧长期提示词与 44 项表只作索引，不覆盖本记录。破音与指纹已结案，其余见 44 题。

## 二、Wi‑Fi 熄屏原故障与 PNO01 对照
基准事实  
同机旧 UG03 熄屏 8602.658 s 出现 supplicant disconnected reason=4、locally_generated=1，随后 6 次 PNO‑3，到 10253 s 仍断网，唤醒后自动连回。说明当时熄屏期间未恢复，但未证明最初断因、长期自然失联、拔线深睡及刚刷机时的默认行为。

A/B 都使用 DP 内核和 PNO01，熄屏后受控关开 Wi‑Fi，全程没有手动发起扫描。  
- A 组（未开软件 PNO）  
  DeviceConfig 原值 null，内存值为 false。探针仅见 SCREEN_OFF/PNO_REQUEST/PNO_NOT_AVAILABLE/PNO_FAIL ‑3，共 6 次，约 10.046 s 内放弃，结束状态 down、IPv4 记录 0，A 失败。
- 之后手动设 DeviceConfig，namespace `wifi`，key `software_pno_enabled`，值 `true`，内存 true。只读核对命令 `device_config get wifi software_pno_enabled`。B1–B3 在同条件下各 1 次。重启后同包 flag 保留，做 B4。4 次均未手动扫描，读取 SCREEN_OFF 中真实起点 SW_PNO_START 至 CONNECTED 的差值，B1 1.412 s、B2 1.416 s、B3 1.420 s、B4 1.399 s。结束均 up、IPv4 记录 1。B3、B4 之后各测 DNS 与 HTTPS，DNS 结果 4 条，HTTPS HEAD 200。
- 结论边界  
  本次确认 Android 原生软件 PNO 路径生效。未证明“刚刷机默认即有效”，也不允许用脚本补开关。请下一班核对 AOSP 原生发布配置与新装默认值是否落盘、是否会被覆盖。

## 三、待办（按优先级）
1. **#47 横屏通知栏左右无法下拉**  
   SystemUI 新转发走 Final→Initial。旧 handler 为 null 只能记现象，不能定因。现有 21 组日志中仅 4 组含完整层次，且缺 displayId，需真人配合复现。
2. **#04 QMP PHY 超时重复关钟**  
   目前只有错误传播与 force 计数证据，DWC3 与 QMP 各自离线候选均未刷。
3. **#03 反插回连 ep0out 失败**  
   标准重置只曾用一次做诊断，不是下一班必须重置，更不能脚本重置。先抓新现场。
4. **#02 坞内双 Hub 共存缺失**。
5. **#05 拔坞曾重启**。

约束  
HDMI 正反均真机通过 2560×1440@60Hz，不能退化。推进 #04/#03 前先比对协作者真实记录，4.19 并发场景只复位 USB，不照搬其他平台做法，不凭猜测生搬。

## 四、机主白天 3 项验收要点
1. 先横屏下拉通知栏左右两侧各试。
2. 然后确认真实 Wi‑Fi 断线，在亮屏前从日志验证，醒后才连不算。回连后检查 IPv4 可用，并实际打开网页或做一次 DNS/HTTPS 访问确认通畅。
3. 最后带电坞先断 HDMI 再断坞，勿热拔复位。插拔坞与反插按 #03/#05 观察，异常即停并记录时间点。
