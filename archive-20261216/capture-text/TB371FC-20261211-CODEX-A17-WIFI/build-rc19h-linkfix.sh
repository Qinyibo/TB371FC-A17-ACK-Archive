set -euo pipefail
out=/mnt/d/capture/TB371FC-20261211-CODEX-A17-WIFI
base=/mnt/d/WSL/A17-RC11/vendor_a_RC19h.img
name=vendor_a_RC19h-linkfix.img
test ! -e "$out/$name"
printf '%s  %s\n' 04ead7f3466a4df56d78435b6cdd80a667b1e5d7a41e2b9ba02fa66afc0e402a "$base" | sha256sum -c
work=$(mktemp -d /var/tmp/tb371fc-rc19h-linkfix.XXXXXX)
mkdir -p "$work/orig" "$work/staging/vendor" "$work/check/vendor"
cleanup() {
  if mountpoint -q "$work/check/vendor"; then umount "$work/check/vendor"; fi
  if mountpoint -q "$work/orig"; then umount "$work/orig"; fi
}
trap cleanup EXIT
mount -o loop,ro -t erofs "$base" "$work/orig"
cp -a "$work/orig/." "$work/staging/vendor"
target="$work/staging/vendor/lib64/a17-hals/libwifi-hal-emu.so"
test -f "$target"
cat "$out/libwifi-hal-emu.linked.so" > "$target"
cat "$out/plat_file_contexts" "$work/staging/vendor/etc/selinux/vendor_file_contexts" > "$work/file_contexts"
python3 -B "$out/audit-labels.py" "$work/staging/vendor" "$work/file_contexts"
mkfs.erofs -zlz4hc -T 1230768000 --mount-point=/vendor "$out/$name" "$work/staging/vendor"
test "$(stat -c %s "$out/$name")" -le 580661248
fsck.erofs "$out/$name"
mount -o loop,ro -t erofs "$out/$name" "$work/check/vendor"
cmp "$out/libwifi-hal-emu.linked.so" "$work/check/vendor/lib64/a17-hals/libwifi-hal-emu.so"
python3 -B "$out/audit-labels.py" "$work/check/vendor"
(cd "$out"; stat -c '%n %s' "$name"; sha256sum "$name" > SHA256SUMS; sha256sum -c SHA256SUMS)
