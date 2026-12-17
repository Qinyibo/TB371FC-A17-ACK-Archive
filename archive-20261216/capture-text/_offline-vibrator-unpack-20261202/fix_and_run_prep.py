from pathlib import Path
p = Path(r"<HOST-HOME>\Documents\Codex\2026-11-28\new-chat-4\work\offline\wt-review\research\hardware-vibrator\PATCHSET\dtc-syntax-wrapper.dts")
t = p.read_text(encoding="utf-8")
t = t.replace('#include "tb371fc-pm8150b-haptics.dtsi"', '/include/ "tb371fc-pm8150b-haptics.dtsi"')
if not t.endswith("\n"):
    t += "\n"
p.write_text(t, encoding="utf-8", newline="\n")
print("wrapper tail:", repr(t[-120:]))
sh = Path(r"D:\capture\_offline-vibrator-unpack-20261202\run-dtc.sh")
sh.write_text(
    "#!/bin/bash\n"
    "set -eu\n"
    "DIR=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/offline/wt-review/research/hardware-vibrator/PATCHSET\n"
    "cd \"$DIR\"\n"
    "rm -f /tmp/tb371fc-haptics-syntax.dtb\n"
    "if dtc -@ -I dts -O dtb -o /tmp/tb371fc-haptics-syntax.dtb dtc-syntax-wrapper.dts > dtc-syntax-check.log 2>&1; then\n"
    "  echo DTC_OK\n"
    "  ls -l /tmp/tb371fc-haptics-syntax.dtb >> dtc-syntax-check.log\n"
    "  cat dtc-syntax-check.log\n"
    "else\n"
    "  echo DTC_FAIL\n"
    "  cat dtc-syntax-check.log\n"
    "  exit 1\n"
    "fi\n",
    encoding="utf-8",
    newline="\n",
)
print("prep ok")
