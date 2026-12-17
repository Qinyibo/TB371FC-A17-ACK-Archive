# M3 · Android 电量读取实机对照

2026-12-14，Boot20 + Vendor21，手持设备未重启。这里验证的是剩余容量读数，不改变充电电流、充电保护或原系统服务。

## 实机读取

- [对照结果](log1.txt)。当前 IHealth/default 的 getChargeCounterUah() 返回 EX_UNSUPPORTED_OPERATION (-7)，getHealthInfo().batteryChargeCounterUah 为 0。真实 MM8013 的 charge_now 为 5,358,000 µAh，charge_full 为 9,012,000 µAh，SOC 61%。
- 用同一 AOSP 17 libhealth_aidl_impl 和同一个电量计，仅给 healthd_config 指定 batteryChargeCounterPath。隔离程序直接调用对象，两个 AIDL V5 接口均返回 5,358,000 µAh。前后 sysfs 数值相同。对照组用 Binder 读取现有系统服务。测试没有注册新 Binder 服务，没有启动主循环和充电 UI。
- 上述两个接口分别由 hardware/interfaces/health/aidl/android/hardware/health/IHealth.aidl 第 81–92 行和 HealthInfo.aidl 第 94–97 行规定。它们需要剩余电量 µAh。Linux 的 charge_now 提供的就是这个量。无需新增 charge_counter 节点，也没有把百分比乘设计容量。Android 的 getEnergyCounterNwh() 是独立入口，无原始能量数据时返回不支持。独立阅读作业 29c5344380c84133a42409ccc884b3ed 已结束。未采用由瞬时电压推得实际剩余能量的建议。
- [设备链接器](log2.txt) 确认候选能解析全部依赖。两次只在临时子进程指定 Vendor 库目录。[清理记录](after.log) 确认两个临时目录都已删除，原服务 PID 562、A 槽和熄屏状态未变。仅通过临时进程验证取数，不代表量产 SELinux 域下服务启动、UI 和回调链路已过。

## 板级候选

- [待纳入下一次产品清单变更的补丁](health-counter.patch) 以当前板级工作树为基底，仓库根执行 git apply --check --directory=aosp17 已通过。删除产品中的 android.hardware.health-service.example 选择，改用 android.hardware.health-service.tb371fc，保留 AOSP Health 主循环和原生 ChargerModeMain。保留两个服务名和原有进程权限。使用 hal_health_default_exec 与原生 AIDL V5。新产品须确认旧二进制、旧 rc 和旧 VINTF 文件三者均不再安装。上游 AOSP 未改。
- [ELF 对比](elf.log) 中现机服务 SHA-256 与已有构建一致。用该冻结图的编译、链接及 strip 参数单独编出板级服务和[测试程序](counter-probe.cpp)。服务的 12 个动态依赖未变，四段 LOAD 均按 16 KiB 对齐。[相同路径重编](relink.log) 字节一致。不是从零生成 Soong 图或整包冷编结果。
- bpfmt、host_init_verifier、checkfc、assemble_vintf 均通过。将原 Health fragment 在隔离的主机输入中单独替换，使用本轮已按 SHA-256 核对的现机元数据与 [Boot20 配置](vintf-4ab9a21a7.log) 和 [M3 配置](vintf-c214b7dd1.log) 的 checkvintf 分别返回 COMPATIBLE。[权限检查](policy.log) 在现有及候选合并策略上核对两个进程域的转换、入口和读取权限，均通过。没有新增 allow 规则。
- 主机路径 /mnt/aosp17/tb371fc-m3-23.P5Q9BtRP/health46，服务在 build-service，实机自检在 build-probe。未新打整包，未更换已验镜像。测试程序仅用于当前旧服务仍在时的对照。后续正式服务应直接验收 Binder 两个入口与变化中的电量读数，核对系统显示和充电模式，不能继续以旧服务返回 -7 作为成功条件。

## 边界

停充后仍显示充电、旧电流正负号和充电器停充原因见[电量计与主充](../fuel45/README.md)。这三项均不能通过剩余容量读数恢复来判定。Android 17 原生 BatteryMonitor 对无法读取的汇总字段可能返回 0，正式验收同时要求直接 getter 成功，不能只看快照。
