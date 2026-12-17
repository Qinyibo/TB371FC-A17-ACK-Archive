# Boot73 · SMB5 高电流输入模式 + 24W PD（2026-12-14）

## 改动

- 基于 `boot72/boot-pd72.img`，仅替换 ramdisk 的 `lib/modules/qcom_pmic_tcpm.ko`；kernel、DTB 和其余 189 个 ramdisk 条目与 Boot72 一致。
- 模块：`qcom_pmic_tcpm-pd73.ko`
  - size 36,536 B
  - SHA-256 `601fa45ad2a7e841b8c9c6a20c0a1b68dd8b91fd38220451f36e0540d2792247`
- 源码补丁：`0009-typec-smb5-high-current-mode.patch`（commit `0018db731`）
  - 高电压 PD 合约先写 ICL，再把 SMB5 `USBIN_ICL_OPTIONS`（0x1366）从上电默认 0x02（USB51 模式）切到 0x01（`USBIN_MODE_CHG` 高电流模式），然后置 `CMD_ICL_OVERRIDE`（0x1342=0x01）
  - 5V/非 PD 路径恢复 0x02 并清 ICL override；sink 停止时同样恢复
  - 高电压 PD 输入上限提高到 24W（12V/2A，正好是荣耀 65W 头的 12V PDO 上限）
- 保留 0008 的 AICL 关闭/恢复与 PD 电压允许配置。

## 镜像

| 对象 | 大小 | SHA-256 |
|---|---|---|
| `boot-pd73.img` | 31,608,832 B | `dbec30bac916058c7072bffc770e1df25ab9bfd20b0d0f4582f3910e23db3a0c` |

## 热加载验证（Boot72 上加载 0009 模块，荣耀 65W PD 头）

- 12V/2A PD 合约稳定，无 VBUS off（持续数十秒）
- `0x1366=0x01`、`0x1342=0x01`、`0x1370=0x1108=0x28`（2000mA）
- `0x1380=0xc0`、`0x1344=0x04`、`0x1006=0x03`、`0x1042=0x01`
- VBUS 约 11.55V，电池充电电流约 -4.0..-4.1A，屏幕点亮
- 电量从 23% 升到 27%，温度约 26.3℃
- 说明：这是 Boot72 上热加载模块的验证；Boot73 冷启后还需再验一次持久化路径。

## 持久化验证（Boot73 冷启，荣耀 65W PD 头，2026-12-14 23:xx CST）

- 保持荣耀头插着冷启 Boot73；启动后 TCPM 完整收到 Source_Capabilities（`0x61a1`）：
  - `PDO 0: 5000 mV, 2000 mA`
  - `PDO 2: 12000 mV, 2000 mA`
  - `Requesting PDO 2: 12000 mV, 2000 mA`
- 说明冷启时先出现过一次 Soft_Reset/Hard_Reset 序列，之后仍成功协商到 12V PDO。
- 驱动日志：`tb371fc smb5 icl req=2000mA target=2000mA cfg=2000mA aicl=2000mA`
- healthd 记录：电量 33→35%，电池电流约 `-3.65A .. -4.35A`，12V/2A 稳定充电约 80 秒，直到切换到电脑 USB。
- 同时 `boot_a` 回读 SHA-256：`dbec30bac916058c7072bffc770e1df25ab9bfd20b0d0f4582f3910e23db3a0c`。

### 独立遗留问题：热插拔后 PMIC 中断停顿

- 在电脑 SDP 冷启后再拔掉电脑、插荣耀头时，曾出现：PMIC 寄存器显示已接入，但
  `cc-state-change`/`vbus-change`/`attach-detach`/`msg-rx` 等中断计数不再增加，
  `pm8941_pwrkey` 和 `pm8xxx_rtc_alarm` 也无中断；PD PHY 日志却出现
  `pd_transmit_payload: RX message pending` / `hdr 87 00 ret -16`，说明充电头在发 PD 消息而中断未送达。
- 该状态下重载模块后 TCPM 只能回到 5V/3A 非 PD；冷启（荣耀头从开机即在）可以恢复 PD。
- 曾热加载临时 CC 轮询模块来验证：轮询能发现接入/断开并驱动 TCPM 发送消息，但 PD RX 中断仍不到达，
  因此当时未得到 12V。该轮询实验未提交，已恢复为 Boot73 原模块。
- 这是与 0009 高电流模式修复不同的、仍需单独定位的 PMIC 中断/PD 热插拔问题。
