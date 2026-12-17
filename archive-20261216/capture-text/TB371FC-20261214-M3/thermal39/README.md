# M3 现机温控路径 · 2026-12-14

本轮只读，未触发发热、温度模拟、频率控制、亮屏或重启。现机 Boot20 + Vendor21。温控绑定通过，真实过温时是否及时触发和恢复仍待验证。

[实机温区和绑定](live39.log) · [Android Thermal AIDL 3](service39.log) · [实际频点驻留](freq39.log) · [交叉检查](pass.log) · [12 项故障样本](negative.log)

- 同一启动的 live.dtb、内核 sysfs 与 AIDL 对照。再核对 M3 首次配对候选从 boot 解出的 DTB。25 路 TSENS 来源、阈值、迟滞、轮询和冷却映射相同。实机另有 MM8013 电池区，没有把电池当作 SKIN，未生成虚构温度阈值。
- 55 个 trip 中有 26 个 passive、13 个 hot、16 个 critical。26 个 passive 在内核实际形成 42 条绑定。CPU 0–3 对应 policy0 共 8 条，4–7 上下两路温区各同时关联 policy4 与 policy7，各 16 条。两处 GPU 温区均绑定 devfreq。三组 CPU 的 17、18、20 档分别与其最大冷却状态加一相符。GPU 有 7 档，最大冷却状态 6。
- 运行五个多小时的频点驻留统计可见 CPU 和 GPU 动态切频。采样时五个冷却状态均为 0，四条 TSENS IRQ 均未计数，不能把调速器切频算作热限频。现场未更改温控阈值、执行器和功率上限。
- WLAN 区只有 90°C 的 hot trip。phy0 指向 ath11k_thermal，但此设备不在任何 passive 绑定中。ACK drivers/net/wireless/ath/ath11k/thermal.c 的注册路径没有传入设备树节点，drivers/thermal/qcom/tsens.c 的 tsens_of_ops 未提供 hot 回调。不能据此声称 WLAN 有基于该 trip 的主机自动限速，也不能由此推断固件没有温控或先前掉线是过热引起。未增加温控策略。
- M3 候选 DTB SHA-256 de030436163b669fc1e4854980c1396d99d38e589114ac63759752caac4bedd4，live.dtb 为 1cea6b8b458abf3e6217e19987eb3fed6fc469136af31cd4f7baa0c3555ff703。

## 复测

在同一次启动用 shell 读取 read-device.sh 与 read-frequencies.sh 所列只读节点，service39.log 为 boot_id 加 dumpsys thermalservice。主机安装 fdtget 后运行以下命令，参数分别为同次 live.dtb 和候选 boot 解出的 dtb。negative.py 仅改内存中的样本。

```sh
python3 -B verify.py "$LIVE_DTB" "$NEXT_DTB" live39.log service39.log
python3 -B negative.py "$LIVE_DTB" live39.log service39.log
```

独立回调契约复核 c75e6b4885102a564984bf5d86592f1a 返回 TRUNCATED_OR_FILTERED，未采用该次输出。以上静态绑定和当前读数不能覆盖回调完整性、实际过温动作或负载退去后的恢复时序。
