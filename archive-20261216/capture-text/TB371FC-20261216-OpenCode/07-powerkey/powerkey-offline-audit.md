# #07 电源键偶发无法唤醒 · 离线证据核对

- 时间：2026-12-16（OpenCode-1216-A，接班号 90）
- 类型：纯离线证据与源码核对；**未操作设备、未按键、未改 PMIC/内核/sepolicy、未重启或刷写**。
- 证据：`D:/capture/TB371FC-20261216-Gemini-Review/topics/D-Power-PMIC.md`、`Gemini-20261216-response-44.md`（#07 行）、`TB371FC-Gemini-Review-44.md`；`D:/capture/TB371FC-20261215-P0/close-input.txt`、`close-awake.txt`、`close-asleep.txt`、`close-final-power.txt`、`System-USB-ANR/wake.log`、`System-USB-ANR/kernel.log`、`USB3/DockWR02/before-pmic-restart.txt`、`after-pmic-restart.txt`、`pmic-20261216-*.log`；`D:/capture/TB371FC-20261212-POWER-01/tcpm-01/state.txt`；`USB3/Link01/Antutu01/power-long-0{1,2,3}.txt`；clean 内核源码 `drivers/input/misc/pm8941-pwrkey.c`（归档 `pm8941-pwrkey.c.txt`）。

## 1. 已证事实

- **输入设备与唤醒属性**：`close-input.txt` 中 `pm8941_pwrkey` 存在并处于 `Enabled: true`，路径 `/dev/input/event0`，`SysfsDevicePath` 指向 `.../pon@800:...:pwrkey`，并列出 `KernelWakeupEventCountPath=.../pwrkey/wakeup/wakeup0/event_count`；`before-pmic-restart.txt`/`after-pmic-restart.txt` 也记录 `pm8941_pwrkey` 与 `enabled`，dmesg 有 `input: pm8941_pwrkey` 注册。
- **异常/恢复快照的 IRQ 计数**：`before-pmic-restart.txt` 中 `pm8941_pwrkey` irq 行计数为 `0`，同期 `attach-detach=3`、`cc-state-change=3`、`vbus-change=1`；`after-pmic-restart.txt` 中该行仍为 `0`，说明仅凭开机快照的累计计数不能证明故障窗内“按下无响应”，也不能证明 IRQ 链断。`pmic-20261216-*.log` 的实时 ftrace 可见 `pmic_arb_chained_irq -> periph_interrupt` 父分发，以及 Type-C 子中断触发；其中没有与一次明确物理短按同步配对的 `pm8941_pwrkey_irq`/event0 记录。
- **其它唤醒线索**：`System-USB-ANR/wake.log` 同窗为 `mWakefulness=Awake`、`mLastSleepReason=sleep_button`、`mLastWakeReason=1`（数值），但该文件本身未出现字符串 `WAKE_REASON_POWER_BUTTON`，不能单凭此证明是实体键唤醒而非软件注入/其它唤醒源；`close-awake/close-final-power` 显示存在 `activityTimeoutWM=10000` 等超时与软件输入（`deviceId=-1` 的 `SLEEP/WAKEUP`）记录，必须与物理按键分开。V3.8 及 Gemini 复核记录的“重启后机主实测正常、IRQ 增至 6、记录实体唤醒”属于既有现场摘要，当前归档未找到与该“6”逐行对应的原始快照（`tcpm-01/state.txt` 另见 irq 128 计数 8），不把具体数字当唯一证据。
- **长按菜单/资源**：`power-long-01/02/03` 显示默认 `power_button_long_press` 未设置时为 `LONG_PRESS_POWER_ASSISTANT`，设备/设置改为 1 后为 `GLOBAL_ACTIONS`；`510421feb` 仅在板级 Vendor RRO 提供默认值 1，当前机主已确认长按关机菜单出现，属于独立验收，不等同关机或短按唤醒验证。

## 2. 驱动与权限离线核对

- 源码 `pm8941-pwrkey.c`：匹配 `qcom,pm8941-pwrkey`，`pwrkey_data` 设 `wakeup_source_default=true`、`supports_ps_hold_poff_config=true`、`supports_debounce_config=true`、`has_pon_pbs=false`；`pm8941_pwrkey_probe()` 读 `PON_REV2/PON_SUBTYPE`、设置 debounce/pull，注册 `KEY_POWER` 输入，随后 `devm_request_threaded_irq(..., NULL, pm8941_pwrkey_irq, IRQF_ONESHOT, "pm8941_pwrkey", pwrkey)`，最后 `device_init_wakeup(&pdev->dev, true)`。
- `pm8941_pwrkey_irq()` 先检查软件 debounce 窗口，再读 `PON_RT_STS`，按 `PON_KPDPWR_N_SET` 上报 key press/release；**`regmap_read` 失败时直接 `return IRQ_HANDLED` 且没有错误日志**，这是潜在可观测性缺口（仅源码事实，当前日志未见该读失败，不能据此定因）。suspend/resume 仅按 `device_may_wakeup()` 调 `enable_irq_wake()`/`disable_irq_wake()`，未发现明显无条件禁用 wake IRQ 的代码路径。
- **次要权限发现**：`System-USB-ANR/kernel.log` 有 `avc: denied { getattr } ... comm="InputReader" path=".../pwrkey/wakeup/wakeup0/event_count" ... permissive=1`。它可能影响 InputReader 对 wakeup event_count 的观测（尤其在 enforcing 下），但不等同按键输入路径失效；属于 #42/权限观测问题线索，当前不改 sepolicy。
- Gemini 20261216 response 对 #07 的既有裁定为“证据不足、暂不能与 #06 并案”：异常窗 `KEY_POWER` 已注册且 wakeup enabled、`pm8941_pwrkey_irq=0`，但缺同时段确实按压的同步证据；与本次离线核对一致。

## 3. 离线裁定与下一最小现场实验（需在场/授权）

- **裁定**：#07 目前只能确认“存在偶发唤醒异常报告 + 正常输入设备/唤醒属性存在 + 异常/恢复快照中断计数为 0 + 缺少同步物理按压证据”。不能在“按键未真正送到/按压力度不足、SPMI/父中断未送达、pm8941 子中断未送达、输入子系统/event0 未上报、PowerManager/显示唤醒失败、锁屏 10s 超时或指纹/软件唤醒混淆”之间定因；**不做猜测性改码，不写 PMIC 寄存器、不改触发沿/阈值、不脚本重置**。
- **下一项最小单变量实验（仅机主明确在场并同意时）**：保持同一启动、开无线/有线只读采集，动态按名跟踪 `pmic_arb_chained_irq`、`periph_interrupt`、`pm8941_pwrkey_irq`、`pm8941_pwrkey` input/`event0`、PowerManager `mLastWakeReason/mWakefulness`、DSI/背光；先录正常态基线，仅在异常窗（若复现）同步按一次电源键，采集父 IRQ -> 子 IRQ -> event0 -> PowerManager -> DSI/背光全链路；**禁止长按制造强制复位**。按压后子 IRQ 仍为 0 则定位到 SPMI/PMIC 中断路径；若 event0 有上报而屏幕不亮则转查 PowerManager/DSI/背光。

## 4. 交付

- 本报告归档 `D:/capture/TB371FC-20261216-OpenCode/07-powerkey/powerkey-offline-audit.md`，附驱动源码摘录 `pm8941-pwrkey.c.txt`，已同步 hub；未修改源码、未操作设备。
- **Gemini 复核状态**：既有 Gemini 20261216 response 已覆盖 #07 的旧证据裁定；本次新增的驱动源码细节与离线汇总尚未重新送 Gemini 桌面 APP 复核，上机前需重新核对。
