# -*- coding: utf-8 -*-
from pathlib import Path
ROOT = Path(r"<HOST-HOME>\Documents\Codex\2026-11-28\new-chat-4\work\offline\wt-review\research\hardware-vibrator")
ROOT.mkdir(parents=True, exist_ok=True)
(ROOT / "PATCHSET").mkdir(exist_ok=True)

def w(rel, text):
    p = ROOT / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    if not text.endswith("\n"):
        text += "\n"
    p.write_text(text, encoding="utf-8", newline="\n")
    print("WROTE", p, "bytes", p.stat().st_size)

README = r'''# 研究线：TB371FC 振动器 / 触觉（haptics）离线盘点

离线只读盘点。撰写时间：2026-12-02 18:04（Asia/Shanghai，UTC+8）。  
本目录只服务振动器线。不改触控、背光、`mem=4608M`，不覆盖 test-155/156，不操作平板，不 commit / push。是否提交由 Tibo 决定。

## 当前成功基线（当场核对）

不要用旧冻结点。当前成功基线是已经进入真实 LineageOS 23 桌面、`mem=4608M`、背光已修、用户于 2026-12-02 17:06（Asia/Shanghai）确认触控可用的那一套载荷。

| 项 | 值 |
|---|---|
| 仓库 | https://github.com/Qinyibo/TB371FC-Kernel-Evolution.git |
| 工作树 | `<HOST-HOME>\Documents\Codex\2026-11-28\new-chat-4\work\offline\wt-review` |
| 分支 | `review/offline-round1`（跟踪 `origin/review/offline-round1`） |
| HEAD | `8f48f0aa52045b3bf647cfa6a80cf779d55e0e05`（`docs: confirm test-156 touch works after user verification`） |
| 成功轮次 | test-156（用户 17:06 确认触控） |
| recovery 镜像 | `D:\capture\test-156-touch-panel-follower-img\tb371fc-android16-firststage.img` |
| recovery SHA-256 | `056c54869d71da561412cfe613db8495902cd9dd1468df887c4b9f2cfb3ae9e2`（本轮自行哈希复核） |
| 采集目录 | `D:\capture\test-156-touch-panel-follower\`（只读已有日志，未操作设备） |
| 二阶段内核 | `6.18.65-tb371fc-android16-firststage` |
| 二阶段 Image SHA-256 | `1e786e51cc0d3db401b5087b88950382b13e01e4af15119840477e13bfe8abd1`（本轮从 recovery ramdisk 的 `payload/Image` 解包复核） |
| 二阶段 board.dtb SHA-256 | `23fe4d8106cf28c2a5a2db8779a005ab5dfb4df1a743b53bae46254b97e6610c`（同上，`payload/board.dtb`） |
| 命令行关键项 | 必须保留 `mem=4608M`（完整串见 EVIDENCE.md） |

同级参考树不在 `work\offline\TB371FC-ack-postboot`，实际在：

`<HOST-HOME>\Documents\Codex\2026-11-28\new-chat-4\work\TB371FC-ack-postboot`（`exp/ack-postboot-bringup` @ `f6666c432ce10e6469ff8ca31516cefee609af94`）。本轮只读。

警告：`D:\capture\ack-61865-build\artifacts\Image-6.18.65-tb371fc-android16-firststage` 的 SHA-256 为 `d62ede5f63928fccd514b48819a0881d34318ffd12b60469e8de31b62af2e47a`，**与 test-156 Image 不同**，不能当基线内核或模块包。

## 一句话结论

TB371FC 的触觉硬件（原厂 DT 与 4.19 一阶段日志）是 **PM8150B 片内 SPMI haptics 外设驱动 LRA**，不是独立 I2C haptic IC，也不是简单的 GPIO/PWM 马达。实机 dtbo 为 `dtbo_idx=2`。

当前 test-156 桌面基线上，**Android 振动 HAL 已经起来，并且在桌面交互时发出了短促 `on` 请求；这不等于平板已经振动，也不等于 6.18 内核已经接管马达。** 二阶段 `board.dtb` 里没有 PM8150B SID 2/3 和 `qcom,haptics@c000`；ACK 6.18.65 源码树没有 `qti-haptics.c` / `CONFIG_INPUT_QTI_HAPTICS`。6.18 的 kmsg 只枚举到触控 input，没有 `qti-haptics`。一阶段 4.19 则成功注册了 `input: qti-haptics`。

本轮**没有交叉编译通过**，也没有真机振动验收。不得把服务状态或 HAL 返回码当成“已经振动”。

## 硬件类型判断

| 类型 | 判断 | 证据等级 |
|---|---|---|
| 独立 haptic IC（AW869x / CS40L / DRV26xx 等） | **排除**（在原厂 DTBO / 供体属性 / 已有日志中未见对应 compatible 或 I2C 节点） | 高（E3，缺席证据） |
| 纯 GPIO 或 PWM 马达 | **排除**（没有 `gpio-vibrator` / `pwm-vibrator` 节点；PM8150B 的 PWM 在同一 SID 上是 `hr_led*`，不是马达） | 高（E3） |
| PM8150B SPMI `qcom,haptics` + LRA | **成立**（原厂 `port-dtbo.2.dts` 节点完整，且 4.19 一阶段用 `CONFIG_INPUT_QTI_HAPTICS=y` 探测成功） | 高（E3） |
| 物理 LRA 已焊接且能发出可感知振动 | **未证实** | 最多 E1–E2；缺人工确认与电流 |

实机 dtbo.2 关键参数（不要误用 dtbo.0）：`qcom,actuator-type = "lra"`，`qcom,vmax-mv = 1697`（`0x6a1`），`qcom,play-rate-us = 5882`（`0x16fa`，约 170 Hz），`vdd-supply` 接到已启用的 `vdd_hap_boost`（PM8150B GPIO5，`status = "ok"`）。

## 当前桌面基线实际状态

| 层 | 状态（test-156 二阶段 6.18） |
|---|---|
| 设备树 | `payload/board.dtb` 仅有 `spmi@c440000` + `pmic@0`（PM8150）+ `pon@800`。无 `pm8150b`、无 `qcom,haptics`、无 `vdd_hap_boost`（对本文件做了字节搜索，字符串计数为 0） |
| 内核驱动 | IKCONFIG 无 `CONFIG_INPUT_QTI_HAPTICS`；`CONFIG_INPUT_PM8XXX_VIBRATOR=m` 是另一种旧外设，且 initramfs 未打包该模块。ACK 6.18 源码 `drivers/input/misc/` 无 `qti-haptics.c` |
| 运行时 input / sysfs | 6.18 `kernel-kmsg.txt` 只有 `NVTCapacitiveTouchScreen`（input0/input1），无 `qti-haptics`。本轮日志里没有一份 sysfs 清单，不能编造 `/sys/class/leds/vibrator` 是否存在 |
| Android HAL / VINTF | `vendor.qti.hardware.vibrator.service` 已解析并启动（pid 871）。设备 VINTF 有 `android.hardware.vibrator.IVibrator/default`（AIDL），**没有** `IVibratorManager/default`。`VibratorManagerService` 已初始化。能力值 `capabilities: 1`（仅 `ON_CALLBACK`）。SystemUI 报 `LOW_TICK` / `SPIN` primitive 不受支持 |
| “已经振动了吗” | **不能下这个结论。** HAL 在 07:58–07:59 对桌面返回/点击发出 8 次 `on`（6×20 ms effect 0，2×30 ms effect 5）并打印 `Notifying on complete`；没有对应的 6.18 内核 haptics 日志，也没有人确认平板真的抖了一下 |

## 最小候选与状态（如实）

| 项 | 状态 |
|---|---|
| `PATCHSET/tb371fc-pm8150b-haptics.dtsi`（从本机 `port-dtbo.2.dts` 抽出的最小 DT：SID2 GPIO + SID3 haptics + boost 固定调节器） | **静态检查通过**（本轮用 WSL `dtc` 1.7.0 对包装测试 dts 做了语法编译）/ **未测试** / **没有编译通过**（未编进 firststage Image/dtb）/ **真机待验收** |
| 移植 4.19 `qti-haptics.c`（`CONFIG_INPUT_QTI_HAPTICS`） | 只给移植说明，**不是**一份已完成的驱动补丁。源文件在 `/root/ms/src/drivers/input/misc/qti-haptics.c`，树 SHA `37303f0c5d83217c29a4bc0d8c689cd9e174af51`。**没有编译通过** |
| 重写驱动或改 HAL/VINTF | **不做**。HAL 已就位；缺的是 6.18 内核 DT + QTI haptics 驱动 |
| 本轮交叉编译 / modpost / vermagic / dtbs_check | **未做**（见 EVIDENCE.md 第 8 节） |

## 文档

- `EVIDENCE.md`：基线核验、原厂 DT、4.19/6.18 对照、HAL、故障树
- `ROOT-CAUSE.md`：假设与支持/反证（离线最高 E3，不自称根因已证实）
- `PATCHSET/`：DT 片段、移植说明、状态
- `BUILD.sh`：默认只打印计划，不编译、不覆盖黄金镜像
- `VERIFY.sh`：含一次短促、可回退的振动命令，以及如何确认**硬件真的动了**
- `ROLLBACK.md`
- `CODEX-HANDOFF.md`
- `COLLECT.md`：缺的真机采集项
'''
w("README.md", README)
print("README done")
