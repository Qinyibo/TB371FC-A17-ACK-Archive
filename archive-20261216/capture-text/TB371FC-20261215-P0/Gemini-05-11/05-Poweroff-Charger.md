# 05 · 正常关机后仍亮背光，左上角闪烁光标

请作为独立工程师交叉核查，仅使用本文件中的现场材料与可查证的公开上游资料。机型是联想小新 Pad Pro 12.7 2023，TB371FC / spinel，骁龙 870（SM8250-AC），AOSP 17 QPR2，ACK 6.18.65，机内 UFS 直启。截至 2026-12-15，在机组合 WR01 boot + UG01 vendor。WR01 相对 SS03 的启动包只变更 ath11k.ko。文中早期测量只代表各自版本。文件可独立阅读，你没有本机、固件或私有仓库访问权。

目标是原生、稳定、可复现、方便社区移植。只做分析，禁止操作设备、改分区或索取凭据。不要引入常驻看门脚本、固定延时、隐性回退、吞错、全局替换库、虚假能力声明、降低安全或热保护。不要建议重新开发已验通的部分。

## 要裁定的分歧

发出 Android 正常关机指令后，设备到底停在原内核关机末段、已复位并进入关机充电模式，还是曾经下电又被外部供电唤醒？请先设计能区分三个阶段的证据。不能用 USB 消失、黑屏、光标或启动所用秒数代替启动身份。

## 已有现场

- 机主曾拔线长按电源键，系统没有弹出关机菜单。另一次由 Android 发出正常关机，ADB 随后断开，背光仍亮。拔 USB 后左上角有闪烁光标；重新接线，光标还在。拔线后短按和长按电源键仍停在光标，最终机主手动强制进入 Fastboot。
- 这是历史现象。缺当轮最后一段内核日志、下次 boot ID、boot mode、PMIC 复位原因及 VBUS 曲线。未在 WR01 上重做。菜单缺失与关机后停住先分案。普通 Android 启动和 reboot 成功，无法据此验收真正断电冷启。
- 机器使用主线 DRM/MSM、天马双 DSI、KTZ8866，用户空间 Rust Lights。正常桌面亮度已能跟随控制。关机充电可能不进入同一用户空间。

**AOSP system/core/init/init.cpp**

```cpp
  695      auto bootmode = GetProperty("ro.bootmode", GetProperty("ro.boot.mode", ""));
  696      if (bootmode == "charger") {
  697          return BootMode::CHARGER_MODE;
  698      } else if (IsRecoveryMode() && GetIntProperty("ro.boot.force_normal_boot", 0) == 0) {
  699          return BootMode::RECOVERY_MODE;
 1295      // Don't mount filesystems or start core system services in charger mode.
 1296      if (bootmode == BootMode::CHARGER_MODE) {
 1297          am.QueueEventTrigger("charger");
 1298      } else {
 1299          am.QueueEventTrigger("late-init");
```

**system/core/rootdir/init.rc**

```text
 1209  on charger
 1210      class_start charger
```

```text
service vendor.charger /vendor/bin/hw/android.hardware.health-service.tb371fc --charger
    class charger
    seclabel u:r:charger_vendor:s0
    user system
    group system wakelock input
    capabilities SYS_BOOT
    file /dev/kmsg w
    file /sys/fs/pstore/console-ramoops-0 r
    file /sys/fs/pstore/console-ramoops r
    file /proc/last_kmsg r
```

**板级 health/main.cpp**

```cpp
   50      auto config = std::make_unique<healthd_config>();
   51      ::android::hardware::health::InitHealthdConfig(config.get());
   52      // MM8013 exports remaining capacity in uAh, the unit used by IHealth.
   53      config->batteryChargeCounterPath = android::String8("/sys/class/power_supply/mm8013/charge_now");
   54      auto health = ndk::SharedRefBase::make<Tb371fcHealth>("default", std::move(config));
   55
   56      if (argc == 2 && std::string_view(argv[1]) == "--charger") {
   57          return ChargerModeMain(health, std::make_shared<ChargerCallback>(health));
   58      }
   59      return std::make_shared<HalHealthLoop>(health, health)->StartLoop();
   60  }
```

## 请重点核对

1. 对照 PowerManager、init 关机流程、reboot notifier、PMIC PON/PS_HOLD、charger class 和 DRM fbcon，分出在哪个时刻取哪组标记。如何证明光标属于原启动还是新启动？
2. 假如是充电模式，检查 vendor.charger 的依赖、图形与输入节点、离线充电动画和拔线退出条件。如何区分未启动、启动失败与存活但显示错误？
3. 设计一次有人值守的断电/带电对照，优先使用只读引导信息、已有 pstore 和主机枚举记录。禁止写 misc、logfs、引导寄存器、GPT 或未知保留区，禁止用硬断电、关掉 fbcon 或只关背光冒充关机成功。

## 请按这个格式交付

开头给一句裁定。接着只列两个最有区分力的假设、各自的关键反证。选下一轮唯一首选实验，写清不变量、要采的字段、时钟、通过和失败条件、如何还原。给最小原生改动位置及不应修改的层。资料请链接到明确版本的上游代码或提交，前提不符时说明。缺证直接标明，区分推测、代码事实与实机事实。控制在一页以内，避免泛泛排查清单。
