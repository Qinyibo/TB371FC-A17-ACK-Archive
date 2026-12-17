# TB371FC 原生 A16 / ACK 6.18.65：首轮 5 V PD 上机候选

**未刷机、未连接平板。此候选验证 PD 协商和 USB 稳定性，不是 27 W 修复。**
只适用于归档的 UNIFIED-FULL UFS 套件。与其它 Android 16 样机、V10、R8 及 USB/NBD 启动不混用；上机前确认实际 boot、DTBO、vendor 与归档哈希一致，不一致就停。

## 本次变更和离线检查

- 原板只有 PM8150 SID 0；候选只补 PM8150B SID 2、VBUS 调节器和真正的 PM8150B Type-C/PDPHY（0x1500 CC / 0x1700 PHY），不启用另一套 SMB5 写入策略。旧试验的 stub+pd-disable 不拿来当真 PD。
- 原厂实机 FDT 的 `vdd-pdphy-supply` 指向 PM8150 RPMh `ldoa2`（精确是 **3.072 V**，不是 3.0 V）。候选连接原生已有的 PM8150 L2，所有原有供电属性保持原样。
- 单一固定 Sink PDO 仅 5 V / 500 mA 请求，sink/device，2.5 W operating target。不宣称 APDO、9/12 V、OTG source。**500 mA 是本轮的协商上限，不是另写 SMB5 ICL。** 某些电源仍可能以其旧 5 V 模式供电；只有实际协议记录才算 PD 通过。
- 原 boot SHA256 `594451a64eea6dfcdd81d6eceebb55ff752dd98243460ea4f789ba1a6b5eaa04`。候选 `51fc37808c961c4ef85c656f0b856241461849cf6c5f92b8a29ffa7f45cd7ebe`。各自 96 MiB。磁盘回读通过。逐字节验证内核、ramdisk、非 DT boot 头字段均保持不变；普通启动 overlay 在候选 DTB 上能正常应用。
- 从实际 boot ramdisk 核实 typec、tcpm、aux-hpd-bridge、qcom_pmic_tcpm、qcom_usb_vbus-regulator 五个模块已在里面。针对这五个模块的匹配输出，218 项不同的符号/CRC 对全部一致。没有替换模块、vendor、dtbo_a 或系统；声明节点不保证初始化已成功。
- VBUS regulator 驱动 probe 会把 PMIC 的 OTG enable 配置切到软件控制；这虽不是提高充电电压，但**不是只读诊断**。只允许在上述 UFS 独立候选上试，不在 USB/NBD 依赖链上先试。

## 实测顺序（需用户明确允许）

1. 用已知正常基线确认电池温度、电量、UFS 启动、USB 数据连接；准备相同 boot 哈希的已知好镜像做回退。现场不能进 Fastboot 就不开始；只允许核验后测试当前授权的 boot，不动其它分区、不清数据、保留四扬与相机。
2. 首次先用已知安全的普通 5 V 电源/既有回退链。启动后核对 boot 生命周期、四扬/相机冷启动基线、Type-C 控制器与 regulator 是否绑定。只在同一设备、同一基线核验缺哪一个模块，禁止对其它板随意加载。不把本候选自动刷入或自动装载到常用版。
3. 接可靠 PPS/PD 电源，采源 PDO 与请求，确认 Fixed 5 V、RDO 请求 ≤500 mA、没有任何 APDO、9/12 V 或 source 角色。串联表确认实际 VBUS、电流；同轮记录 PMIC 供电路径、热状态、电池净功率。只看状态栏图标或 `usb_type` 不能过关。
4. PC 普通线正反插各两轮、有线 ADB 大文件校验、拔插不会反复 Hard Reset；再验普通 5 V 电源，至少保存在一次接入中有效合同、充电表和系统读数。
5. 若黑屏、异常发热、持续重协商、USB 掉电、意外电压/角色或充电回退失败，停止并回原 boot。不开第二档，也不重复赌设备能撑住。

后续改档前，先在该机器原厂 ROM + 同一个电源/线记录真实允许档位与输入；然后针对 6.18 串上 SMB5 可用的有效限流、温控和必要的 charge-pump 控制。第一轮不把 18 W 当作已知上限，也不把 27 W 当作已验收。
