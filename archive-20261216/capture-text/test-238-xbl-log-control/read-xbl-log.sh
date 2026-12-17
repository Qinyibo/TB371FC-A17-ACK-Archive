#!/bin/sh
bb=/bin/busybox
blob=/sys/kernel/debug/tb371fc_xbl_uefi_log
module=/bin/tb371fc-xbl-log.ko

if ! "$bb" mount -t debugfs debugfs /sys/kernel/debug; then
    printf 'TB371FC_XBL_RESULT=debugfs_mount_failed\n'
    exit 1
fi
if ! "$bb" timeout -s KILL 8 "$bb" insmod "$module"; then
    printf 'TB371FC_XBL_RESULT=module_failed\n'
    exit 1
fi
if [ ! -r "$blob" ]; then
    printf 'TB371FC_XBL_RESULT=blob_missing\n'
    exit 1
fi
bytes=$("$bb" wc -c < "$blob")
if [ "$bytes" -ne 81920 ]; then
    printf 'TB371FC_XBL_RESULT=unexpected_size bytes=%s\n' "$bytes"
    exit 1
fi
"$bb" sha256sum "$blob"
printf 'TB371FC_XBL_BASE64_BEGIN\n'
if ! "$bb" base64 "$blob"; then
    printf 'TB371FC_XBL_RESULT=read_failed\n'
    exit 1
fi
printf 'TB371FC_XBL_BASE64_END\n'
printf 'TB371FC_XBL_RESULT=snapshot bytes=%s\n' "$bytes"
