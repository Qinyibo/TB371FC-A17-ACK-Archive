# 原生 Android 16 / ACK 6.18.65 充电诊断候选

这是离线分支的**只读取证补丁**，不提高限流，也不恢复尚缺的 PD/PPS 协商。目标是确认 18 W 来自固定 PD 合同、输入 AICL，还是读取电池净功率所致。截图中的 5 V/3 A、9 V/3 A、12 V/2.25 A 是板级声明，不能证明本原生版运行时已经选中合同、充电泵工作、或硬件持续接受 27 W。

- 整合基线 7bc67bc，UNIFIED-FULL 已归档板 DTB `bbc2bc8c…` 的 `/soc@0/spmi@c440000` 下只有 `pmic@0`，没有 PM8150B SID 2 的 charger/Type-C/PD 设备节点。普通 281 V10 曾通过独立只读模块读取 SID 2 寄存器；不等于有 PD 协商。
- 协作基础充电 0453c48 验证的是 5 V / USB 识别。其 C 口故意选 stub PDPHY 并加 `pd-disable`，因为完整 PDPHY 曾让非 PD 主机 Hard Reset、切断 USB/NBD。现存旧打包器有写 ICL 的接口，不在这里启用。
- R8 4.19 的 [v4](https://github.com/KKKKeybird/kernel-tb371fc/commit/2ca7bca) / [v5](https://github.com/KKKKeybird/kernel-tb371fc/commit/cf594e4) 分别针对已有的充电泵温度和 FV/FCC 回读、以及已运行的 Lenovo JEITA 协议分档。我们的 ACK 模块当前没有这些原厂协商/泵策略入口，不能直接贴补丁或写入 6 A。

## 这次新增

- 修正原来快照读寄存器失败仍报模块加载成功；限定 TB371FC、SID 2 及充电外设身份。短时间前后比较 USB 插拔与供电路径，切换中不产出正常摘要。保留原有逐寄存器输出。额外报告 ICL 配置、AICL 有效限值、FCC/FV 配置和有效 USB 路径。此等读数不是实际电流。
- capture-native-charge.sh 只读采集 Type-C 和 power_supply。不会加载模块、改属性或调用 USB 角色切换。用同一次插电、同一开机和时间窗口对照 USB 表实测 VBUS/IBUS、电池温度、SoC、负载及净电流。MM8013 本机先前以负值表示充入，必须结合 status 和 charge_now 交叉核对。
- 不新增自动加载、不开真实 PDPHY、不改 watchdog、JEITA、热管理或 PMIC 寄存器，不打包 boot。实机运行任何候选须明确授权。

## 如何判定后续补丁

| 同次连接证据 | 下一步 |
|---|---|
| 无活动 PD 合同，只见 5 V / DCP 或 Type-C | 对比原厂实际 PDPHY 和 ACK 的供电、IRQ、端口角色；先用原生 UFS 隔离验证协商基础，不在 USB/NBD 启动链试。 |
| 有固定 PD 9 V/2 A，而充电器与板子均证明支持更高档 | 查实际源 PDO、板 sink PDO、线材和有效 ICL。只改已确认错误的政策项，保留适配器、电缆与热保护上限。 |
| 已有 PPS 合同但泵不起 | 查板级泵绑定、真实测温与 UV/OV/温控、配置值和有效值。没有该链先补链，不提高 FCC。 |
| 泵已起但被限流 | 跟踪实际 ICL/FCC/温度及 votable；解决误读或错误选档再做 A/B。 |

验收不把协议名、请求档位或系统「快充」标识当作瓦数。需要串联表记录峰值、至少数分钟稳定输入、温升、断插回退，再回归 PC ADB、普通 5 V、息屏和充电保护。

## 离线验证

- 对统一包 DTB 用 fdtget 核对 compatible 和 PMIC 子节点。Shell 脚本语法检查通过。
- 使用同一内核输出和 Clang 21 做 ARM64 对象编译检查（仅静态检查，在临时对象构建里移除了该版本不支持的编译器参数，不更改内核或提交配置）。nm 看到 SPMI 读符号，无 SPMI/regmap 写符号。不能部署这个对象。完整可加载模块仍须用原 Android clang r596125 与匹配的 Module.symvers 构建；没有做上机验证。
