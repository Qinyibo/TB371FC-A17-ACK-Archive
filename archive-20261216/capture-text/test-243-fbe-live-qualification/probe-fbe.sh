#!/system/bin/sh
set -eu
[ "$(getprop ro.boot.serialno)" = TB371FC-UNIT-A ]
[ "$(getprop ro.boot.slot_suffix)" = _a ]
[ "$(getprop sys.boot_completed)" = 1 ]
[ "$(id -u)" = 0 ]
boot_id=$(cat /proc/sys/kernel/random/boot_id)
count=0
for attr in /sys/class/block/sd*/ro; do
    [ "$(cat "$attr")" = 1 ] || exit 2
    count=$((count + 1))
done
[ "$count" = 97 ]
printf 'boot_id=%s physical_ro=%s\n' "$boot_id" "$count"
awk '$2 == "/metadata" || $2 == "/data" {print $1, $2, $3, $4}' /proc/mounts
data=$(awk '$2 == "/data" { print $1 }' /proc/mounts)
meta=$(awk '$2 == "/metadata" { print $1 }' /proc/mounts)
case "$data" in /dev/block/dm-[0-9]*) ;; *) exit 3;; esac
case "$meta" in /dev/block/loop7|/dev/tb371fc-meta-loop) ;; *) exit 4;; esac
[ -e "/sys/class/block/${data##*/}/slaves/loop6" ]
cat /sys/class/block/loop6/loop/backing_file /sys/class/block/loop7/loop/backing_file
dm_name=$(cat "/sys/class/block/${data##*/}/dm/name")
/system/bin/dmctl table "$dm_name" |
    awk '/default-key/ {found=1} END {if (!found) exit 1; print "dm_target=default-key"}'
printf 'crypto_type=%s crypto_state=%s user0_ce=%s\n' "$(getprop ro.crypto.type)" "$(getprop ro.crypto.state)" "$(getprop sys.user.0.ce_available)"
chmod 0700 /dev/tb371fc-fscrypt-policy-243
/dev/tb371fc-fscrypt-policy-243
