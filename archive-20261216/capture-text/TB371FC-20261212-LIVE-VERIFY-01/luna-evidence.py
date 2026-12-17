#!/usr/bin/env python3
"""Read only the app's UID counters and primary output evidence on TB371FC."""
import re
import subprocess
import sys

adb = [sys.argv[1], "-s", "TB371FC-UNIT-A", "shell"]
def shell(command):
    return subprocess.check_output(adb + [command], timeout=12, text=True, encoding="utf-8").strip()

name = "com.luna.music"
identity = shell("pm list packages -U " + name)
uid = int(re.fullmatch(r"package:com\.luna\.music uid:(\d+)", identity)[1])
print("uptime", shell("cat /proc/uptime"), "uid", uid)
print(shell("bpftool map lookup pinned /sys/fs/bpf/netd_shared/map_netd_app_uid_stats_map key hex "
            + uid.to_bytes(4,"little").hex(" ")))
for line in shell("dumpsys media_session").splitlines():
    if "package=" + name in line or "state=PlaybackState" in line:
        print(line[:132])
for line in shell("dumpsys media.audio_flinger").splitlines():
    if any(s in line for s in ["Output thread", "Standby:", "Frames written:", "Sample rate:", str(uid)+" "]):
        print(line[:196])
print(shell("cat /proc/asound/card0/pcm0p/sub0/status /proc/asound/card0/pcm0p/sub0/hw_params"))
print(shell("tinymix -D 0 'PRIMARY_TDM_RX_0 Audio Mixer MultiMedia1'"))

