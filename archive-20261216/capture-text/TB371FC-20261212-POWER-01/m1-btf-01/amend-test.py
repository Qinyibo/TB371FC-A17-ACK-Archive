from pathlib import Path
import shutil
import sys
tools=Path(sys.argv[1])/'tools'
migration=tools.parent/'migration/README.md'
src=Path(__file__).resolve().parent
def change(path,old,new):
    raw=path.read_text()
    if raw.count(old)!=1:
        raise SystemExit(str(path)+' input mismatch')
    path.write_text(raw.replace(old,new))
change(src/'verify-cpustats.sh','test "$(getprop init.svc.cpustatsd)" = running','state=$(getprop init.svc.cpustatsd)\necho "init.svc.cpustatsd=$state"\ntest "$state" = running')
for name in ('cpustats-progress.c','verify-cpustats.sh'):
    dst=tools/name
    if dst.exists():raise SystemExit(f'collision: {dst}')
    shutil.copyfile(src/name,dst)
check=tools/'verify_tb371fc.sh'
change(check,'per_mgr|per_proxy|cpustatsd|','per_mgr|per_proxy|')
change(check,"'retired service declarations'", """'retired service declarations'
reject props '\\[init\\.svc\\.vendor\\.cpustatsd\\]' 'vendor CPU stats retired'
if ANDROID_SERIAL="$serial" ADB="$bridge" bash "$(dirname "$0")/verify-cpustats.sh" \\
        "${CPU_STATS_PROBE:?build cpustats-progress.c for Android arm64}" > "$log/cpustats" 2>&1; then
    record 'PASS stable AOSP cpustatsd and 8 active ring buffers'
else
    fail 'native CPU statistics unavailable (see cpustats)'
fi""")
change(migration,'audited vendor. Reject all eight service names at runtime.',"""audited vendor. Reject vendor/ODM CPU stats entries, but require the
platform service from /system/bin/cpustatsd. Run on a fully booted device.
The read-only probe observes both positions of each of the eight ring
buffers without consuming data and checks that the same process survives
a 60 s observation. Build the probe outside the source checkout.

```sh
export CPU_STATS_PROBE="$PWD/cpustats-progress"
"$NDK_BIN/aarch64-linux-android36-clang" -std=gnu11 -O2 -Wall -Wextra -Werror \\
    "$DEVICE_DIR/tools/cpustats-progress.c" -o "$CPU_STATS_PROBE"
bash "$DEVICE_DIR/tools/verify-cpustats.sh" "$CPU_STATS_PROBE"
```""")
