set -euo pipefail
r=/mnt/d/capture/test-281-native-fast-persistent
first="$r/dot-adsp-probe-6"
out="$r/dot-adsp-nativefw-7"
base="$first/test-281-adsp-pas-diagnostic.img"
repo=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/TB371FC-ack156-qualification
gen=/var/tmp/tb371fc-222-fbe-quota.kgMWlt/usr/gen_init_cpio
packer=/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg/unpack_bootimg.py
w="$(mktemp -d /var/tmp/tb371fc-adsp-nativefw.XXXXXX)"
test "$(sha256sum "$base" | cut -d' ' -f1)" = 36ba854d271f7ffee14068d70b9761ea756b1195e905342a8d857edcaf315de5
(cd "$first/payload"; sha256sum -c "$first/firmware.sha256") > "$out/firmware-check.log"
python3 -B "$packer" --boot_img "$base" --out "$w/old" > "$out/original-header.txt"
args=()
while read -r h n; do
  [[ "$n" =~ ^adsp\.(mdt|b[0-9][0-9])$ ]]
  args+=(--replace "lib/firmware/$n=$first/payload/$n")
done < "$first/firmware.sha256"
test "${#args[@]}" -eq 40
python3 -B "$repo/tools/ack-workflow/repack-initramfs.py" "$w/old/ramdisk" "$gen" "$w/nativefw.ramdisk.gz" "${args[@]}" > "$out/ramdisk-build.log"
mkdir "$w/before" "$w/after"
gzip -dc "$w/old/ramdisk" | (cd "$w/before"; cpio --quiet -idm --no-absolute-filenames)
gzip -dc "$w/nativefw.ramdisk.gz" | (cd "$w/after"; cpio --quiet -idm --no-absolute-filenames)
set +e
diff -qr --no-dereference --exclude=dev "$w/before" "$w/after" > "$out/ramdisk-only-changes.diff"
rc=$?
set -e
test "$rc" -eq 1
test "$(wc -l < "$out/ramdisk-only-changes.diff")" -eq 20
test "$(grep -Ec '^Only in .*/after/lib/firmware: adsp\.(mdt|b[0-9][0-9])$' "$out/ramdisk-only-changes.diff")" -eq 20
for rev in before after; do
  (cd "$w/$rev"; find . -printf '%P %y %m %U:%G %l\n' | LC_ALL=C sort) > "$w/$rev.modes"
  (cd "$w/$rev"; find . \( -type b -o -type c \) -exec stat -c '%n %t:%T' {} + | LC_ALL=C sort) > "$w/$rev.nodes"
done
cmp "$w/before.nodes" "$w/after.nodes"
grep -Ev '^lib/firmware/adsp\.(mdt|b[0-9][0-9]) ' "$w/after.modes" | cmp "$w/before.modes" -
(cd "$w/after/lib/firmware"; sha256sum -c "$first/firmware.sha256") > "$out/unpacked-firmware-check.log"
pack="$w/pack.py"
sed 's/1346ca68f73ca231878100f24a6b1c24f232b3dbc773af6fe36abda257d90889/36ba854d271f7ffee14068d70b9761ea756b1195e905342a8d857edcaf315de5/' /mnt/d/capture/test-276-persistent-storage-preflight/pack-with-ramdisk.py > "$pack"
python3 -B "$pack" "$base" "$w/nativefw.ramdisk.gz" "$out/test-281-adsp-nativefw.img" | tee "$out/SHA256SUMS"
python3 -B "$packer" --boot_img "$out/test-281-adsp-nativefw.img" --out "$w/new" > "$out/new-header.txt"
cmp "$w/old/kernel" "$w/new/kernel"
cmp "$w/old/dtb" "$w/new/dtb"
cmp "$w/nativefw.ramdisk.gz" "$w/new/ramdisk"
