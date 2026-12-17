# -*- coding: utf-8 -*-
from pathlib import Path
ROOT = Path(r"<HOST-HOME>\Documents\Codex\2026-11-28\new-chat-4\work\offline\wt-review\research\hardware-vibrator")

def w(rel, text):
    p = ROOT / rel
    if not text.endswith("\n"):
        text += "\n"
    p.write_text(text, encoding="utf-8", newline="\n")
    print("WROTE", rel, p.stat().st_size)

w("COLLECT.md", r'''# 缺的真机采集项（振动器）

时间：2026-12-02 18:08（Asia/Shanghai，UTC+8）。  
只读已有材料无法回答的问题，列在这里。由主执行端在不打断其它试验的前提下采集。不要猜。

## 必须采集（判定“硬件真的振动了”）

1. **人工确认**：按 `VERIFY.sh buzz` 发一次 400 ms 左右的短脉冲（不要用 20 ms）。实验员把手放在平板上，填写 `HUMAN-CONFIRM.txt`：是否真的短振了一下、手感位置。没有这一条，任何命令返回码都不能算成功。
2. **停振确认**：脉冲结束后执行 `VERIFY.sh stop`，确认不再振动。
3. **内核观测（与人工同时）**：
   - `dmesg` 是否出现 `qti-haptics` 注册、play/on、报错、短路中断 `hap-sc-irq`
   - `/sys/class/input/input*/name` 是否有 `qti-haptics`，以及对应 event 节点
   - 若存在 LED/sysfs 后端：`/sys/class/leds/vibrator/*` 或其它 `*haptic*` 路径在 buzz 前后的值
4. **HAL 观测**：`logcat -s vendor.qti.vibrator` 在 buzz 期间的 on/off/complete 与错误。注意：只有 complete **不算**硬件成功。
5. **HAL 打开了什么**：对 `vendor.qti.hardware.vibrator.service` 做一次 `ls -l /proc/<pid>/fd` 或等效记录（buzz 当时）。这是为了分辨它走 input FF 还是某个 sysfs。当前离线没有这份清单。

## 强烈建议（用来分清 H1 / H2）

6. **电流或电源**：若有 USB 功率计或可安全读的 PMIC 电流，在 400 ms 脉冲窗口记录电流变化。4.19 或 6.18 补丁后都可以做。没有电流也能靠人工手感判定，但若“人感觉不到、HAL 又 complete”，电流是区分“空转”和“驱动力不够”的关键。
7. **boost GPIO 电平**：PM8150B GPIO5（`vdd_hap_boost`）在 on 前后的值。不要为了读 GPIO 去改 pinctrl 到危险状态。
8. **getprop**：`ro.vendor.config.lgsi.not_support_vibrator` 在 test-156 运行系统上的实际值，以及 Settings 里是否有振动开关。
9. **dumpsys vibrator** 全文。
10. 对比：若方便，在 **4.19 一阶段或原厂系统**（不破坏 Fastboot 回退、不与当前试验抢机）用同一套 `VERIFY.sh buzz` 看原厂是否本来就能抖。这能直接帮助接受或拒绝 H2。若不能安排，就在 H1 补丁后的 6.18 上做人工验收，不要拖延。

## 不必采、也不要做的

- 不要为了振动去关 watchdog、写 UFS、改 FRP、绕 IOMMU
- 不要去掉 `mem=4608M`
- 不要全盘扫描、不要把整份 logcat 再上传一份到盒子
- 不要在合入 DT+驱动之前把“再试一次 20 ms UI 触感”当成新证据
''')

w("CODEX-HANDOFF.md", r'''# 给主执行端 / Codex 的交接（振动器）

离线研究只出方案和候选补丁，不上机、不刷机、不与正在进行的真机试验抢设备。是否把本目录提交进仓库由 Tibo 决定；本轮没有 git commit / push。

写入时间：2026-12-02 18:08（Asia/Shanghai，UTC+8）。  
审查树 HEAD：`8f48f0aa52045b3bf647cfa6a80cf779d55e0e05`（`review/offline-round1`）。  
参考树：`TB371FC-ack-postboot` @ `f6666c432ce10e6469ff8ca31516cefee609af94`。  
当前成功基线：test-156 桌面 + 亮度 + 用户确认触控可用，`mem=4608M`。

## 禁止事项

- 不要移除 `mem=4608M`。
- 不要改触控、背光实现，不要覆盖 test-155/156 镜像或 panel-follower。
- 不要从其它 870 机（pipa/elish 等）抄 GPIO、供电或时钟。本机 boost 使能脚是 **PM8150B GPIO5**，参数只许来自 `port-dtbo.2.dts`。
- 不要重写 vibrator HAL，不要伪造 VINTF / 测试结果。
- 不要把“`vendor.qti.vibrator` running”或 HAL `Notifying on complete` 写成已经振动。
- 不要关硬件 watchdog，不要破坏 Fastboot 回退，不要写 UFS/FRP，不要绕 IOMMU。
- 不要改 `ACK-KNOWLEDGE.md` 和其它 `research/hardware-*` 目录。
- 不要 force-push，不要把本目录自行合并进 main。
- 不要使用 `D:\capture\ack-61865-build\artifacts\` 里 SHA 为 `d62ede5f…` 的 Image 当基线。

## 现状（执行端先读完再动手）

1. 硬件类型：PM8150B 片内 SPMI haptics + LRA，不是独立 IC，也不是 GPIO/PWM 马达。实机 dtbo 是 idx=2。
2. 4.19 一阶段已经用 `CONFIG_INPUT_QTI_HAPTICS=y` 注册 `qti-haptics`（先 `EPROBE_DEFER`，再挂上 boost 调节器）。
3. test-156 的 6.18 `board.dtb` 没有这些节点；ACK 6.18.65 没有 `qti-haptics.c`。用户态 HAL 已启动，并对桌面点击发出过 20/30 ms on。物理振动未验证。
4. 主假设是 H1（E3）：缺 DT + 缺驱动。H2（物理未贴装）不能排除，要用人工手感（最好再加电流）判别。详见 `ROOT-CAUSE.md`。

## 上机顺序

### 若当前仍是未改过的 test-156（推荐先采一次基线）

1. 确认 `/proc/cmdline` 含 `mem=4608M`，内核是 `6.18.65-tb371fc-android16-firststage`。
2. `VERIFY.sh snapshot`：留下 input/sysfs/getprop/dumpsys/fd 清单。这时预期看不到 `qti-haptics`。
3. 可选：`VERIFY.sh buzz` 一次。若人感觉不到，把“HAL 可能 complete、但无内核设备、无手感”记下来。这是基线，不是失败惩罚。立即 `stop`。

### 然后才编新包（不要覆盖黄金镜像）

4. 定位生成 test-156 `board.dtb` 的 firststage DTS（不要猜文件名），挂上 `PATCHSET/tb371fc-pm8150b-haptics.dtsi`，修正 `&spmi_bus` label。
5. 按 `PATCHSET/0002-PORT-qti-haptics.md` 从 `/root/ms/src` @ `37303f0c5d83217c29a4bc0d8c689cd9e174af51` 移植 `qti-haptics.c`，打开 `CONFIG_INPUT_QTI_HAPTICS=y`。
6. `BUILD.sh` 先默认 dry-run。真正编译必须 `--execute --tag=<新tag>`，tag 不得含 test-155/156。cmdline 保留 `mem=4608M`。
7. 离线：IKCONFIG 出现该符号；`dtc` / 尽量 `dtbs_check`；本轮研究副本 **没有交叉编译通过**，这一步由你补上并如实记录。
8. 新包上机后再 `VERIFY.sh snapshot`：应当出现 `input: qti-haptics`，boost 调节器被 link。若仍 `parse device-tree failed` 且不再 defer 成功，先查 vdd-supply / 中断父节点 / pinctrl，不要马上改 HAL。
9. `VERIFY.sh buzz`（约 400 ms）+ 人工填写 `HUMAN-CONFIRM.txt`。成功 = 人感觉到短振 + 内核 play/on 证据。只有 HAL complete = 未通过（可能支持 H2 或接口空转）。
10. 失败则 `VERIFY.sh stop`，按 `ROLLBACK.md` 整包回到 test-156。

## 补丁状态

| 项 | 状态 |
|---|---|
| `PATCHSET/tb371fc-pm8150b-haptics.dtsi` | 静态检查通过（WSL dtc 1.7.0 编译包装 dts 成功，包装树有一条无关的 unit-address 警告）/ 未测试 / **没有编译通过**（未编进 firststage Image/dtb）/ 真机待验收 |
| 移植 `qti-haptics.c` | 仅说明，**没有编译通过** / 未测试 / 真机待验收 |

## 参考路径

- 方案目录：`work/offline/wt-review/research/hardware-vibrator/`
- 证据：`EVIDENCE.md`、`ROOT-CAUSE.md`、`COLLECT.md`
- 构建：`BUILD.sh`（默认不编译；`--dtc` 可复跑语法检查）
- 验收：`VERIFY.sh`
- 回滚：`ROLLBACK.md`，优先整包回到 test-156
''')
print("handoff+collect done")
