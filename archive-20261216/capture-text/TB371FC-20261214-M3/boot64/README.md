# Boot64 · Type-C CC debounce resync（2026-12-14）

## 改动

- `boot-charge64.img` 仅替换 ramdisk 的 `lib/modules/qcom_pmic_tcpm.ko`，其余 189 个 ramdisk 条目逐字节一致。
- 内核与 DTB 与 Boot62 完全一致：
  - kernel `edad336f411940bc36f1573cc6941d546f7f2856a275ee4fa03d8e6c47a06e51`（21,265,807 B）
  - DTB `714b55090865e7e71e75b607e3f17b728316953c1fc6852d8726b9b71f2a9093`（125,250 B）
- 新 `qcom_pmic_tcpm.ko`：`842cb3b6ab577c0ffe29ab79ab21b27bf22ae55efb6d192716a6c80c80d5aafb`（34,752 B）
- 源改动：`aosp17/kernel/power/0003-typec-cc-debounce-sync.patch`
  - `schedule_delayed_work(..., 2ms)` → `mod_delayed_work(..., 250ms)`
  - debounce work 结束后调用 `tcpm_cc_change()` 重新同步 CC 状态

## 镜像

| 对象 | 大小 | SHA-256 |
|---|---|---|
| `boot-charge64.img` | 31,608,832 B | `ee42d079a73d8a0ea455cb1c3dbc15cd202cd187d88d109aaba5e8bceebf4c47` |
| 回退 Boot62 | 31,608,832 B | `3bf9c5b2e4eafcf09694a637ed2863fb08ac81cd93b606fe8b397e4a078c5537` |

回退命令：

```text
fastboot -s TB371FC-UNIT-A flash boot_a D:/capture/TB371FC-20261214-M3/boot62/boot-venus-opp62.img
```

## 实机验收（2026-12-14 21:4x CST）

- `fastboot` 写入 `boot_a` OKAY；重启后 `head -c 31608832 /dev/block/by-name/boot_a | sha256sum` = `ee42d079…f4c47`
- 冷启 Android；`port0-partner` 正常注册，`power_operation_mode=default`
- `pm8150b-usb-observed/online=1`，`tcpm-source-psy.../online=1`
- SMB5：`0x1340=0x00`（USBIN 不再 suspend），`0x1370=0x0a`（500mA）
- APSD：`0x1307=0x11`（DTC done + enumeration done），`0x1308=0x01`（PC 口 SDP，符合预期）
- 接通电脑 USB 且屏幕休眠时：`mm8013.status=Charging`，`current_now=-328000`（净充电约 328mA），`capacity=22%`，`voltage_now=3767000`
- 电源键 / 音量键：在 Boot64 清冷启后恢复——`pm8941_pwrkey` IRQ=6，`Volume Up` IRQ=4，并成功进入 `mWakefulness=Asleep`

## 待做

- 插 vivo 90W 充电头测 APSD 结果（当前头为非 PD 设备），若为 DCP/CDP 再补 BC1.2 1.5A 输入限流；PPS/QC 仍需按规范验证。
