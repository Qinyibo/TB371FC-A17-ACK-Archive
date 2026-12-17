set -euo pipefail
p=/mnt/d/capture/test-281-native-fast-persistent
w="$(mktemp -d /var/tmp/tb371fc-adsp-early.XXXXXX)"
d="$p/dot-adsp-earlyfw-8"
n="$p/dot-adsp-nativefw-7"
o="$p/dot-adsp-probe-6"
repo=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/TB371FC-ack156-qualification
mk=/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg/unpack_bootimg.py
gen=/var/tmp/tb371fc-222-fbe-quota.kgMWlt/usr/gen_init_cpio
test "$(sha256sum "$n/test-281-adsp-nativefw.img" | cut -d' ' -f1)" = 81648205790a873830439d3bf0e823236fc406ef7949bbc1064683e25c5f1740
python3 -B "$mk" --boot_img "$n/test-281-adsp-nativefw.img" --out "$w/old" > "$d/base-header.txt"
gzip -dc "$w/old/ramdisk" | cpio --quiet -i --to-stdout init > "$w/init.original"
python3 - "$w/init.original" "$w/init.early" "$o/pas-abi.json" <<'PY'
from pathlib import Path
import hashlib,json,re,sys
a,b,abi=map(Path,sys.argv[1:])
r=json.loads(abi.read_text())
assert len(r)==7 and r[-1]["module"]=="qcom_q6v5_pas" and not any(x['wrong'] for x in r)
for x in r:
    assert re.fullmatch(r"[a-z0-9_]+",x['module'])
    assert re.fullmatch(r"[a-z0-9_.-]+\.ko",x['file'])
src=a.read_text()
anchor="exec /bin/tb371fc-android-guard handoff"
assert src.count(anchor)==1 and 'qca6390' in src.lower()
parts=["""# TB371FC_ADSP_EARLY_PROBE: one bounded PAS-only experiment, no amps.
log 'TB371FC_ADSP_EARLY_PROBE begin'
adsp_probe_ok=1
if [ ! -r /lib/firmware/adsp.mdt ]; then
    log 'TB371FC_ADSP_EARLY_PROBE adsp.mdt absent'
    adsp_probe_ok=0
fi"""]
for x in r:
    name=x["module"]; fn=x["file"]
    parts.append(f"""if [ "$adsp_probe_ok" = 1 ] && ! "$bb" grep -q '^{name} ' /proc/modules; then
    if "$bb" timeout -s KILL 3 "$bb" insmod "/bin/tb371fc-adsp-probe/{fn}" 2>/dev/kmsg; then
        log 'TB371FC_ADSP_EARLY_MODULE {name} ok'
    else
        log 'TB371FC_ADSP_EARLY_MODULE {name} failed'
        adsp_probe_ok=0
    fi
fi""")
parts.append("""if [ "$adsp_probe_ok" = 1 ]; then
    adsp_probe_ticks=0
    while [ "$adsp_probe_ticks" -lt 5 ]; do
        for remote in /sys/class/remoteproc/remoteproc*; do
            [ -r "$remote/name" ] && [ -r "$remote/state" ] || continue
            read -r adsp_probe_name < "$remote/name" || continue
            [ "$adsp_probe_name" = adsp ] || continue
            read -r adsp_probe_state < "$remote/state" || continue
            log "TB371FC_ADSP_EARLY_STATE $adsp_probe_state"
            [ "$adsp_probe_state" != running ] || adsp_probe_ticks=5
        done
        [ "$adsp_probe_ticks" -lt 5 ] || break
        "$bb" sleep 1
        adsp_probe_ticks=$((adsp_probe_ticks+1))
    done
fi
log 'TB371FC_ADSP_EARLY_PROBE handing off'
""")
b.write_text(src.replace(anchor,chr(10).join(parts)+anchor))
PY
sh -n "$w/init.early"
diff -u "$w/init.original" "$w/init.early" > "$d/init-only.diff" || test "$?" -eq 1
args=()
for f in "$n"/payload/*.ko; do args+=(--replace "bin/tb371fc-adsp-probe/${f##*/}=$f"); done
test "${#args[@]}" -eq 14
python3 -B "$repo/tools/ack-workflow/repack-initramfs.py" "$w/old/ramdisk" "$gen" "$w/early.gz" --replace "init=$w/init.early" "${args[@]}" > "$d/ramdisk-build.log"
mkdir "$w/check" "$w/base"
gzip -dc "$w/early.gz" | (cd "$w/check"; cpio --quiet -idm --no-absolute-filenames)
gzip -dc "$w/old/ramdisk" | (cd "$w/base"; cpio --quiet -idm --no-absolute-filenames)
cmp "$w/check/init" "$w/init.early"
diff -qr --no-dereference --exclude=dev --exclude=init --exclude=tb371fc-adsp-probe "$w/base" "$w/check"
for rev in base check; do (cd "$w/$rev"; find dev \( -type c -o -type b \) -exec stat -c '%n %t:%T' {} + | sort) > "$w/$rev.devices"; done
cmp "$w/base.devices" "$w/check.devices"
for f in "$n"/payload/*.ko; do cmp "$f" "$w/check/bin/tb371fc-adsp-probe/${f##*/}"; done
(cd "$w/check/lib/firmware"; sha256sum -c "$o/firmware.sha256") > "$d/firmware-readback.txt"
sed 's/1346ca68f73ca231878100f24a6b1c24f232b3dbc773af6fe36abda257d90889/81648205790a873830439d3bf0e823236fc406ef7949bbc1064683e25c5f1740/' /mnt/d/capture/test-276-persistent-storage-preflight/pack-with-ramdisk.py > "$w/pack.py"
python3 -B "$w/pack.py" "$n/test-281-adsp-nativefw.img" "$w/early.gz" "$d/test-281-adsp-earlyfw-OFFLINE.img" | tee "$d/SHA256SUMS"
python3 -B "$mk" --boot_img "$d/test-281-adsp-earlyfw-OFFLINE.img" --out "$w/new" > "$d/new-header.txt"
cmp "$w/old/kernel" "$w/new/kernel"
cmp "$w/old/dtb" "$w/new/dtb"
