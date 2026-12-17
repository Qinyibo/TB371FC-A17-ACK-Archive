# #10 充电兼容、电芯与独立硬件保护 · 离线审计

- 时间：2026-12-16（OpenCode-1216-A，接班号 60）
- 类型：纯离线源码/设备树/既有现场读数审计；未连接或操作设备、未写寄存器、未启泵、未提压、未改源码或产品树。泵保持 `enable=0`。
- 证据：`D:/capture/TB371FC-20261215-P0/close-final-power.txt`、`D:/capture/TB371FC-20261215-P0/Gemini-05-11/06-PD-PPS-Charging.md`、`D:/capture/TB371FC-20261214-M3/fuel45/README.md`、`D:/capture/TB371FC-20261214-M3/charge47/README.md`、`D:/capture/TB371FC-20261214-M3/fuel45/fuel-1.log`、`D:/capture/TB371FC-A16-PD-OFFLINE/host-work/board-reference/dtbo-dts/port-dtbo.10.dts`、源码 `drivers/power/supply/mm8013.c`、`tools/bringup-20261207/fastcharge-smb1396/tb371fc_smb1396_pps.c`、`aosp17/device/lenovo/tb371fc/rootdir/init.tb371fc.rc`、`docs/PORTING/74-2026-12-07-PPS-STOP-READBACK.md`。

## 1. 本机电芯 / 电量计可核实事实

| 项目 | 证据值 | 判定 |
|---|---|---|
| 电量计 | `/soc@0/geniqup@9c0000/i2c@98c000/fuel-gauge@55`，`compatible = "mitsumi,mm8013"`（`board-pps-bus.dts:2745`、`close-final-power.txt`） | 已确认 |
| 当前读数示例（12-15 采集） | `capacity=48%`、`voltage_now=3839000 µV`、`current_now=237000 µA`、`temp=194`（19.4℃）、`charge_full_design=10000000 µAh`、`charge_full=9012000 µAh`、`charge_now=4408000 µAh`、`cycle_count=139`、`status=Discharging` | 现场读数，非规格书 |
| 设计/满充容量 | 10,000 mAh（设计），9,012 mAh（满充） | 由电量计寄存器换算；设计容量不等于已验证电芯化学体系/放电倍率/热边界 |
| 电芯供应商/型号/保护板 | 现有软件日志无法读取；曾见兼容电池 ID `0x0101`（历史 ACK/TWRP 只读记录），但当前版本未重新实测；原厂 DTBO 只有两个 3650 mAh 参考电池档（`mlp466274_3650mah...`、`atl466274_3650mah...`） | **不能把 DTBO 的 3650 mAh 参考档当作本机 10 Ah 电芯的已验证规格**；电芯内部 CID/PTC/OVP/OCP 保护板不可由软件确认 |
| 电量计驱动写操作 | `mm8013.c` 仅在 probe 的 `mm8013_checkdevice()` 向 `REG_BATID(0x00)` 写 `0x0008`（厂商标识序列）；其余属性读取走 `regmap_read` | 电量计没有充电设置/校准入口，不能代替充电器保护 |

## 2. 既有原厂 DTBO 中的充电/保护参数（参考档，需按实际电芯核对）

`port-dtbo.10.dts` 中 `qcom,qpnp-smb5`（PM8150B SMB5 主充）与 `qcom,battery-data` 的可见配置：
- `qcom,thermal-mitigation = <0x2dc6c0 0x16e360 0xf4240 0x7a120>` = 3.0 A / 1.5 A / 1.0 A / 0.5 A 热降额档；`qcom,thermal-derate-en`；`qcom,thermal-derate-current = <0xc8 0x1f4 0x3e8>` = 200/500/1000 mA。
- `qcom,charger-temp-max = 0x320` / `qcom,smb-temp-max = 0x320` = 80.0℃；`qcom,wd-bark-time-secs = 0x10` = 16 s 看门狗 bark；`qcom,auto-recharge-soc = 0x62` = 98%；`qcom,step-charging-enable`、`qcom,sw-jeita-enable`、`qcom,fcc-stepping-enable`。
- 参考电池档：`qcom,max-voltage-uv = 0x432380` = 4,400,000 µV（4.40 V）；`qcom,fastchg-current-ma = 0x14cd` = 5325 mA；`jeita-fcc-ranges` 含 5,325,000 / 1,775,000 / 710,000 / 1,065,000 µA，`jeita-fv-ranges` 最高 4,400,000 µV，其余 4,150,000 / 4,050,000 µV；另有 JEITA hard/soft 温度阈值与热敏系数。
- **重要边界**：该 DTBO 参考档标称 3650 mAh，和本机电量计读取的 10,000 mAh 设计容量不一致；在取得本机电池规格书/热设计边界之前，不能将这些参考阈值当作 10 Ah 电芯的安全上限，也不应据此开启快充。

## 3. 独立硬件保护与软件保护现状

### PM8150B SMB5 主充
- 硬件/固件侧存在：16 s 看门狗 bark、80℃充电器/模块过温限制、热降额档、JEITA 硬/软阈值与 step charging/fcc stepping、98% 自动复充；这些不依赖应用层。
- 既有现场（`fuel45/README.md`、`charge47/README.md`）：电脑 USB 长接约 383 分钟后出现停充，`0x1006=0x47`（charger FSM=7 DISABLE_CHARGE）、`0x1007 bit2` 等与安全计时/停充相符，系统仍可能显示“正在充电”；具体触发需同次停充前寄存器与中断才能定因，未改动保护参数。
- 软件层目前已有 `fuel45` 离线候选（电量计在线状态/禁止/满电判断与供电观察器）及 `charge47` 观察器候选，**均未上机**；android HAL 的电流符号修正见 `Gemini-05-11/06-PD-PPS-Charging.md`。

### SMB1396 2:1 电荷泵（PPS）
- 芯片侧硬保护寄存器（`tb371fc_smb1396_pps.c`）：VIN UVLO/OVLO、DIV2 窗口 OV/UV、反向电流 IREV 锁存、CFLY hard latch、VOUT UV latch、TEMP_SHDWN、输入限流 ILIM 状态；驱动 `smb_hw_init()` 配置窗口 OV=500 mV、UV=10 mV、IREV 200 mA、VTEMP 等；轮询 `smb_read_status()` 读取 `FAULT_STATUS`/`VIN_STATUS` 并在 `FAULT_TEMP_SHDWN | FAULT_CFLY_HARD_LATCH | FAULT_DIV2_IREV_LATCH` 或 `USB_IN_OVLO` 时调用 `smb_stop_cp()`。
- 退出路径：`smb_confirm_switcher_off()` 先清 `0x2631 EN_SWITCHER`、回读 `0x2631` 与 `0x2641 PRE_EN_DCDC`，确认关泵后再经 TCPM 回退固定 PD；失败保持 `CP_STOPPING` 与 wake lock 重试；模块卸载/shutdown 最多 3 次尝试。实机历史（12-07，176 节点旧基线）验证了禁用 PPS、拔线关泵和重启自动加载；当前 A17 产品默认 `init.tb371fc.rc:23` 为 `insmod /vendor/lib/modules/tb371fc_smb1396_pps.ko enable=0`。
- 注意：模块源码 `enable` 默认值是 `true`，产品通过参数强制 `enable=0`；`probe()` 无条件调用 `smb_hw_init()`，即使 enable=0 也会写 SMB1396 保护/窗口/IIN（默认 `max_iin_ma=3600`，clamp 1000–4000）并在开场强制清 switcher 使能位，然后轮询因 `!enable` 保持 IDLE/关泵。未设置 `EN_SWITCHER`，因此当前不启泵；如要严格“禁用时完全不碰泵寄存器”，后续可做隔离清理候选，但需单独复核，不在本轮改动。
- 驱动当前软件安全包络：`SAFE_VBAT_MIN_MV=3400`、`ENTER_MAX=4360`、`TAPER=4420`、`CUTOFF=4470`；`temp 12.0–43.5℃` 进入、`45.0℃` 停止；`VBUS 7000–10800 mV`；`target_ibat_ma=5800`（clamp 1500–6000）；`max_iin_ma=3600`（clamp 1000–4000）。这些是驱动自定值，**未与本机 10 Ah 电芯规格/热设计边界做过联合验证**；其中 VBAT cutoff/taper 与参考 DTBO 4.4 V 档也不一致，只能作为待审策略，不能当已验安全值。

## 4. 发现的关键潜在风险（离线代码事实，当前因 enable=0 未激活）

**PPS 电流反馈符号与当前 MM8013 驱动约定相反**：
- 当前 `drivers/power/supply/mm8013.c:140-146` 对 `REG_AVERAGE_CURRENT` 做 `val->intval = -1000 * (s16)regval;`。`fuel45/README.md` 明确记录旧驱动“符号为充入时负值”，现场 `close-final-power.txt` 是 `status=Discharging` 且 `current_now=237000`（正），与“充电负/放电正”一致（Android HAL `P1H01` 另在 getter 取反）。
- `tb371fc_smb1396_pps.c:486-500` 直接读取 `mm8013` 的 `CURRENT_NOW`，得到 `ibat_ma = ibat_ua / 1000`，随后在 `:644-666` 把它当作“充入为正”的目标电流来比较：`ibat_ma > tgt_ibat+150`（限流）、`ibat_ma < tgt_ibat-200`（升 VBUS）、`<1200`（CV taper）及 `max(ibat_ma,0)` 功率遥测。若未来仅把 `enable` 改成 1 而不先解决符号约定，闭环在充电时会把负电流当作低电流/低功率，持续误加 VBUS 或不正确收敛；硬件 OV/UV/ILM/温度保护仍存在，但软件 CC/CV 判据失效。
- 结论：`enable=0` 必须继续保持；任何 PPS 启用前必须先统一电量计/电源子系统的电流符号契约（在 `mm8013` 驱动修正，或让 PPS 明确取符号并做联合验证），并取得本机电池规格/热边界与硬件保护配合证据。不能通过简单取绝对值掩盖。

## 5. 本轮结论与下一步条件

- 已核实的独立保护：PM8150B SMB5 的看门狗/过温/热降额/JEITA/step-charging 与 SMB1396 的 VIN OVLO/UVLO、DIV2 窗口、IREV/CFLY/VOUT/TEMP 硬件锁存；软件侧现有禁用、故障退出、回读确认和 teardown 重试逻辑。
- 未核实/缺失：实际 10 Ah 电芯型号/规格与热设计边界、保护板 CID/PTC 等独立硬件保护、参考 DTBO 3650 mAh 档是否适用于本机、PPS 直接启用后的净功率/温升/OVP 实测（需墙充头、仪表和专项授权）。
- 保持泵 `enable=0`，不启泵、不提压、不改保护阈值；本轮没有设备写入或刷入。
