# 现场：单独接 USB 线后无 USB 连接提示（2026-12-15 设备时间 17:17–17:18，uptime ~3378 s）

- 读取方式：仅无线 ADB 只读（`getprop`/`dumpsys usb`/`/sys`/`dmesg`）；未 root、未重启、未刷写、未改设置。
- 证词：机主在场说“我现在单独接线不提示 usb 连接了”。

## 观察

- `adb devices` 只有无线 `<LAN-IP>:40983`，无 USB 设备。
- `dumpsys usb`：`device_manager connected=false configured=false`，`port_manager status connected=false current_mode=none power_role=no-power data_role=no-data`，最近 USB Event Log 显示 17:17:26 `udc add/change`、17:17:26.986 `UsbDeviceManager: Usb state update DISCONNECTED`。
- `dumpsys battery`：`AC powered: false`, `USB powered: false`, `status: 3`（未充电），level 99。
- `/sys/class/udc/*/state` = `not attached`。
- `dmesg` 关键序列（uptime 3378–3389 s，对应设备时间 17:17:26–17:17:38）：
  - `qcom,pmic-typec ... tb371fc smb5 icl req=500mA target=500mA cfg=500mA aicl=0mA`，随后 `req=0mA target=500mA`（插入瞬间供电协商掉为 0）
  - `xhci-hcd ... remove, state 4/1`，`usb usb2/usb1: USB disconnect`，`xhci bus deregistered`（角色切换/重建）
  - `TB371FC_KDIAG: usb_irq registered irq=252`
  - `dwc3 a600000.usb: failed to enable ep0out`
  - `dwc3 a600000.usb: wait for SETUP phase timed out`
  - `dwc3 a600000.usb: failed to set STALL on ep0out`
  - `dwc3 a600000.usb: ep0 out start transfer failed: -110`
  - `dwc3 a600000.usb: request ... was not queued to ep0out` + 再次 `failed to enable ep0out`（约每 4 s 重试，连续两次）
- `logcat -b system` 同时段：`UsbDeviceManager: Setting USB config to (空)`，`setUsbConfig(1) request:2`，`Set functions timed out! no reply from usb hal, operationId:11`，随后 `setCurrentUsbFunctionsCb functions:1 status:0 transactionId:10`。

## 结论（对机主问题）

- 这不是“USB 通知被关掉/设置为不提示”，而是**插入后 USB 设备控制器（DWC3 gadget）初始化失败，系统没有进入已连接状态**：`dwc3 failed to enable ep0out` / `ep0out start transfer failed -110`，UDC `not attached`，Android `connected=false`，因此不会弹 USB 连接/用途通知，电脑也不会枚举。
- 同时伴随 Type-C/供电瞬间协商跌落（500mA→0mA aicl=0）和 xHCI 拆除；与之前接坞时 #03/#04 的 `dwc3 failed to enable ep0out`、QMP/角色切换异常同域，说明**不是只在扩展坞场景出现**，单独接线的角色切换也会触发。
- 证据文件：`dmesg-tail.txt`、`state.txt`。

## 建议

1. 重启平板可重新初始化 USB gadget/QMP 状态（此前同类故障重启后恢复）；重启后先只插 PC 线验证，不要反复热插拔。
2. 保持无线 ADB（当前可用）作为恢复/留证通道；重启前证据已保存。
3. 本现场追加为 #03/#04 直接复现证据：即使不带坞，角色切换到 device 时 DWC3 ep0out 仍失败；后续修复需覆盖 USB gadget/DWC3 在角色切换后的初始化与重试，而不仅是 QMP `mux_set` 返回值。
