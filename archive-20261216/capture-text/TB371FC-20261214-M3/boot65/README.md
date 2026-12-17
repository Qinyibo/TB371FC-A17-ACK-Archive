# Boot65 · SMB5 APSD charge current（2026-12-14）

## 改动

- 基于 `boot64/boot-charge64.img`，仅替换 ramdisk 的 `lib/modules/qcom_pmic_tcpm.ko`。
- kernel、DTB 与 Boot64/Boot62 完全一致；其余 189 个 ramdisk 条目逐字节一致。
- 新模块：`qcom_pmic_tcpm-apsd65.ko`
  - size 35,672 B
  - SHA-256 `cff0ad8940e88d03c6e5691f22eddd76f648cea272aa755a52b0ab2df4ddca02`
- 源码补丁：`aosp17/kernel/power/0004-typec-apsd-icl.patch`（在 0003 之上）
  - APSD 完成后读取 SMB5 `0x1307/0x1308`
  - 按高通 stock SMB5 映射：FLOAT/DCP/OCP/QC → 1.6A，CDP → 1.5A，SDP → 500mA
  - 在 TCPM 请求 ≤500mA 时将 APSD 电流作为下限；更高 PD/Rp 请求和 `lenovo,fixed-5v-test-only` 仍优先

## 镜像

| 对象 | 大小 | SHA-256 |
|---|---|---|
| `boot-apsd65.img` | 31,608,832 B | `369faa244bdd92dbcb4e8ce30d1cc604d307b667659b4d9c019bdcde0e168da5` |
| 回退 Boot64 | 31,608,832 B | `ee42d079a73d8a0ea455cb1c3dbc15cd202cd187d88d109aaba5e8bceebf4c47` |

## 实机验证（Boot64 + 热加载 0004 模块，vivo 90W 充电头）

- 充电头识别：`supports_usb_power_delivery=no`，`type=not_dfp`，SMB5 APSD `0x1307=0x21`、`0x1308=0x10`（FLOAT）
- APSD 电流下限生效：dmesg `APSD result=0x10 floor=1600mA`
- SMB5 寄存器：`0x1370=0x20`（1600mA），`0x1108=0x20`（AICL 1600mA）
- VBUS 约 4.74V，未触发 AICL 降流
- 屏幕点亮状态下 `mm8013.status=Charging`，净充电电流约 -0.12..-0.28A（多次采样）
- 说明：当前为热加载模块验证，尚未刷入 Boot65 做冷启验收。
