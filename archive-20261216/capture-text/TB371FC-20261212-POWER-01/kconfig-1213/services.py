import subprocess, hashlib, gzip
from pathlib import Path
root=Path(__file__).resolve().parent
def query(cmd):
    return subprocess.check_output([r"D:/capture/TB371FC-JELLY-FIX/android-sdk/platform-tools/adb.exe","-s","TB371FC-UNIT-A","exec-out",cmd],timeout=10)
def identity():
    assert query('cat /proc/sys/kernel/random/boot_id').strip()==b"e6685a1e-6bb1-4990-ba84-d12f71deb861"
    assert query("getprop sys.boot_completed").strip()==b"1"
    assert gzip.decompress(query("cat /proc/config.gz"))==(root/"running.config").read_bytes()
identity()
commands=[
"getprop | grep -E '^\\[init[.]svc[.]' |grep -E 'camera|gatekeeper|finger|health|sensors|supplicant|power|usb|memtrack|thermal|restarting|cpustatsd|zygote|system_suspend'",
"getprop ro.boot.slot_suffix; getprop sys.boot_completed; getprop ro.build.version.sdk; getprop ro.product.first_api_level; getprop ro.vendor.api_level; getprop ro.board.api_level; getprop ro.crypto.state; getprop ro.crypto.type; getprop ro.virtual_ab.enabled",
"getprop ro.boot.bootreason; getprop ro.boot.verifiedbootstate",
"ps -A -o NAME |grep -E 'camera|gatekeeper|health|sensors|supplicant|power|usb|memtrack|thermal'",
"cat /proc/mounts | awk '$2==\"/data\" || $2==\"/vendor\" || $2==\"/metadata\" || $2==\"/postinstall\" || $2==\"/\"{ print $1,$2,$3 }'",
"cmd package list features |grep -Ei 'camera|bluetooth|android.hardware.usb|fingerprint|microphone|sensor|vulkan|nfc|wifi' ",
"dumpsys media.camera | grep -E 'Number of camera devices|Number of normal camera devices|Number of public camera devices' |head -6",
"dumpsys display | grep -E 'mActiveModeId|mActiveSfDisplayMode|mDisplayState=' |cut -c1-110|head -5",
"sha256sum /vendor/etc/vintf/manifest.xml /vendor/etc/vintf/manifest/*.xml", "cat /proc/uptime"
]
with (root/"services.txt").open("xb") as f:
    for cmd in commands:
        f.write(b'\n$ '+cmd.encode()+b'\n'+query(cmd)+b'\n')
identity()