# M3 · 电脑 USB 长接停充与错误上报 · 2026-12-14

**实机确认仍有 USB 输入，电池净充电已停止，系统错误显示正在充电。** 仍是原 Boot20 + Vendor21。全程未写 PMIC 寄存器、未启用电荷泵、未清故障、未改充电限值或计时器。只读采集在独立挂载命名空间内进行，debugfs 为 ro，结束后已卸载，原系统挂载未变。

## 现场

- [此前实测](prior.log) 的 22927.951 秒为 −330,000 µA，22987.952 秒为 −71,000 µA，22991.875 秒起连续记录到 0。旧驱动的符号为充入时负值。MM8013 报 61%。[电量计](fuel-1.log) 原始标志 0x0100，电流 0，SOC 0x003d。Android 显示 USB powered、status 2、Charge counter 0。实际 charge_now 有 5,358,000 µAh。后者是绝对剩余容量，不能直接伪装成 Linux 的累计电荷计数器。
- [主充初读](charger-1.log) · [扩展状态](charger-2.log) · [复读](charger-3.log) · [后续快照](latest.log)。PM8150B SID 2，1006=47，1007=0c，100b=98，100d=00，1042=01，1043=00，10a2=01，110b=95，1310=10。电池净电流和电量均无增长，实测约 5 V 输入仍在。不能用 USB online 或充电器使能请求证明在充电。
- [同平台 SMB5 寄存器定义](https://github.com/LineageOS/android_kernel_xiaomi_sm8250/blob/lineage-22.2/drivers/power/supply/qcom/smb5-reg.h) 显示 1006 低三位 7 为 DISABLE_CHARGE，10a2 的 1 对应 384 分钟。首次读数归零距开机约 383 分 12 秒。定时器不一定从内核 uptime=0 起算。[Google 相近平台驱动](https://android.googlesource.com/kernel/msm/+/a80b2e0035e75c0460b54e2217ca0104631d547d/drivers/power/supply/google/sm7250_bms.c) 将 1007 的 bit 2 解释为安全计时到期。当前 0x0c 含该位。它不是联想原厂驱动。尚无同机停充前的寄存器值或对应中断记录，只列为首要假设。不可套用 SMB2 的位定义或由此决定改保护参数。
- [电流符号标准](https://developer.android.com/reference/android/os/BatteryManager#BATTERY_PROPERTY_CURRENT_NOW) 要求充入为正、放电为负。旧驱动把有符号测量值取反。M1-power-attach.csv 的 203 条历史样本覆盖约 1,010 秒，净电量增加 85,000 µAh。当前 MM8013 读取函数只用 CHG 标志判断，零电流时仍可能报充电。

## 仅离线候选，禁止直接刷入

1. [电量计](01-gauge.patch) 通过 power_supply_get_property_from_supplier 读取真实在线状态，结合有符号电流、充电禁止及满电标志，读取失败上报错误。未改 MM8013 硬件控制。
2. [只读供电观察器](02-usb.patch) 在实际旧板级源目录 charge/ 上应用。注册 supplied_to，移除反向查找电量计，电源路径变化通过 Linux 电源子系统通知。原有采样改用可冻结工作队列。原文件采用 CRLF，应用后为 LF。
3. [模块顺序](03-order.patch) 观察器先于 MM8013。此变动只在两模块同时更新时使用。配套[主机判据](04-acceptance.patch)只适用于新符号约定，当前系统仍按旧符号核实充电。
4. 原 M3 两套独立 Kbuild 树使用 Clang r596125、-j12、-Werror 编译。两个模块复编相同，22 + 21 项导入全部匹配，100 个首阶段模块依赖顺序核过，两个驱动补丁 checkpatch 通过。详见 [build.log](build.log)。未生成新整包，未刷新正式构建锁定，不等于六层整包门禁。早期 mm8013-reporting.patch 和 mm8013-flow.patch 是已淘汰的中间试验，不能与编号补丁叠加。
5. [离线回放](replay.log) 将候选的两个纯计算函数与本机 AOSP 17 Health TestUtils.h 原生判据放在一起，输入上述 203 条记录和一条本次实测。历史电流由旧版驱动公式反解，历史原始 FC、CHG_INH 标志没有记录，按两者为假重放。USB 是该次唯一外接电源。严格逐点检查，供电一致性 204/204，方向 203/204。唯一残差在 11273.26 秒，USB 已拔、瞬间电流 0、状态 DISCHARGING，严格方向断言失败，程序退出码 1 如实保留。不能填造负电流。全 65,536 个有符号编码换算及满电、禁止、CHG+0 分支通过。这不是整机 VTS，没有模拟硬件给设备上报数据。

## 再验证条件

- 现场拔插前先保存状态，拔线后和重新插回同一电脑口再采一次。对照 1006、1007、10a2、ADC5、MM8013 原始电流、charge_now、USB 状态和 Android Health。待保护状态按硬件正常流程变化，不能软件强制重启充电。
- 另测电池负载超过 USB 输入、停充、满电、低流及插拔短暂零值。当前 charger 的 charge counter 未解决，需核对 A17 Health 的板级容量来源。
- SMB1396 消费 CURRENT_NOW；改符号会改变其输入。必须维持 enable=0，另行检验电源控制与读数方向后才能做 PD/PPS 测试。机内测试不替代墙充仪表实测。
- 原始实验目录 /mnt/aosp17/tb371fc-m3-23.P5Q9BtRP/fuel45/supply。四个编号补丁都未应用到正式工作树或平板。
