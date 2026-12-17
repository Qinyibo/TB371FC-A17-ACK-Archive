# TB371FC 229 回退后的电源与启动证据

- 设备停在原 TWRP，系统内核 4.19.157-perf+。通过主机 USB 实测输入 477830 µA，pc_port/online=1；原厂 SMB5 发出 Charging，电量计 MM8013 为 65% 和 4.055 V。电池净电流未由该次采样确认。
- ACK 229 曾出现无 power_supply 设备，上一轮失联根因仍开放。电量计和 SMB5 充电控制分开验证。
- 207 确认普通 reboot 后 ACK 执行，但 boot_a 和 recovery_a 均留有 206，日志无法区分 ABL 选择。209b 同两份载荷未复现，CDC 为空。
- 研究分支 exp/ack156-hardware-qualification，提交 7df67c4e20636bd26d09c9ae35093eb9f27f0c5d。原始 TWRP 供电输出 D:/capture/test-229-scratch-pdb-traverse-r2/stock-twrp-power-reference.txt。

## SMB5 回移进度

从同机原 TWRP 的活动设备树提取了 SMB5 的 JEITA 和热限流数据，原始记录为 stock-power-live-dt.txt 与 stock-power-policy-raw.txt。固定 ACK 上通过上游 power_supply 注册 init 回调的 git apply --check，覆盖 core 和 header 两个 hunk。SMB5 驱动本身仍待合并与实机验证，无新增刷写。研究分支最新提交 026e4cf6b546695cfc7dd3054d0792abcb8957d9。
