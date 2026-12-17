# -*- coding: utf-8 -*-
from pathlib import Path
ROOT = Path(r"<HOST-HOME>\Documents\Codex\2026-11-28\new-chat-4\work\offline\wt-review\research\hardware-vibrator")

def w(rel, text):
    p = ROOT / rel
    if not text.endswith("\n"):
        text += "\n"
    p.write_text(text, encoding="utf-8", newline="\n")
    print("WROTE", rel, p.stat().st_size)

w("BUILD.sh", r'''#!/usr/bin/env bash
# BUILD.sh — 振动器线后续主执行端使用。本轮离线研究不得编译镜像、不得刷机。
# 所有时间按 Asia/Shanghai 理解。禁止覆盖 test-155/156 成功基线镜像。
set -euo pipefail

echo "=== TB371FC vibrator / haptics 构建准备（不得覆盖成功基线）==="
echo "本脚本默认只做检查并打印计划；真正编译需要显式传入 --execute，且仍禁止覆盖黄金镜像。"

GOLD_RECOVERY_SHA=056c54869d71da561412cfe613db8495902cd9dd1468df887c4b9f2cfb3ae9e2
GOLD_IMAGE_SHA=1e786e51cc0d3db401b5087b88950382b13e01e4af15119840477e13bfe8abd1
GOLD_DTB_SHA=23fe4d8106cf28c2a5a2db8779a005ab5dfb4df1a743b53bae46254b97e6610c
GOLD_RECOVERY_IMG=${GOLD_RECOVERY_IMG:-/mnt/d/capture/test-156-touch-panel-follower-img/tb371fc-android16-firststage.img}
FORBIDDEN_ARTIFACT_IMAGE_SHA=d62ede5f63928fccd514b48819a0881d34318ffd12b60469e8de31b62af2e47a

HERE=$(cd "$(dirname "$0")" && pwd)

usage() {
  cat <<'EOF'
用法:
  BUILD.sh                  只打印检查清单，不编译
  BUILD.sh --dtc            对 PATCHSET 包装 dts 做 dtc 语法编译（不编内核）
  BUILD.sh --execute --tag=<新tag>
                            预留给主执行端接线；本仓库研究副本不会自动开编、不会调用 fastboot
EOF
}

EXECUTE=0
DO_DTC=0
NEW_TAG=${NEW_TAG:-}
for arg in "$@"; do
  case "$arg" in
    --execute) EXECUTE=1 ;;
    --dtc) DO_DTC=1 ;;
    --tag=*) NEW_TAG=${arg#--tag=} ;;
    --help|-h) usage; exit 0 ;;
  esac
done

echo "黄金 recovery SHA-256: $GOLD_RECOVERY_SHA"
echo "黄金 Image SHA-256:    $GOLD_IMAGE_SHA"
echo "黄金 board.dtb SHA:    $GOLD_DTB_SHA"
echo "禁止当基线的 artifacts Image SHA-256: $FORBIDDEN_ARTIFACT_IMAGE_SHA"

if [[ "$DO_DTC" -eq 1 ]]; then
  if ! command -v dtc >/dev/null 2>&1; then
    echo "错误: 找不到 dtc" >&2
    exit 1
  fi
  echo "dtc $(dtc --version 2>/dev/null | head -n 1 || true)"
  dtc -@ -I dts -O dtb -o /tmp/tb371fc-haptics-syntax.dtb \
    "$HERE/PATCHSET/dtc-syntax-wrapper.dts" \
    > "$HERE/PATCHSET/dtc-syntax-check.log" 2>&1 || {
      echo "dtc 失败，见 PATCHSET/dtc-syntax-check.log" >&2
      cat "$HERE/PATCHSET/dtc-syntax-check.log" >&2
      exit 1
    }
  echo "dtc 语法检查完成（包装 dts，不是板级 DTB）。日志: PATCHSET/dtc-syntax-check.log"
  exit 0
fi

cat <<'PLAN'
计划步骤（执行端在现有 ACK 树中完成，禁止新 clone、禁止 push、禁止覆盖黄金镜像）：
  1) 核对当前成功基线镜像未被改写（对照上面三枚黄金 SHA）。
  2) 定位生成 test-156 board.dtb 的 firststage DTS（不要猜路径），
     include PATCHSET/tb371fc-pm8150b-haptics.dtsi，并把 &spmi_bus
     改成该 dts 里 spmi@c440000 的真实 label。
     GPIO/供电/波形只许来自本机 port-dtbo.2.dts，禁止从其它 870 板抄。
  3) 按 PATCHSET/0002-PORT-qti-haptics.md，从
     /root/ms/src @ 37303f0c5d83217c29a4bc0d8c689cd9e174af51
     移植 drivers/input/misc/qti-haptics.c，打开 CONFIG_INPUT_QTI_HAPTICS=y。
     不要用 CONFIG_INPUT_PM8XXX_VIBRATOR 冒充。不要重写 HAL。
  4) 用与将要打包的 Image 同一次构建产出新 board.dtb。不要使用
     SHA 为 d62ede5f… 的旧 artifacts。
  5) 打全新 tag 的 recovery（新目录、新文件名），cmdline 必须保留 mem=4608M。
  6) 先离线核对 IKCONFIG / dtc /（如做成模块）modpost+vermagic，再按 VERIFY.sh 上机。
  7) 不要改触控、背光实现，不要覆盖 test-155/156。
PLAN

if [[ "$EXECUTE" -eq 0 ]]; then
  echo "未指定 --execute，停止（本轮研究就是这种模式）。可用 --dtc 复跑语法检查。"
  exit 0
fi

if [[ -z "$NEW_TAG" ]]; then
  echo "错误: --execute 必须同时提供 --tag=<新tag>，例如 test-NNN-haptics-firststage" >&2
  exit 1
fi
if [[ "$NEW_TAG" == *test-155* || "$NEW_TAG" == *test-156* ]]; then
  echo "错误: 新 tag 不得包含 test-155/test-156，以免覆盖成功基线" >&2
  exit 1
fi

echo "EXECUTE 模式需要主执行端把具体编译/打包命令接到这里。"
echo "本仓库研究副本不内置刷机，也不调用 fastboot。"
echo "新 tag=$NEW_TAG 。在接线之前先退出，以免误编译。"
exit 2
''')

w("VERIFY.sh", r'''#!/usr/bin/env bash
# VERIFY.sh — 振动器验收。服务起来或命令返回 0 都不算成功。
# 必须有人确认“平板确实短振一下”，并留下内核/HAL/sysfs 观测。
# 所有时间按 Asia/Shanghai 理解。不要覆盖 test-155/156，不要关 watchdog，不要写 UFS。
set -euo pipefail

HERE=$(cd "$(dirname "$0")" && pwd)
OUT=${OUT:-$PWD/vibrator-verify-$(date +%Y%m%d-%H%M%S)}
DURATION_MS=${DURATION_MS:-400}
ADB=${ADB:-adb}

usage() {
  cat <<'EOF'
用法:
  VERIFY.sh snapshot     只采集，不发振动命令
  VERIFY.sh buzz         一次短促、可回退的振动（默认 400ms，可用 DURATION_MS 改）
  VERIFY.sh stop         立即停振
  VERIFY.sh --help

成功标准见脚本末尾与 CODEX-HANDOFF.md。默认 400ms 是为了让人能感觉到；
不要用 test-156 日志里那种 20ms UI 触感当作验收脉冲。
EOF
}

mkdir -p "$OUT"

log() { printf '%s %s\n' "$(date '+%F %T')" "$*" | tee -a "$OUT/verify.log"; }

adb_sh() {
  "$ADB" shell "$@"
}

dump_snapshot() {
  local tag=$1
  local d="$OUT/$tag"
  mkdir -p "$d"
  log "snapshot $tag -> $d"
  {
    echo "=== uname / cmdline ==="
    adb_sh uname -a || true
    adb_sh cat /proc/version || true
    adb_sh cat /proc/cmdline || true
    echo "=== getprop vibrator / lgsi ==="
    adb_sh getprop | grep -iE 'vibrator|haptic|lgsi.not_support' || true
    echo "=== service / pid ==="
    adb_sh getprop init.svc.vendor.qti.vibrator || true
    adb_sh pidof vendor.qti.hardware.vibrator.service || true
    adb_sh ps -A | grep -i vibrator || true
    echo "=== input / leds / sysfs candidates ==="
    adb_sh ls -l /sys/class/input || true
    adb_sh sh -c 'grep -H . /sys/class/input/input*/name' || true
    adb_sh ls -ld /sys/class/leds/vibrator /sys/class/timed_output/vibrator /sys/class/qcom-haptics /sys/class/qti-haptics 2>&1 || true
    adb_sh find /sys -iname '*haptic*' -o -iname '*vibra*' 2>/dev/null | head -n 80 || true
    echo "=== dmesg haptics ==="
    adb_sh dmesg | grep -iE 'haptic|vibrator|qti-haptics|pm8150b' || true
    echo "=== dumpsys vibrator ==="
    adb_sh dumpsys vibrator || true
    echo "=== cmd vibrator* help ==="
    adb_sh cmd vibrator -h 2>&1 || true
    adb_sh cmd vibrator_manager -h 2>&1 || true
  } > "$d/snapshot.txt" 2>&1
}

stop_vib() {
  log "stop vibration (best-effort, try several interfaces)"
  adb_sh cmd vibrator_manager 0 off 2>/dev/null || true
  adb_sh cmd vibrator cancel 2>/dev/null || true
  adb_sh cmd vibrator vibrate 0 2>/dev/null || true
  # sysfs fallbacks; ignore missing nodes
  for p in /sys/class/leds/vibrator/activate \
           /sys/class/timed_output/vibrator/enable; do
    adb_sh sh -c "if [ -w $p ]; then echo 0 > $p; fi" 2>/dev/null || true
  done
}

choose_buzz_cmd() {
  # Print the command we will use. Prefer Android cmd, then sysfs, then FF is left as collect-only.
  if adb_sh cmd vibrator_manager -h >/dev/null 2>&1; then
    echo "manager"
    return
  fi
  if adb_sh cmd vibrator -h >/dev/null 2>&1; then
    echo "vibrator"
    return
  fi
  if adb_sh sh -c 'test -w /sys/class/leds/vibrator/duration -a -w /sys/class/leds/vibrator/activate'; then
    echo "leds"
    return
  fi
  echo "none"
}

buzz() {
  local kind
  kind=$(choose_buzz_cmd)
  log "buzz kind=$kind duration_ms=$DURATION_MS"
  if [[ "$DURATION_MS" -lt 100 || "$DURATION_MS" -gt 2000 ]]; then
    echo "拒绝: DURATION_MS 应在 100–2000 之间，避免过短无法感知或过长停不下" >&2
    exit 1
  fi

  echo "============================================================"
  echo "即将发出一次短促振动（${DURATION_MS} ms），随后自动停振。"
  echo "请把手放在平板上，回答：平板是否真的短振了一下？"
  echo "只看到命令返回 0、或 logcat 里有 Notifying on complete，一律不算成功。"
  echo "============================================================"

  dump_snapshot before-buzz
  # 清空一小段 logcat 标记
  adb_sh logcat -P "" >/dev/null 2>&1 || true
  local mark="TB371FC_VIB_BUZZ_$(date +%s)"
  log "mark=$mark"

  case "$kind" in
    manager)
      # Common Android 13+ interface; if this fails, operator should record the error and try cmd vibrator.
      adb_sh cmd vibrator_manager synced -w -f 1 0 oneshot "$DURATION_MS" || \
        adb_sh cmd vibrator_manager 0 on "$DURATION_MS" || \
        { log "cmd vibrator_manager 失败，见 snapshot"; }
      ;;
    vibrator)
      adb_sh cmd vibrator vibrate "$DURATION_MS" || \
        { log "cmd vibrator vibrate 失败"; }
      ;;
    leds)
      adb_sh sh -c "echo $DURATION_MS > /sys/class/leds/vibrator/duration && echo 1 > /sys/class/leds/vibrator/activate"
      ;;
    none)
      log "没有找到可用的振动命令接口。请先把 snapshot 交回，不要反复盲试。"
      dump_snapshot after-no-cmd
      exit 2
      ;;
  esac

  # 等待脉冲结束再额外保险停振
  sleep $(( (DURATION_MS + 199) / 1000 + 1 ))
  stop_vib
  adb_sh logcat -d -s vendor.qti.vibrator:D VibratorManagerService:V Vibrator:D | tee "$OUT/logcat-buzz.txt" || true
  dump_snapshot after-buzz

  cat <<EOF | tee "$OUT/HUMAN-CONFIRM.txt"
请在本文件写下人工确认（不要只粘贴返回码）：

- 时间（Asia/Shanghai）：
- 命令类型（manager/vibrator/leds）：$kind
- 计划时长：${DURATION_MS} ms
- 平板是否真的短振了一下？（是 / 否 / 不确定）：
- 手感位置（整板 / 某一角 / 听不到也感觉不到）：
- 若否：是否听到线圈声、是否发热、是否反复尝试：
- 观测到的内核行（qti-haptics / haptics play / 报错）：
- 若接了电流表：脉冲期间电流变化（mA）与接法：

判定规则：
  成功 = 人工“是” + 内核侧出现对应 play/on 证据（input FF 或驱动日志或寄存器/电流）。
  HAL 完成回调单独出现 = 未通过。
  停振：VERIFY.sh stop，或再发 duration 0。失败时不要留着长振。
EOF
  log "等待人工填写 $OUT/HUMAN-CONFIRM.txt ；脚本不会自动判成功。"
}

cmd=${1:-}
case "$cmd" in
  snapshot) dump_snapshot manual; log "done snapshot $OUT" ;;
  buzz) buzz ;;
  stop) stop_vib ;;
  --help|-h|"") usage; exit 0 ;;
  *) usage; exit 1 ;;
esac
''')

w("ROLLBACK.md", r'''# 回滚

时间：2026-12-02 18:08（Asia/Shanghai，UTC+8）。

## 立刻停振（不必回滚内核）

若验收时马达一直振：

```
VERIFY.sh stop
```

或在 adb 里尝试 `cmd vibrator_manager 0 off` / `cmd vibrator cancel` / 向已确认存在的 sysfs `activate` 或 `enable` 写 `0`。不要用重启当第一选择，以免和正在进行的其它试验纠缠。不要关硬件 watchdog。

## 内核 / DT 回滚（若已打新包）

优先整包回到 test-156 黄金镜像，不要手工“拆一半补丁”：

| 项 | 黄金值 |
|---|---|
| recovery 镜像 | `D:\capture\test-156-touch-panel-follower-img\tb371fc-android16-firststage.img` |
| recovery SHA-256 | `056c54869d71da561412cfe613db8495902cd9dd1468df887c4b9f2cfb3ae9e2` |
| Image SHA-256 | `1e786e51cc0d3db401b5087b88950382b13e01e4af15119840477e13bfe8abd1` |
| board.dtb SHA-256 | `23fe4d8106cf28c2a5a2db8779a005ab5dfb4df1a743b53bae46254b97e6610c` |

刷写（若发生）必须由主执行端在获得明确许可后进行，本目录脚本不调用 fastboot。新 tag 不得覆盖上述路径。回滚后核对这些 SHA，并确认 cmdline 仍含 `mem=4608M`，触控 / 背光未被改走。

不要用 `D:\capture\ack-61865-build\artifacts\` 里 SHA 为 `d62ede5f…` 的 Image 当回滚目标。

## 若只合入了 dtsi、尚未移植驱动

从 firststage DTS 去掉 `tb371fc-pm8150b-haptics.dtsi` 的 include，重编 **新 tag** 的 dtb。单独留下一个无人绑定的 `qcom,haptics` 节点，一般只会 probe 失败，但不应该把它留在成功基线里。

## 不要回滚的东西

- 不要为了“恢复振动前的状态”去改触控 / 背光补丁
- 不要去掉 `mem=4608M`
- 不要回滚或修改 `ACK-KNOWLEDGE.md`、其它 `research/hardware-*` 目录
''')

print("scripts+rollback done")
