
# --- ACK211 early boot marker (image variant B) -----------------------------
# Write a fixed 16 byte ASCII signature to a fixed offset of a fixed
# partition as early as possible: the kernel is up and sysfs is mounted, but
# the USB CDC gadget does not exist yet.  The marker survives the reboot back
# to fastboot and can be read back from TWRP, so it answers "did the
# bootloader hand control to this kernel?" independently of the USB gadget.
# The write is best effort: a failure is logged and never aborts the boot.
ack_marker_try()
{
    part=$1
    offset=$2
    signature=$3
    node=/dev/ack-marker
    for candidate in /sys/class/block/sd*; do
        [ -f "$candidate/uevent" ] || continue
        "$bb" grep -Fxq "PARTNAME=$part" "$candidate/uevent" || continue
        read -r number < "$candidate/dev" || return 1
        major=${number%:*}
        minor=${number#*:}
        case "$major" in ''|*[!0-9]*) return 1 ;; esac
        case "$minor" in ''|*[!0-9]*) return 1 ;; esac
        "$bb" rm -f "$node" 2>/dev/null
        "$bb" mknod -m 0600 "$node" b "$major" "$minor" || return 1
        printf '%s' "$signature" |
            "$bb" dd of="$node" bs=1 seek="$offset" count=16 conv=notrunc 2>/dev/null || {
                "$bb" rm -f "$node" 2>/dev/null
                return 1
            }
        "$bb" rm -f "$node" 2>/dev/null
        return 0
    done
    return 1
}

ack_marker_write()
{
    part=logfs
    offset=8388352
    signature=ACK211MARKER0001
    remaining=10
    while [ "$remaining" -gt 0 ]; do
        if ack_marker_try "$part" "$offset" "$signature"; then
            log "ACK211_MARKER_WRITTEN part=$part offset=$offset signature=$signature"
            return 0
        fi
        remaining=$((remaining - 1))
        "$bb" sleep 1
    done
    log "ACK211_MARKER_MISSING part=$part offset=$offset signature=$signature"
    return 1
}

ack_marker_write || :
