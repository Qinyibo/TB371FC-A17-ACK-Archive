import re
import subprocess
import time
from pathlib import Path

root = Path("D:/capture/test-175-ack-usb-stream-sha")
aux = root.with_name(root.name + "-live-aux")
end = time.monotonic() + 395
while time.monotonic() < end:
    status = (aux / "boot-qualification-5038.txt").read_text(encoding="utf-8") if (aux / "boot-qualification-5038.txt").is_file() else ""
    if "sys.boot_completed=1" in status and "1073741824" in status:
        break
    time.sleep(1)
else:
    raise SystemExit("Waiting for the 175 Android snapshot timed out")
boot_id = re.search(r"(?m)^authenticated Android boot\n([0-9a-f-]{36})$", status)[1]
probe = (f'test "$(cat /proc/sys/kernel/random/boot_id)" = {boot_id} || exit 3\n').encode() + (root / "board-readonly.sh").read_bytes()
cmd = ["E:/android-sdk/platform-tools/adb.exe", "-P", "5038", "-s", "TB371FC-LINUX618-DIAG", "shell", "-T", "sh", "-s"]
result = subprocess.run(cmd, input=probe, capture_output=True, timeout=22)
(aux / "board-readonly.txt").write_bytes(result.stdout + result.stderr)
print(result.stdout.decode(errors="replace"), end="")
if result.returncode:
    raise SystemExit(result.returncode)

