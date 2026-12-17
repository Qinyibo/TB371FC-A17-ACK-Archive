# M3 · PS5169 供电与旧 PHY 设置核对

[修订](ps5169-vcc.patch) · [checkpatch](checkpatch.log) · [核验记录](verified.log) · [两次构建](clean-c.log) / [独立复编](fresh-c.log)

本轮只做了主机编译与静态检查。未刷写、加载驱动或改变端口供电。USB26 的 SS 与 DP 旧候选均未换上新模块。主机路径为 /mnt/aosp17/tb371fc-m3-23.P5Q9BtRP/usb42/c/clean/ps5169.ko。

## 供电

- [同机 DTBO 的第 7 条](../evidence/dtbo-26.log)、旧 ColorOS 16 适配、协作者 979d8de22 的打包来源、两个 USB26 候选均未给 PS5169 描述软件控制的 VCC。不能由此推断物理电源轨或确认原厂启用的 overlay 编号。协作者 686190524 的绑定记录保留了 USB2，未证明 SS 链路。
- 原驱动无条件请求普通 regulator，在完整约束且返回 -ENODEV 时可能使用内核 dummy。修改为仅在固件声明 vcc-supply 时请求受管可选电源，声明存在但获取或启用失败时仍原样报错。没有虚构供电，未更改 GPIO、PHY 或芯片 ID 检查。原有手动 regulator_disable 路径移除，启用后由 devres 回收。
- 初次 Kbuild 因环境变量 host 干扰 tools/build 的命令选择而失败。净化环境后，仅编单模块又缺 typec 与 aux-bridge 的导出。将两个实际提供者与 ps5169 放进同一组 Kbuild 目标后通过。无 MODPOST_WARN。两个 -j12 -Werror 独立目录产物均为 23,680 字节，SHA-256 edac8b4d1ea982f424c3fc85df9224dc2ec5058a30c8ef1195342f3fd0fca68c。37 项导入和顺序匹配，保持 vermagic、DT alias 与依赖，4 项故障样本均被拒绝。DeepSeek 对方向切换的独立核查 ae9ab1938ebf705bdc11ad92a32aedfe 返回 TRUNCATED_OR_FILTERED，不作为证据。

## 电气参数

按本机旧版 qmp-and-kbuild-ps5169.patch 与当前 ACK 对照。两份候选均是 qcom,sm8250-qmp-usb3-dp-phy，采用 qmp_combo_offsets_v3 的 TXA 与 TXB，以及 QSERDES V4 寄存器。六处偏移均已映射，见核验记录。当前 sm8250_usb3_tx_tbl 未显式写这三项。尚无当前硬件上电读数证明寄存器与旧值不同，亦无依据认定其导致 USB 传输失败。本轮不写寄存器。先分别测两个方向的 SS 协商与传输，再决定是否需要板级调优。
