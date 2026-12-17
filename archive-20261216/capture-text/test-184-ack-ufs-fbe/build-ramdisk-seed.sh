#!/bin/bash
set -euo pipefail
dst=/mnt/d/capture/test-184-ack-ufs-fbe
src=/mnt/d/capture/test-182-ack-ufs-payloads
gen=/var/tmp/ack-61865-build/out/usr/gen_init_cpio
fstab="$src/fstab.tb371fc"
init="$dst/aosp-android16-init-first-stage"
test "$(sha256sum "$init" | cut -d ' ' -f1)" = 791508ed71b84ee8869417ee751966d3bf337ec6a2b99cd34f1d34cc3ec6119b
work=$(mktemp -d /var/tmp/tb371fc-a16-first-stage-seed.XXXXXX)
cat > "$work/tree.list" <<EOF
file /init $init 0755 0 0
file /fstab.tb371fc $fstab 0644 0 0
EOF
"$gen" -t 0 "$work/tree.list" | gzip -n -9 > "$work/ramdisk.cpio.gz"
mkdir "$work/readback"
gzip -dc "$work/ramdisk.cpio.gz" | cpio --quiet -it
(cd "$work/readback"; gzip -dc "$work/ramdisk.cpio.gz" | cpio --quiet -idm --no-absolute-filenames)
cmp "$work/readback/init" "$init"
cmp "$work/readback/fstab.tb371fc" "$fstab"
test "$(stat -c %a "$work/readback/init")" = 755
install -m 0644 "$work/ramdisk.cpio.gz" "$dst/first-stage-seed.cpio.gz"
(cd "$dst"; sha256sum first-stage-seed.cpio.gz aosp-android16-init-first-stage > ramdisk.sha256; sha256sum -c ramdisk.sha256)
